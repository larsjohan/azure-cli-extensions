"""
Command implementations for the `az pim` extension.
"""

from __future__ import annotations

import concurrent.futures
from typing import List

from knack.log import get_logger
from knack.util import CLIError


logger = get_logger(__name__)


# ---------------------------------------------------------------------------
# az pim list
# ---------------------------------------------------------------------------

def pim_list(cmd, active_only: bool = False):
    """
    List eligible (and optionally active) PIM role assignments.

    Parameters
    ----------
    active_only : bool
        When True, only return assignments whose status is 'Active'.
    """
    from azext_pim._pim_client import PimClient

    client = PimClient(cmd.cli_ctx)

    try:
        assignments = client.list_eligible_assignments()
    except Exception as exc:
        raise CLIError(f"Failed to retrieve PIM role assignments: {exc}") from exc

    if active_only:
        assignments = [a for a in assignments if a.get("status") == "Active"]

    # Return the list — Azure CLI will serialise it as a table or JSON
    return assignments


# ---------------------------------------------------------------------------
# az pim activate
# ---------------------------------------------------------------------------

def pim_activate(
    cmd,
    roles: List[str],
    reason: str,
    duration: str = "2h",
):
    """
    Activate one or more eligible PIM role assignments in parallel.

    Parameters
    ----------
    roles    : list of role display names to activate
    reason   : justification string (required)
    duration : shorthand or ISO 8601 duration, default '2h'
    """
    from azext_pim._pim_client import PimClient, _duration_to_iso8601

    try:
        duration_iso = _duration_to_iso8601(duration)
    except ValueError as exc:
        raise CLIError(str(exc)) from exc

    client = PimClient.from_cli_context(cmd)

    # Resolve role names → eligible assignment metadata
    try:
        eligible = client.list_eligible_assignments()
    except Exception as exc:
        raise CLIError(f"Failed to retrieve eligible assignments: {exc}") from exc

    # Build lookup: display name (case-insensitive) → assignment
    eligible_map = {a["roleDefinitionName"].lower(): a for a in eligible}

    to_activate = []
    for role in roles:
        key = role.lower()
        if key not in eligible_map:
            raise CLIError(
                f"Role '{role}' is not in your eligible assignments "
                f"or is already active. Run `az pim list` to see available roles."
            )
        entry = eligible_map[key]
        if entry.get("status") == "Active":
            logger.warning("Role '%s' is already active — skipping.", role)
            continue
        to_activate.append(entry)

    if not to_activate:
        return {"message": "No roles to activate."}

    results = []
    errors = []

    def _activate_one(entry):
        return client.activate_role(
            role_definition_id=entry["roleDefinitionId"],
            role_definition_name=entry["roleDefinitionName"],
            principal_id=entry["principalId"],
            duration_iso=duration_iso,
            reason=reason,
        )

    with concurrent.futures.ThreadPoolExecutor(max_workers=len(to_activate)) as pool:
        future_to_role = {
            pool.submit(_activate_one, entry): entry["roleDefinitionName"]
            for entry in to_activate
        }
        for future in concurrent.futures.as_completed(future_to_role):
            role_name = future_to_role[future]
            try:
                result = future.result()
                results.append(
                    {
                        "role": role_name,
                        "status": result.get("properties", {}).get(
                            "status", "Submitted"
                        ),
                        "requestName": result.get("name", ""),
                        "duration": duration_iso,
                        "justification": reason,
                    }
                )
                logger.info("Activation request submitted for role '%s'.", role_name)
            except Exception as exc:  # pylint: disable=broad-except
                errors.append({"role": role_name, "error": str(exc)})
                logger.error(
                    "Failed to activate role '%s': %s", role_name, exc
                )

    if errors and not results:
        raise CLIError(
            "All activation requests failed:\n"
            + "\n".join(f"  {e['role']}: {e['error']}" for e in errors)
        )

    if errors:
        for e in errors:
            logger.warning("Activation failed for '%s': %s", e["role"], e["error"])

    return results


# ---------------------------------------------------------------------------
# az pim deactivate
# ---------------------------------------------------------------------------

def pim_deactivate(cmd, roles: List[str]):
    """
    Deactivate one or more currently active PIM role assignments in parallel.

    Parameters
    ----------
    roles : list of role display names to deactivate
    """
    from azext_pim._pim_client import PimClient

    client = PimClient.from_cli_context(cmd)

    try:
        assignments = client.list_eligible_assignments()
    except Exception as exc:
        raise CLIError(f"Failed to retrieve active assignments: {exc}") from exc

    # Only active assignments are valid targets
    active_map = {
        a["roleDefinitionName"].lower(): a
        for a in assignments
        if a.get("status") == "Active"
    }

    to_deactivate = []
    for role in roles:
        key = role.lower()
        if key not in active_map:
            raise CLIError(
                f"Role '{role}' is not currently active. "
                "Run `az pim list --active` to see active roles."
            )
        to_deactivate.append(active_map[key])

    if not to_deactivate:
        return {"message": "No roles to deactivate."}

    results = []
    errors = []

    def _deactivate_one(entry):
        return client.deactivate_role(
            role_definition_id=entry["roleDefinitionId"],
            role_definition_name=entry["roleDefinitionName"],
            principal_id=entry["principalId"],
        )

    with concurrent.futures.ThreadPoolExecutor(max_workers=len(to_deactivate)) as pool:
        future_to_role = {
            pool.submit(_deactivate_one, entry): entry["roleDefinitionName"]
            for entry in to_deactivate
        }
        for future in concurrent.futures.as_completed(future_to_role):
            role_name = future_to_role[future]
            try:
                result = future.result()
                results.append(
                    {
                        "role": role_name,
                        "status": result.get("properties", {}).get(
                            "status", "Submitted"
                        ),
                        "requestName": result.get("name", ""),
                    }
                )
                logger.info("Deactivation request submitted for role '%s'.", role_name)
            except Exception as exc:  # pylint: disable=broad-except
                errors.append({"role": role_name, "error": str(exc)})
                logger.error(
                    "Failed to deactivate role '%s': %s", role_name, exc
                )

    if errors and not results:
        raise CLIError(
            "All deactivation requests failed:\n"
            + "\n".join(f"  {e['role']}: {e['error']}" for e in errors)
        )

    if errors:
        for e in errors:
            logger.warning(
                "Deactivation failed for '%s': %s", e["role"], e["error"]
            )

    return results
