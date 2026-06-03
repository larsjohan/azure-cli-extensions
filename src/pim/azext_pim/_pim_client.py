"""
Thin wrapper around the Azure Privileged Identity Management REST API
(roleEligibilityScheduleInstances + roleAssignmentScheduleRequests).

Docs:
  https://learn.microsoft.com/en-us/rest/api/authorization/role-eligibility-schedule-instances
  https://learn.microsoft.com/en-us/rest/api/authorization/role-assignment-schedule-requests
"""

import uuid
from typing import List, Dict, Any

# ARM base URL
_ARM_BASE = "https://management.azure.com"

# PIM uses the Authorization RP at scope /subscriptions/{sub}
_API_VERSION = "2020-10-01"


class PimClient:
    """
    Wraps PIM REST calls using the Azure CLI credential/session infrastructure.

    Parameters
    ----------
    cli_ctx : azure.cli.core.AzCli
        The live CLI context (contains credential + subscription info).
    """

    def __init__(self, cli_ctx=None):
        from azure.cli.core._profile import Profile
        self._cli_ctx = cli_ctx
        self._profile = Profile(cli_ctx=self._cli_ctx)
        self._subscription_id = self._profile.get_subscription_id()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _get_token(self) -> str:
        _, _, token = self._profile.get_raw_token(resource=_ARM_BASE, scopes=[f"{_ARM_BASE}/.default"], subscription=self._subscription_id)
        return token

    def _headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self._get_token()}",
            "Content-Type": "application/json",
        }

    def _scope(self) -> str:
        return f"/providers/Microsoft.Subscription/subscriptions/{self._subscription_id}"

    def _arm_get(self, path: str) -> Any:
        import urllib.request
        import json

        url = f"{_ARM_BASE}{path}"
        print(f"GET ", url)
        req = urllib.request.Request(url, headers=self._headers(), method="GET")
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read())

    def _arm_put(self, path: str, body: Dict) -> Any:
        import urllib.request
        import json

        url = f"{_ARM_BASE}{path}"
        data = json.dumps(body).encode()
        req = urllib.request.Request(
            url, data=data, headers=self._headers(), method="PUT"
        )
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read())

    def _arm_delete(self, path: str) -> None:
        import urllib.request

        url = f"{_ARM_BASE}{path}"
        req = urllib.request.Request(url, headers=self._headers(), method="DELETE")
        with urllib.request.urlopen(req):
            pass

    # ------------------------------------------------------------------
    # Role definition helpers
    # ------------------------------------------------------------------

    def _get_role_definitions(self) -> Dict[str, Dict]:
        """Return a mapping of roleDefinitionId → definition dict."""
        path = (
            f"{self._scope()}/providers/Microsoft.Authorization/roleDefinitions"
            f"?api-version={_API_VERSION}"
        )
        result = self._arm_get(path)
        defs = {}
        for item in result.get("value", []):
            defs[item["id"]] = item
        return defs

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def list_eligible_assignments(self) -> List[Dict]:
        """
        Return a list of dicts, one per eligible role assignment, augmented with:
          - roleDefinitionName
          - status ('Active' or 'Eligible')
          - activeAssignmentName (present when status=='Active')
        """
        scope = self._scope()

        # 1. Fetch eligible schedule instances (what I'm allowed to activate)
        eligible_path = (
            f"{scope}/providers/Microsoft.Authorization"
            f"/roleEligibilityScheduleInstances"
            f"?api-version={_API_VERSION}&$filter=asTarget()"
        )
        eligible_data = self._arm_get(eligible_path)
        eligible_items = eligible_data.get("value", [])

        # 2. Fetch currently active assignment schedule instances
        active_path = (
            f"{scope}/providers/Microsoft.Authorization"
            f"/roleAssignmentScheduleInstances"
            f"?api-version={_API_VERSION}&$filter=asTarget()"
        )
        active_data = self._arm_get(active_path)
        active_items = active_data.get("value", [])

        # Build a quick lookup: roleDefinitionId → active assignment info
        active_by_role_def: Dict[str, Dict] = {}
        for item in active_items:
            props = item.get("properties", {})
            # Only track PIM-activated assignments (not permanent ones)
            if props.get("assignmentType") == "Activated":
                role_def_id = props.get("roleDefinitionId", "")
                active_by_role_def[role_def_id] = item

        # Build the output list
        results = []
        for item in eligible_items:
            props = item.get("properties", {})
            role_def_id = props.get("roleDefinitionId", "")
            role_def_name = (
                props.get("expandedProperties", {})
                .get("roleDefinition", {})
                .get("displayName", role_def_id.split("/")[-1])
            )
            scope_display = (
                props.get("expandedProperties", {})
                .get("scope", {})
                .get("displayName", scope)
            )

            entry = {
                "roleDefinitionId": role_def_id,
                "roleDefinitionName": role_def_name,
                "scope": scope,
                "scopeDisplayName": scope_display,
                "principalId": props.get("principalId", ""),
                "eligibleScheduleId": item.get("id", ""),
                "startDateTime": props.get("startDateTime", ""),
                "endDateTime": props.get("endDateTime", ""),
            }

            if role_def_id in active_by_role_def:
                entry["status"] = "Active"
                active_props = active_by_role_def[role_def_id].get("properties", {})
                entry["activeSince"] = active_props.get("startDateTime", "")
                entry["activeUntil"] = active_props.get("endDateTime", "")
                entry["activeAssignmentName"] = active_by_role_def[role_def_id].get(
                    "name", ""
                )
            else:
                entry["status"] = "Eligible"

            results.append(entry)

        return results

    def activate_role(
        self,
        role_definition_id: str,
        role_definition_name: str,
        principal_id: str,
        duration_iso: str,
        reason: str,
    ) -> Dict:
        """
        Submit a roleAssignmentScheduleRequest to activate a PIM role.
        Returns the request object from the API.
        """
        request_name = str(uuid.uuid4())
        scope = self._scope()
        path = (
            f"{scope}/providers/Microsoft.Authorization"
            f"/roleAssignmentScheduleRequests/{request_name}"
            f"?api-version={_API_VERSION}"
        )
        body = {
            "properties": {
                "principalId": principal_id,
                "roleDefinitionId": role_definition_id,
                "requestType": "SelfActivate",
                "justification": reason,
                "scheduleInfo": {
                    "expiration": {
                        "type": "AfterDuration",
                        "duration": duration_iso,
                    }
                },
            }
        }
        result = self._arm_put(path, body)
        result["_roleDefinitionName"] = role_definition_name
        return result

    def deactivate_role(
        self,
        role_definition_id: str,
        role_definition_name: str,
        principal_id: str,
    ) -> Dict:
        """
        Submit a roleAssignmentScheduleRequest to self-deactivate a PIM role.
        Returns the request object from the API.
        """
        request_name = str(uuid.uuid4())
        scope = self._scope()
        path = (
            f"{scope}/providers/Microsoft.Authorization"
            f"/roleAssignmentScheduleRequests/{request_name}"
            f"?api-version={_API_VERSION}"
        )
        body = {
            "properties": {
                "principalId": principal_id,
                "roleDefinitionId": role_definition_id,
                "requestType": "SelfDeactivate",
            }
        }
        result = self._arm_put(path, body)
        result["_roleDefinitionName"] = role_definition_name
        return result
