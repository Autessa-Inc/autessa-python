# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Typed models for every API request and response, generated from the OpenAPI spec

Fields use snake_case in Python and camelCase on the wire::

    from autessa.core.models import FirewallInspectResponse
"""

from ._generated.firewall_actions import FIREWALL_ACTION_TABLE, FIREWALL_ACTION_TEXTS  # noqa: F401
from ._generated.models import *  # noqa: F401,F403
from ._generated.operations import OPERATIONS, SPEC_VERSION, Operation  # noqa: F401
