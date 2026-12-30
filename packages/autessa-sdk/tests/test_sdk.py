# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
import importlib

import autessa.sdk as sdk


def test_every_name_in_all_is_there():
    for name in sdk.__all__:
        assert hasattr(sdk, name), name


def test_classes_are_the_single_feature_packages_own():
    from autessa.firewall import Firewall
    from autessa.redact import Redact
    from autessa.synth import Synth

    assert sdk.Firewall is Firewall and sdk.Redact is Redact and sdk.Synth is Synth
    assert sdk.redact is importlib.import_module("autessa.redact")


def test_feature_modules_import_through_the_sdk():
    from autessa.sdk.firewall import tool_definition
    from autessa.sdk.redact import Redact

    assert tool_definition is importlib.import_module("autessa.firewall").tool_definition
    assert Redact is sdk.Redact
    for name, module in sdk.FEATURES.items():
        assert importlib.import_module(f"autessa.sdk.{name}") is module


def test_namespace_package_still_holds_every_package():
    import autessa

    assert not hasattr(autessa, "__file__") or autessa.__file__ is None
    for name in ("core", "firewall", "redact", "rag", "messaging", "phone", "webinars", "evals", "approvals", "bank", "connectors", "cards",
                 "agents", "synth", "sdk", "cdk"):
        importlib.import_module(f"autessa.{name}")


def test_stops_is_shared():
    assert sdk.stops({"action": "BLOCK"}) and not sdk.stops({"action": "BLOCK", "enforced": False})
