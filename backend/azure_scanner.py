"""
azure_scanner.py

Wraps the Azure CLI (`az`) to list resource groups and enumerate resources
inside a given resource group. All calls shell out to `az` via subprocess
and parse the JSON output.
"""

import json
import shutil
import subprocess
from typing import Any, Dict, List


class AzureCLIError(Exception):
    """Raised when the Azure CLI is missing, not logged in, or a command fails."""

    def __init__(self, message: str, code: str = "azure_cli_error"):
        super().__init__(message)
        self.message = message
        self.code = code


def _ensure_az_installed() -> None:
    if shutil.which("az") is None:
        raise AzureCLIError(
            "Azure CLI ('az') was not found on PATH. Install it from "
            "https://learn.microsoft.com/cli/azure/install-azure-cli and run 'az login'.",
            code="az_not_installed",
        )


def _run_az(args: List[str], timeout: int = 60) -> Any:
    """Run an `az` command and return parsed JSON output."""
    _ensure_az_installed()
    try:
        result = subprocess.run(
            ["az", *args],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise AzureCLIError(f"Azure CLI command timed out: az {' '.join(args)}") from exc

    if result.returncode != 0:
        stderr = (result.stderr or "").strip()
        if "az login" in stderr.lower() or "please run" in stderr.lower():
            raise AzureCLIError(
                "Not logged in to Azure CLI. Run 'az login' and try again.",
                code="not_logged_in",
            )
        if "could not be found" in stderr.lower() or "resourcegroupnotfound" in stderr.lower():
            raise AzureCLIError(
                f"Resource group not found or invalid: {stderr or 'unknown error'}",
                code="invalid_resource_group",
            )
        raise AzureCLIError(stderr or "Unknown Azure CLI error", code="az_command_failed")

    stdout = (result.stdout or "").strip()
    if not stdout:
        return []

    try:
        return json.loads(stdout)
    except json.JSONDecodeError as exc:
        raise AzureCLIError(f"Failed to parse Azure CLI JSON output: {exc}") from exc


def list_resource_groups() -> List[Dict[str, Any]]:
    """Return all resource groups visible to the logged-in Azure account."""
    raw = _run_az(["group", "list", "-o", "json"])
    return [
        {
            "name": rg.get("name"),
            "location": rg.get("location"),
            "id": rg.get("id"),
            "tags": rg.get("tags") or {},
        }
        for rg in raw
    ]


def list_resources(resource_group: str) -> List[Dict[str, Any]]:
    """Return all resources inside the given resource group, structured for analysis."""
    if not resource_group or not resource_group.strip():
        raise AzureCLIError("resource_group is required", code="invalid_resource_group")

    raw = _run_az(
        ["resource", "list", "--resource-group", resource_group, "-o", "json"]
    )

    resources = []
    for item in raw:
        resources.append(
            {
                "name": item.get("name"),
                "type": item.get("type"),
                "location": item.get("location"),
                "sku": item.get("sku"),
                "tags": item.get("tags") or {},
                "id": item.get("id"),
                "kind": item.get("kind"),
            }
        )
    return resources
