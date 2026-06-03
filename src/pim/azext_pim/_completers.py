# --------------------------------------------------------------------------------------------
# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License. See License.txt in the project root for license information.
# --------------------------------------------------------------------------------------------
"""
Tab-completion helpers.

``get_eligible_role_completer``   → roles that are eligible but NOT yet active
``get_active_role_completer``     → roles that are currently active
"""


def get_eligible_role_completer(prefix, **kwargs):  # pylint: disable=unused-argument
    """Complete with eligible (non-active) role definition names."""
    try:
        from azext_pim._pim_client import PimClient
        client = PimClient(kwargs.get("cmd"))
        assignments = client.list_eligible_assignments()
        return [
            a["roleDefinitionName"]
            for a in assignments
            if a.get("status") != "Active"
        ]
    except Exception:  # pylint: disable=broad-except
        return []


def get_active_role_completer(prefix, **kwargs):  # pylint: disable=unused-argument
    """Complete with currently active role definition names."""
    try:
        from azext_pim._pim_client import PimClient
        client = PimClient(kwargs.get("cmd"))
        assignments = client.list_eligible_assignments()
        return [
            a["roleDefinitionName"]
            for a in assignments
            if a.get("status") == "Active"
        ]
    except Exception:  # pylint: disable=broad-except
        return []
