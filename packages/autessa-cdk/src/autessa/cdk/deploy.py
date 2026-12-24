# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""The deploy API client (``/clients/deploy``). Deploy keys look like ``autessa_deploy:<id>:<secret>``
and are sent as they are."""

from __future__ import annotations

import hashlib
import json
import os
import re
from collections.abc import Iterator, Mapping, Sequence
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from autessa.core import SyncFeature, path, wait_until
# The deploy API's own response shapes (the spec also keeps older draft shapes under Deploy* names).
from autessa.core.models import DeploymentResponse as Deployment
from autessa.core.models import ExportResponseDraft as DeployExportResponse
from autessa.core.models import FilesResponse as DeployFilesResponse
from autessa.core.models import PreviewResponse as DeployPreviewResponse

DeployApplyResponse = Deployment
DeployMissingFilesResponse = DeployFilesResponse
from autessa.core.pagination import CURSOR

__all__ = [
    "DeployClient",
    "DONE_STATUSES",
    "WidensAccessError",
    "PurchaseNotAllowedError",
    "AdoptNotAllowedError",
    "DestructiveNotAllowedError",
    "apply_key",
    "deploy_source_headers",
    "DeploySource",
    "ListingRelease",
    "PublishResponse",
    "RemovePreview",
    "RemovalStep",
    "RELEASES",
    "check_publish_options",
]

#: Where a deploy comes from. ``PIPELINE`` is the platform's own and is never sent by a library.
DeploySource = Literal["CLI", "GITHUB_ACTION", "API"]
_SOURCES = ("CLI", "GITHUB_ACTION", "API")
_CONTEXT_LIMIT = 2048


def deploy_source_headers(
    source: DeploySource | None = None, env: Mapping[str, str] | None = None
) -> dict[str, str]:
    """Where a deploy comes from, as the ``X-Autessa-Deploy-Source`` and ``-Context`` headers.

    The source is ``GITHUB_ACTION`` inside a GitHub Actions run (``GITHUB_ACTIONS=true``), else
    ``CLI``; a library caller may pass ``API``. In a GitHub run the context is
    ``{repo, ref, sha, actor, runUrl}`` as JSON, each only when set (``runUrl`` only for an https
    server), and it is left out when empty or over 2048 characters. Names and links only, never a secret.
    """
    env = os.environ if env is None else env
    in_action = env.get("GITHUB_ACTIONS") == "true"
    chosen = source or ("GITHUB_ACTION" if in_action else "CLI")
    if chosen not in _SOURCES:
        raise ValueError(f"Deploy source must be one of {', '.join(_SOURCES)}, not {chosen!r}.")
    headers = {"X-Autessa-Deploy-Source": chosen}
    if chosen == "GITHUB_ACTION" and in_action:
        repo = env.get("GITHUB_REPOSITORY")
        server = re.sub(r"/+$", "", env.get("GITHUB_SERVER_URL") or "https://github.com")
        context: dict[str, str] = {}
        if repo:
            context["repo"] = repo
        for key, name in (("ref", "GITHUB_REF"), ("sha", "GITHUB_SHA"), ("actor", "GITHUB_ACTOR")):
            if env.get(name):
                context[key] = env[name]
        if repo and env.get("GITHUB_RUN_ID") and server.startswith("https://"):
            context["runUrl"] = f"{server}/{repo}/actions/runs/{env['GITHUB_RUN_ID']}"
        text = json.dumps(context, separators=(",", ":"), ensure_ascii=False)
        if context and len(text) <= _CONTEXT_LIMIT:
            headers["X-Autessa-Deploy-Context"] = text
    return headers

DONE_STATUSES = frozenset({"SUCCEEDED", "FAILED", "ROLLED_BACK"})
#: Keep each upload request under this size.
UPLOAD_BATCH_BYTES = 20 * 1024 * 1024
UPLOAD_BATCH_FILES = 50


def apply_key(manifest: Mapping[str, Any], stage: str, prune: bool) -> str:
    """A stable idempotency key: the same manifest, stage and prune always give the same key,
    so re-running a deploy after a dropped connection does not apply it twice."""
    blob = json.dumps({"m": manifest, "s": stage, "p": prune}, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(blob.encode("utf-8")).hexdigest()
    return f"{digest[:8]}-{digest[8:12]}-4{digest[13:16]}-a{digest[17:20]}-{digest[20:32]}"


class WidensAccessError(ValueError):
    """A deploy would widen access and ``allow_widen`` was not set. ``preview`` has the changes."""

    def __init__(self, preview: Any, count: int) -> None:
        super().__init__(
            f"{count} change(s) widen access. Review them with diff, then deploy with allow_widen=True "
            "(--allow-widen) to apply them."
        )
        self.preview = preview
        self.count = count


class PurchaseNotAllowedError(ValueError):
    """A deploy would buy something (a phone number) and ``allow_purchase`` was not set.

    ``preview`` has the changes; each cost-bearing one has ``costBearing: true`` and a
    note that starts with ``WILL PURCHASE``.
    """

    def __init__(self, preview: Any, count: int) -> None:
        super().__init__(
            f"{count} change(s) WILL PURCHASE (cost money). Review them with diff, then deploy with "
            "allow_purchase=True (--allow-purchase) to apply them."
        )
        self.preview = preview
        self.count = count


class AdoptNotAllowedError(ValueError):
    """A deploy would take over a resource already in the tenant and ``adopt`` was not set.

    ``preview`` has the changes; each adopted one has ``adopted: true``.
    """

    def __init__(self, preview: Any, count: int) -> None:
        super().__init__(
            f"{count} change(s) ADOPT existing resources, and the project's version replaces them. Review them with "
            "diff, then deploy with adopt=True (--adopt) to apply them."
        )
        self.preview = preview
        self.count = count


class DestructiveNotAllowedError(ValueError):
    """A deploy would delete columns and their data and ``allow_destructive`` was not set.

    ``preview`` has the changes; each one has ``destructive: true``.
    """

    def __init__(self, preview: Any, count: int) -> None:
        super().__init__(
            f"{count} change(s) DELETE DATA (dropped columns). Review them with diff, then deploy with "
            "allow_destructive=True (--allow-destructive) to apply them."
        )
        self.preview = preview
        self.count = count


def _wire_value(value: Any) -> str:
    """Stage variable values travel as strings (numbers and booleans as JSON)."""
    return value if isinstance(value, str) else json.dumps(value)


def _body(
    manifest: Mapping[str, Any],
    stage: str,
    prune: bool,
    variables: Mapping[str, Any] | None,
    permission_drift: str | None,
    manifest_hash: str | None = None,
    allow_phone_purchase: bool | None = None,
    adopt: bool = False,
    allow_destructive: bool = False,
) -> dict[str, Any]:
    # The server reads one or the other: the manifest inline, or the hash of an uploaded manifest.json.
    body: dict[str, Any] = {"stage": stage, "prune": prune}
    if manifest_hash:
        body["manifestHash"] = manifest_hash
    else:
        body["manifest"] = dict(manifest)
    if variables:
        body["variables"] = {k: _wire_value(v) for k, v in variables.items() if v is not None}
    if permission_drift is not None:
        drift = permission_drift.upper()
        if drift not in ("REPORT", "RESET"):
            raise ValueError("permission_drift must be REPORT or RESET.")
        body["permissionDrift"] = drift
    if allow_phone_purchase is not None:
        body["allowPhonePurchase"] = bool(allow_phone_purchase)
    if adopt:
        body["adopt"] = True
    if allow_destructive:
        body["allowDestructive"] = True
    return body


#: How a published Marketplace version is released: a private draft, shown to the company, or submitted for review.
ListingRelease = Literal["draft", "company", "review"]
RELEASES: tuple[ListingRelease, ...] = ("draft", "company", "review")
_VERSION = re.compile(r"^\d{1,6}\.\d{1,6}\.\d{1,6}$")


def check_publish_options(*, version: str | None = None, release: str | None = None) -> None:
    """Refuse, before any request, a ``release`` or ``version`` the server would refuse."""
    if release is not None and release not in RELEASES:
        raise ValueError(f'release must be draft, company or review, not "{release}".')
    if version is not None and not _VERSION.match(version):
        raise ValueError(f'version must look like 1.2.0, not "{version}".')


class PublishResponse(BaseModel):
    """What ``POST /clients/deploy/marketplace/publish`` returns."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)
    template_id: str | None = Field(None, alias="templateId")
    slug: str | None = None
    version: str | None = None
    #: The listing was created by this publish (the first one).
    created: bool | None = None
    #: The listing already had this version: nothing changed.
    unchanged: bool | None = None
    release: str | None = None
    review_status: str | None = Field(None, alias="reviewStatus")
    deployment_id: str | None = Field(None, alias="deploymentId")
    resource_count: int | None = Field(None, alias="resourceCount")
    warnings: list[str] | None = None


class RemovalStep(BaseModel):
    """One step of removing a project, in the order it runs."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)
    kind: str | None = None
    logical_id: str | None = Field(None, alias="logicalId")
    #: ``REMOVE`` deletes it (a deploy key: revokes it); ``RELEASE`` leaves it in the tenant and stops tracking it;
    #: ``FORGET`` stops tracking what is already gone or is the company's; ``KEEP`` changes nothing.
    action: str | None = None
    #: Rows in a table, items on a queue, or project rows; None when not counted.
    rows: int | None = None
    note: str | None = None
    #: Deletes data people may have written.
    destructive: bool = False


class RemovePreview(BaseModel):
    """What ``POST /clients/deploy/remove/preview`` returns: what removing a whole project from a stage would do."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)
    project: str | None = None
    stage: str | None = None
    #: Send it with the removal: it covers exactly these steps.
    fingerprint: str | None = None
    steps: list[RemovalStep] = Field(default_factory=list)
    #: The project has nothing left in the stage: a removal changes nothing.
    nothing_to_remove: bool = Field(False, alias="nothingToRemove")
    deletes_data: bool = Field(False, alias="deletesData")
    #: An Autessa operator approves this fingerprint before the removal runs.
    needs_operator_approval: bool = Field(False, alias="needsOperatorApproval")
    warnings: list[str] | None = None


#: Names the tenant a deploy request means to change. The server refuses the request, before changing
#: anything, when the deploy key belongs to a different tenant.
TENANT_HEADER = "X-Autessa-Tenant"


class DeployClient(SyncFeature):
    """Talk to the deploy API with a deploy key.

    Most people use the ``autessa-cdk`` command instead. Pass the deploy key as
    ``api_key`` (or set ``AUTESSA_DEPLOY_KEY``).
    """

    feature = "deploy"

    def __init__(
        self,
        api_key: str | None = None,
        *,
        source: DeploySource | None = None,
        tenant: str | None = None,
        **options: Any,
    ) -> None:
        """``source`` is where deploys come from (``X-Autessa-Deploy-Source``): ``CLI`` or
        ``GITHUB_ACTION`` by default, from the environment; pass ``API`` from your own code.

        ``tenant`` (the tenant id as Settings shows it) is named on every request, so a deploy key
        that belongs to another tenant is refused instead of changing that tenant."""
        options.setdefault("api_key_env", "AUTESSA_DEPLOY_KEY")
        if tenant:
            options["headers"] = {**dict(options.get("headers") or {}), TENANT_HEADER: tenant}
        if source is not None and source not in _SOURCES:
            raise ValueError(f"Deploy source must be one of {', '.join(_SOURCES)}, not {source!r}.")
        self.source = source
        super().__init__(api_key, **options)

    def schema(self) -> dict[str, Any]:
        """The server's Manifest v2 JSON Schema (unwrapped from the ``{schema}`` response)."""
        data = self._request("GET", "/clients/deploy/schema")
        if isinstance(data, Mapping) and isinstance(data.get("schema"), Mapping):
            return dict(data["schema"])
        return data

    def missing_files(self, hashes: Sequence[str]) -> list[str]:
        """Which of these content hashes the server does not have yet."""
        if not hashes:
            return []
        data = self._request("GET", "/clients/deploy/files/missing", params={"hashes": ",".join(hashes)})
        parsed = DeployMissingFilesResponse.model_validate(data)
        missing = parsed.missing if parsed.missing is not None else parsed.hashes
        return list(missing or [])

    def upload_files(self, files: Mapping[str, tuple[str, bytes]]) -> list[str]:
        """Upload files (``hash -> (path, bytes)``), in batches. Returns the stored hashes."""
        stored: list[str] = []
        batch: list[tuple[str, tuple[str, bytes, str]]] = []
        size = 0

        def send() -> None:
            nonlocal batch, size
            if batch:
                data = self._request("POST", "/clients/deploy/files", files=batch)
                stored.extend(DeployFilesResponse.model_validate(data).hashes or [])
            batch, size = [], 0

        for digest, (rel, data) in sorted(files.items()):
            if batch and (size + len(data) > UPLOAD_BATCH_BYTES or len(batch) >= UPLOAD_BATCH_FILES):
                send()
            batch.append((digest, (rel.rsplit("/", 1)[-1], data, "application/octet-stream")))
            size += len(data)
        send()
        return stored

    def sync_files(self, files: Mapping[str, tuple[str, bytes]]) -> list[str]:
        """Upload only the files the server is missing. Returns the hashes uploaded."""
        missing = set(self.missing_files(sorted(files)))
        todo = {h: f for h, f in files.items() if h in missing}
        if todo:
            self.upload_files(todo)
        return sorted(todo)

    def preview(
        self,
        manifest: Mapping[str, Any],
        stage: str,
        *,
        prune: bool = False,
        variables: Mapping[str, Any] | None = None,
        permission_drift: Literal["REPORT", "RESET"] | None = None,
        manifest_hash: str | None = None,
        allow_phone_purchase: bool | None = None,
        adopt: bool = False,
        allow_destructive: bool = False,
    ) -> DeployPreviewResponse:
        """What a deploy would change, including permission changes. Needs a deploy key with "Preview changes".

        Upload the project's files first (:meth:`sync_files`): tool sources are read by hash.
        ``variables`` are the stage's values; the server fills the ``{{name}}`` placeholders.
        ``permission_drift`` is ``REPORT`` (list access changed in the tenant outside the
        project) or ``RESET`` (put it back on deploy). Pass ``manifest_hash`` (the
        ``sha256:<hex>`` of a manifest.json uploaded with :meth:`upload_files`) instead of
        sending the manifest inline; the CDK does this for manifests over 4 MB.
        ``allow_phone_purchase`` is the stage's ``allowPhonePurchase``: without it the server
        never plans to buy a number. A preview shows what ``adopt`` and ``allow_destructive``
        would allow either way (``adopted``, ``destructive``).
        """
        body = _body(
            manifest, stage, prune, variables, permission_drift, manifest_hash, allow_phone_purchase, adopt, allow_destructive
        )
        return DeployPreviewResponse.model_validate(self._request("POST", "/clients/deploy/preview", json=body))

    def apply(
        self,
        manifest: Mapping[str, Any],
        stage: str,
        *,
        prune: bool = False,
        idempotency_key: str | None = None,
        variables: Mapping[str, Any] | None = None,
        permission_drift: Literal["REPORT", "RESET"] | None = None,
        manifest_hash: str | None = None,
        allow_phone_purchase: bool | None = None,
        adopt: bool = False,
        allow_destructive: bool = False,
    ) -> DeployApplyResponse:
        """Start a deploy. Needs a deploy key with "Deploy". Safe to repeat with the same key.

        The server refuses a deploy that takes over existing resources without ``adopt``, and one
        that deletes columns without ``allow_destructive``.
        """
        key = idempotency_key or apply_key(manifest, stage, prune)
        body = _body(
            manifest, stage, prune, variables, permission_drift, manifest_hash, allow_phone_purchase, adopt, allow_destructive
        )
        body["idempotencyKey"] = key
        return DeployApplyResponse.model_validate(
            self._request(
                "POST", "/clients/deploy/apply", json=body, idempotency_key=key,
                headers=deploy_source_headers(self.source),
            )
        )

    def deploy(
        self,
        manifest: Mapping[str, Any],
        stage: str,
        *,
        prune: bool = False,
        allow_widen: bool = False,
        allow_purchase: bool = False,
        adopt: bool = False,
        allow_destructive: bool = False,
        variables: Mapping[str, Any] | None = None,
        permission_drift: Literal["REPORT", "RESET"] | None = None,
        manifest_hash: str | None = None,
        allow_phone_purchase: bool | None = None,
        wait: bool = True,
        timeout: float | None = 1800.0,
    ) -> Deployment:
        """Preview, then apply (and wait). Upload the files first with :meth:`sync_files`.

        Raises :class:`WidensAccessError` before anything is applied when a change widens
        access, unless ``allow_widen=True``, and :class:`PurchaseNotAllowedError` when a
        change costs money (``WILL PURCHASE``, today only buying a phone number), unless
        ``allow_purchase=True``. :class:`AdoptNotAllowedError` when a change takes over a
        resource already in the tenant, unless ``adopt=True``, and
        :class:`DestructiveNotAllowedError` when a change deletes columns and their data,
        unless ``allow_destructive=True``. ``allow_phone_purchase`` is the stage's
        ``allowPhonePurchase``, sent with preview and apply.
        """
        from .diff import count_adopted, count_cost_bearing, count_destructive, count_widening

        options: dict[str, Any] = {
            "prune": prune,
            "variables": variables,
            "permission_drift": permission_drift,
            "manifest_hash": manifest_hash,
            "allow_phone_purchase": allow_phone_purchase,
            "adopt": adopt,
            "allow_destructive": allow_destructive,
        }
        preview = self.preview(manifest, stage, **options)
        widening = count_widening(preview)
        if widening and not allow_widen:
            raise WidensAccessError(preview, widening)
        purchases = count_cost_bearing(preview)
        if purchases and not allow_purchase:
            raise PurchaseNotAllowedError(preview, purchases)
        adoptions = count_adopted(preview)
        if adoptions and not adopt:
            raise AdoptNotAllowedError(preview, adoptions)
        deletions = count_destructive(preview)
        if deletions and not allow_destructive:
            raise DestructiveNotAllowedError(preview, deletions)
        started = self.apply(manifest, stage, **options)
        if not wait or not started.deployment_id:
            return started
        return self.wait_for_deployment(started.deployment_id, timeout=timeout)

    def get_deployment(self, deployment_id: str) -> Deployment:
        """One deployment's status and changes."""
        return Deployment.model_validate(
            self._request("GET", path("/clients/deploy/deployments/{d}", d=deployment_id))
        )

    def wait_for_deployment(
        self, deployment_id: str, *, timeout: float | None = 1800.0, interval: float = 2.0
    ) -> Deployment:
        """Wait until a deployment SUCCEEDED, FAILED or was ROLLED_BACK."""
        return wait_until(
            lambda: self.get_deployment(deployment_id),
            lambda d: d.status in DONE_STATUSES,
            timeout=timeout,
            interval=interval,
            what=f"deployment {deployment_id}",
        )

    def list_deployments(self, stage: str | None = None, *, limit: int | None = None) -> Iterator[Deployment]:
        """Past deployments, newest first."""
        for raw in self._client.paginate(
            "GET", "/clients/deploy/deployments", style=CURSOR, params={"stage": stage}, limit=limit,
            feature=self.feature,
        ):
            yield Deployment.model_validate(raw)

    def rollback(self, stage: str, *, to_deployment_id: str | None = None) -> DeployApplyResponse:
        """Go back to the last good deployment (or ``to_deployment_id``). Needs scope DEPLOY_ROLLBACK."""
        body: dict[str, Any] = {"stage": stage}
        if to_deployment_id:
            body["toDeploymentId"] = to_deployment_id
        return DeployApplyResponse.model_validate(
            self._request("POST", "/clients/deploy/rollback", json=body, headers=deploy_source_headers(self.source))
        )

    def remove_preview(self, project: str, stage: str, *, revoke_deploy_keys: bool = False) -> RemovePreview:
        """What removing the whole ``project`` from ``stage`` would delete or release, with table row counts.
        Needs scope DEPLOY_DIFF or DEPLOY_APPLY.

        ``revoke_deploy_keys`` also revokes the company's deploy keys that deploy only this project. Pass the
        returned ``fingerprint`` to :meth:`remove`.
        """
        body: dict[str, Any] = {"project": project, "stage": stage}
        if revoke_deploy_keys:
            body["revokeDeployKeys"] = True
        return RemovePreview.model_validate(self._request("POST", "/clients/deploy/remove/preview", json=body))

    def remove(
        self, project: str, stage: str, *, confirm: str, fingerprint: str, revoke_deploy_keys: bool = False
    ) -> DeployApplyResponse:
        """Remove the whole ``project`` from ``stage``, exactly as :meth:`remove_preview` showed. Needs scope DEPLOY_APPLY.

        Deletes everything the project's deploy state records in the stage, tables with all their rows, and
        releases what it adopted. ``confirm`` is the project's name typed again; ``fingerprint`` is the preview's,
        and a removal that would do anything else is refused. Poll the returned deployment like a deploy
        (:meth:`wait_for_deployment`). Running it again finishes a removal that stopped part-way.
        """
        if not fingerprint:
            raise ValueError("A removal needs the fingerprint of its preview: call remove_preview first.")
        if confirm != project:
            raise ValueError(f'confirm must be the project\'s name, "{project}", exactly.')
        body: dict[str, Any] = {"project": project, "stage": stage, "confirm": confirm, "fingerprint": fingerprint}
        if revoke_deploy_keys:
            body["revokeDeployKeys"] = True
        return DeployApplyResponse.model_validate(
            self._request("POST", "/clients/deploy/remove", json=body, headers=deploy_source_headers(self.source))
        )

    def publish(
        self,
        stage: str,
        listing: Mapping[str, Any],
        *,
        project: str | None = None,
        version: str | None = None,
        changelog: str | None = None,
        release: ListingRelease | None = None,
        notes: str | None = None,
    ) -> PublishResponse:
        """Publish what ``stage`` has deployed as a version of the company's Marketplace listing. Needs scope
        MARKETPLACE_PUBLISH ("Publish to Marketplace").

        ``listing`` is the listing's fields as the API takes them (``slug`` required; ``name``, ``description``,
        ``longDescription``, ``tags``, ``thumbnailUrl``, ``previewImageUrls``, ``audience``): the listing is
        created the first time, then gets a new version each time. ``version`` looks like ``1.2.0`` (default
        1.0.0, then the next patch); ``release`` is ``draft`` (default), ``company`` or ``review``; ``notes`` are
        for the reviewers. Most people use :func:`autessa.cdk.marketplace.publish`, which reads
        ``autessa.listing.yaml``.
        """
        check_publish_options(version=version, release=release)
        if not listing.get("slug"):
            raise ValueError("The listing needs a slug.")
        body: dict[str, Any] = {"stage": stage}
        if project:
            body["project"] = project
        body.update({k: v for k, v in listing.items() if v is not None})
        if version:
            body["version"] = version
        if changelog:
            body["changelog"] = changelog
        body["release"] = (release or "draft").upper()
        if notes:
            body["submissionNotes"] = notes
        return PublishResponse.model_validate(
            self._request(
                "POST", "/clients/deploy/marketplace/publish", json=body, headers=deploy_source_headers(self.source)
            )
        )

    def export(
        self,
        *,
        resources: Sequence[str] | None = None,
        include: Sequence[str] = ("source", "apps"),
        stage: str | None = None,
    ) -> DeployExportResponse:
        """Export the tenant as a manifest plus file links. Needs scope DEPLOY_PULL.

        ``stage`` picks whose logicalIds to use, so what comes back lines up with what that stage deployed.
        """
        params = {"resources": ",".join(resources) if resources else None, "include": ",".join(include), "stage": stage}
        return DeployExportResponse.model_validate(self._request("GET", "/clients/deploy/export", params=params))

    def download(self, url: str) -> bytes:
        """Download a file from an export link."""
        resp = self._client.request("GET", url, auth=False, raw=True, feature=self.feature)
        return resp.content
