# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Publish a deployed stage to the Marketplace (``autessa-cdk publish``).

The listing lives in ``autessa.listing.yaml`` next to the project::

    slug: support-desk                 # required: the listing is created the first time, then gets new versions
    name: Support desk
    description: Answers support questions from your help center.
    longDescription: |
      ...
    tags: [support, helpdesk]
    thumbnail: https://img.example.com/cover.png   # or a key from `autessa marketplace upload-listing-image`
    screenshots: [https://img.example.com/1.png]
    audience: PUBLIC                   # PUBLIC (default), ORGANIZATION or PARTNER_CLIENTS
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import yaml

from .deploy import RELEASES, DeployClient, ListingRelease, PublishResponse, check_publish_options
from .stages import Stage, StageError, load_stages

__all__ = [
    "LISTING_FILES",
    "ListingAudience",
    "ListingError",
    "ListingFile",
    "ListingRelease",
    "RELEASES",
    "load_listing",
    "publish",
]

LISTING_FILES = ("autessa.listing.yaml", "autessa.listing.yml")

#: Who the listing is for once reviewed.
ListingAudience = Literal["PUBLIC", "ORGANIZATION", "PARTNER_CLIENTS"]
_AUDIENCES = ("PUBLIC", "ORGANIZATION", "PARTNER_CLIENTS")
_SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{1,98}[a-z0-9]$")
_LISTING_KEYS = ("slug", "name", "description", "longDescription", "tags", "thumbnail", "screenshots", "audience")


class ListingError(ValueError):
    """``autessa.listing.yaml`` is missing or wrong."""


@dataclass
class ListingFile:
    """``autessa.listing.yaml``: the Marketplace listing a stage is published as."""

    #: The listing's slug: the listing is created the first time, then gets a new version each publish.
    slug: str
    name: str | None = None
    description: str | None = None
    long_description: str | None = None
    tags: list[str] | None = None
    #: Cover image: a full https URL, or a key from ``autessa marketplace upload-listing-image``.
    thumbnail: str | None = None
    #: Screenshots, the same way.
    screenshots: list[str] | None = None
    #: Who the listing is for once reviewed: PUBLIC (default), ORGANIZATION or PARTNER_CLIENTS.
    audience: ListingAudience | None = None

    def to_body(self) -> dict[str, Any]:
        """The listing's fields as the publish request takes them (only those set)."""
        body: dict[str, Any] = {"slug": self.slug}
        for key, value in (
            ("name", self.name),
            ("description", self.description),
            ("longDescription", self.long_description),
            ("tags", self.tags),
            ("thumbnailUrl", self.thumbnail),
            ("previewImageUrls", self.screenshots),
            ("audience", self.audience),
        ):
            if value is not None:
                body[key] = value
        return body


def load_listing(root: Path | str = ".") -> ListingFile:
    """Read ``autessa.listing.yaml`` (or ``.yml``) from the project folder. Raises :class:`ListingError` when it is
    missing or invalid."""
    folder = Path(root).resolve()
    path = next((folder / f for f in LISTING_FILES if (folder / f).exists()), None)
    if path is None:
        raise ListingError(
            f"No autessa.listing.yaml in {folder}. Add one with at least a slug and a name to publish to the Marketplace."
        )
    doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(doc, dict):
        raise ListingError(f"{path}: must be a mapping.")
    for key in doc:
        if key not in _LISTING_KEYS:
            raise ListingError(f'{path}: unknown field "{key}" (fields: {", ".join(_LISTING_KEYS)}).')
    slug = doc.get("slug")
    if not isinstance(slug, str) or not _SLUG.match(slug):
        raise ListingError(
            f"{path}: slug must be 3 to 100 lowercase letters, digits and dashes, starting and ending with a letter or digit."
        )
    for key in ("tags", "screenshots"):
        value = doc.get(key)
        if value is not None and not (isinstance(value, list) and all(isinstance(x, str) for x in value)):
            raise ListingError(f"{path}: {key} must be a list of strings.")
    audience = doc.get("audience")
    if audience is not None and audience not in _AUDIENCES:
        raise ListingError(f"{path}: audience must be PUBLIC, ORGANIZATION or PARTNER_CLIENTS.")
    return ListingFile(
        slug=slug,
        name=doc.get("name"),
        description=doc.get("description"),
        long_description=doc.get("longDescription"),
        tags=doc.get("tags"),
        thumbnail=doc.get("thumbnail"),
        screenshots=doc.get("screenshots"),
        audience=audience,
    )


def _project_name(root: Path) -> str | None:
    """The project's name, so the server picks the right project's deploy when two share a stage name. None when
    the project can't be loaded."""
    from .build import load_project

    try:
        fragment, _ = load_project(root)
    except Exception:  # noqa: BLE001 - the name is optional; the server still finds the stage
        return None
    name = (fragment.get("metadata") or {}).get("name")
    return name if isinstance(name, str) and name else None


def publish(
    root: Path | str = ".",
    *,
    stage: str,
    version: str | None = None,
    changelog: str | None = None,
    release: ListingRelease | None = None,
    notes: str | None = None,
    listing: ListingFile | None = None,
    client_factory: Callable[[Stage], DeployClient] | None = None,
) -> tuple[Stage, PublishResponse]:
    """Publish what ``stage`` has deployed as a version of the company's Marketplace listing
    (``autessa.listing.yaml``): the listing is created the first time, then gets a new version each time.

    Needs the stage's deploy key with "Publish to Marketplace" (scope ``MARKETPLACE_PUBLISH``). One stage only:
    a fanout group is many tenants, and a listing comes from one. ``version`` looks like ``1.2.0`` (default
    1.0.0, then the next patch; one the listing already has changes nothing). ``release`` is ``draft`` (default,
    private to the company's listing editors), ``company`` (shown to the company) or ``review`` (submitted;
    public listings wait for Autessa's review); ``notes`` are for the reviewers. Everything is checked before
    any request is sent.
    """
    folder = Path(root).resolve()
    targets = load_stages(folder, required=False).targets(stage)
    if len(targets) != 1 or targets[0].group:
        raise StageError("publish takes one --stage (the stage whose last deploy becomes the listing version).")
    check_publish_options(version=version, release=release)
    chosen = listing or load_listing(folder)
    target = targets[0]
    target.check_tenant()
    client = (client_factory or _default_client)(target)
    result = client.publish(
        target.name,
        chosen.to_body(),
        project=_project_name(folder),
        version=version,
        changelog=changelog,
        release=release,
        notes=notes,
    )
    return target, result


def _default_client(stage: Stage) -> DeployClient:
    return DeployClient(stage.deploy_key(), tenant=stage.tenant)
