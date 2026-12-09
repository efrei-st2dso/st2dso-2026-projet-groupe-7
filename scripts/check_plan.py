"""Fail closed on dangerous production settings in the exact plan being applied."""

import json
import re
import sys

RG = "rg-st2dso-projet-groupe-7"
EXPECTED = {
    "azurerm_storage_account.vault",
    "azurerm_storage_container.metadata",
    "azurerm_storage_container.documents",
    "azurerm_storage_container.auth",
    "azurerm_user_assigned_identity.app",
    "azurerm_role_assignment.blob",
    "azurerm_container_app.vault",
    "azurerm_container_app_job.purge",
}
IMAGE = re.compile(r"ghcr\.io/efrei-st2dso/st2dso-2026-projet-groupe-7@sha256:[0-9a-f]{64}")


def evaluate(plan):
    errors = []
    changes = {
        r["address"]: r
        for r in plan.get("resource_changes", [])
        if r.get("mode", "managed") == "managed"
    }
    if set(changes) != EXPECTED:
        errors.append("Resource inventory differs from approved architecture")
    for address, resource in changes.items():
        after = resource["change"].get("after")
        if "delete" in resource["change"]["actions"]:
            errors.append(f"{address}: deletion/replacement requires a reviewed migration")
        if not after:
            continue
        if "resource_group_name" in after and after["resource_group_name"] != RG:
            errors.append(f"{address}: resource group")
        kind = resource["type"]
        if kind == "azurerm_storage_account":
            required = {
                "shared_access_key_enabled": False,
                "https_traffic_only_enabled": True,
                "allow_nested_items_to_be_public": False,
                "min_tls_version": "TLS1_2",
                "account_tier": "Standard",
                "account_replication_type": "LRS",
            }
            for key, value in required.items():
                if after.get(key) != value:
                    errors.append(f"{address}: unsafe or unknown {key}")
            for props in after.get("blob_properties", []):
                if props.get("versioning_enabled") is not False or props.get(
                    "delete_retention_policy"
                ):
                    errors.append(f"{address}: retained document versions")
        if kind == "azurerm_storage_container" and after.get("container_access_type") != "private":
            errors.append(f"{address}: public blob container")
        if kind in {"azurerm_container_app", "azurerm_container_app_job"}:
            if (
                not after.get("container_app_environment_id", "")
                .lower()
                .endswith("/managedenvironments/cae-st2dso-partage")
            ):
                errors.append(f"{address}: shared environment required")
            if after.get("secret"):
                errors.append(f"{address}: production secrets prohibited")
            for template in after.get("template", []):
                if kind == "azurerm_container_app" and template.get("max_replicas", 999) > 2:
                    errors.append(f"{address}: replica budget")
                for container in template.get("container", []):
                    if not IMAGE.fullmatch(container.get("image", "")):
                        errors.append(f"{address}: image digest")
                    env = {v["name"]: v.get("value") for v in container.get("env", [])}
                    if env.get("PORTELUNE_ENV") != "production":
                        errors.append(f"{address}: production mode required")
                    if not re.fullmatch(
                        r"[A-Za-z0-9_.-]{10,100}", env.get("GITHUB_OAUTH_CLIENT_ID", "")
                    ):
                        errors.append(f"{address}: registered GitHub OAuth client required")
                    try:
                        agents = json.loads(env.get("GITHUB_AGENT_IDS", "null"))
                        if (
                            not isinstance(agents, list)
                            or len(set(agents)) < 2
                            or any(
                                type(agent) is not int
                                or agent not in {104194626, 124362575, 134039655}
                                for agent in agents
                            )
                        ):
                            errors.append(f"{address}: employee agent list required; ESN excluded")
                    except (ValueError, TypeError):
                        errors.append(f"{address}: invalid agent list")
                    if env.get("PUBLIC_ORIGIN") != (
                        "https://projet-g7-portelune."
                        "wonderfulcliff-67725120.francecentral.azurecontainerapps.io"
                    ):
                        errors.append(f"{address}: unexpected public origin")
            if kind == "azurerm_container_app":
                ingress = after.get("ingress", [])
                if len(ingress) != 1 or ingress[0].get("allow_insecure_connections") is not False:
                    errors.append(f"{address}: HTTPS required")
        if (
            kind == "azurerm_role_assignment"
            and after.get("role_definition_name") != "Storage Blob Data Contributor"
        ):
            errors.append(f"{address}: excessive runtime role")
    return errors


if __name__ == "__main__":
    errors = evaluate(json.load(open(sys.argv[1], encoding="utf-8")))
    for error in errors:
        print(error, file=sys.stderr)
    if errors:
        sys.exit(1)
    print("Infrastructure policy: PASS")
