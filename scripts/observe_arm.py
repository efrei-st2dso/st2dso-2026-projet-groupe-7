"""Observe managed settings through ARM GETs; never request or export secret values."""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from scripts.check_plan import EXPECTED, RG

VERSIONS = {
    "azurerm_storage_account": ("Microsoft.Storage/storageAccounts", "2025-08-01"),
    "azurerm_storage_container": ("Microsoft.Storage/storageAccounts", "2025-08-01"),
    "azurerm_user_assigned_identity": (
        "Microsoft.ManagedIdentity/userAssignedIdentities",
        "2023-01-31",
    ),
    "azurerm_role_assignment": ("Microsoft.Authorization/roleAssignments", "2022-04-01"),
    "azurerm_container_app": ("Microsoft.App/containerApps", "2025-07-01"),
    "azurerm_container_app_job": ("Microsoft.App/jobs", "2025-07-01"),
}


class ReadError(Exception):
    pass


def get_arm(resource_id, version):
    subscription = os.environ["ARM_SUBSCRIPTION_ID"]
    prefix = f"/subscriptions/{subscription}/resourceGroups/{RG}/providers/"
    if (
        not resource_id.lower().startswith(prefix.lower())
        or not re.fullmatch(r"/[A-Za-z0-9_./-]+", resource_id)
        or any(part in {".", ".."} for part in resource_id.split("/"))
    ):
        raise ReadError("resource-outside-project")
    # Fixed endpoint and argv, no shell and no caller-supplied URL or access token.
    executable = shutil.which("az")
    if executable is None:
        raise ReadError("azure-cli-unavailable")
    try:
        result = subprocess.run(  # noqa: S603
            [
                executable,
                "rest",
                "--method",
                "GET",
                "--url",
                f"https://management.azure.com{resource_id}?api-version={version}",
                "--output",
                "json",
            ],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ReadError("arm-read-unavailable") from error
    if result.returncode:
        if "ResourceNotFound" in result.stderr or "(NotFound)" in result.stderr:
            return None
        raise ReadError("arm-read-denied-or-failed")
    try:
        return json.loads(result.stdout)
    except ValueError as error:
        raise ReadError("invalid-arm-response") from error


def first(values):
    return (values or [{}])[0]


def location(value):
    return value.lower().replace(" ", "")


def containers(values, actual=False):
    result = []
    for item in values or []:
        resources = item.get("resources", {}) if actual else item
        env = sorted(
            (x["name"], x.get("value"), bool(x.get("secretRef" if actual else "secret_name")))
            for x in item.get("env", [])
        )
        result.append(
            {
                "name": item["name"],
                "image": item["image"],
                "cpu": resources.get("cpu"),
                "memory": resources.get("memory"),
                "env": env,
                "command": item.get("command") or [],
                "args": item.get("args") or [],
            }
        )
    return sorted(result, key=lambda x: x["name"])


def expected_settings(kind, value):
    if kind == "azurerm_storage_container":
        return {"access": value["container_access_type"], "metadata": value.get("metadata") or {}}
    if kind == "azurerm_role_assignment":
        return {key: value[key].lower() for key in ("scope", "role_definition_id", "principal_id")}
    settings = {"tags": value.get("tags") or {}, "location": location(value["location"])}
    if kind == "azurerm_user_assigned_identity":
        return settings
    if kind == "azurerm_storage_account":
        settings.update(
            {
                key: value[key]
                for key in (
                    "account_tier",
                    "account_replication_type",
                    "min_tls_version",
                    "https_traffic_only_enabled",
                    "shared_access_key_enabled",
                    "allow_nested_items_to_be_public",
                    "public_network_access_enabled",
                    "default_to_oauth_authentication",
                )
            }
        )
        blob = first(value.get("blob_properties"))
        settings["blob_retention"] = {
            "versioning": blob.get("versioning_enabled", False),
            "change_feed": blob.get("change_feed_enabled", False),
            "delete_retention": bool(blob.get("delete_retention_policy")),
            "container_retention": bool(blob.get("container_delete_retention_policy")),
        }
        return settings
    template = first(value["template"])
    identity = first(value["identity"])
    settings.update(
        {
            "environment": value["container_app_environment_id"].lower(),
            "identity_type": identity["type"].lower(),
            "identities": sorted(x.lower() for x in identity["identity_ids"]),
            "containers": containers(template["container"]),
            "secrets_present": bool(value.get("secret")),
            "registries_present": bool(value.get("registry")),
        }
    )
    if kind == "azurerm_container_app":
        ingress = first(value["ingress"])
        settings.update(
            {
                "revision_mode": value["revision_mode"].lower(),
                "ingress": {
                    "external": ingress["external_enabled"],
                    "insecure": ingress["allow_insecure_connections"],
                    "port": ingress["target_port"],
                    "transport": ingress["transport"].lower(),
                },
                "traffic": sorted(
                    (bool(x.get("latest_revision")), x["percentage"])
                    for x in ingress["traffic_weight"]
                ),
                "replicas": [template["min_replicas"], template["max_replicas"]],
                "http_scale": sorted(
                    (x["name"], x["concurrent_requests"], bool(x.get("authentication")))
                    for x in template.get("http_scale_rule", [])
                ),
                "dapr_present": bool(value.get("dapr")),
            }
        )
        probe_container = first(template["container"])
        settings["probes"] = sorted(
            (kind, probe["path"], probe["port"], probe["transport"].lower())
            for kind in ("liveness_probe", "readiness_probe", "startup_probe")
            for probe in probe_container.get(kind, [])
        )
    else:
        schedule = first(value["schedule_trigger_config"])
        settings["schedule"] = {
            "type": "schedule",
            "cron": schedule["cron_expression"],
            "parallelism": schedule["parallelism"],
            "completion": schedule["replica_completion_count"],
            "retry": value["replica_retry_limit"],
            "timeout": value["replica_timeout_in_seconds"],
        }
    return settings


def actual_settings(kind, value, blob=None):
    props = value.get("properties") or {}
    if kind == "azurerm_storage_container":
        access = props.get("publicAccess") or "None"
        return {
            "access": "private" if access == "None" else access.lower(),
            "metadata": props.get("metadata") or {},
        }
    if kind == "azurerm_role_assignment":
        return {
            key: props[remote].lower()
            for key, remote in (
                ("scope", "scope"),
                ("role_definition_id", "roleDefinitionId"),
                ("principal_id", "principalId"),
            )
        }
    settings = {"tags": value.get("tags") or {}, "location": location(value["location"])}
    if kind == "azurerm_user_assigned_identity":
        return settings
    if kind == "azurerm_storage_account":
        sku = value["sku"]["name"].split("_", 1)
        settings.update(
            {
                "account_tier": sku[0],
                "account_replication_type": sku[1],
                "min_tls_version": props.get("minimumTlsVersion"),
                "https_traffic_only_enabled": props.get("supportsHttpsTrafficOnly"),
                "shared_access_key_enabled": props.get("allowSharedKeyAccess"),
                "allow_nested_items_to_be_public": props.get("allowBlobPublicAccess"),
                "public_network_access_enabled": props.get("publicNetworkAccess") == "Enabled",
                "default_to_oauth_authentication": props.get("defaultToOAuthAuthentication"),
                "blob_retention": {
                    "versioning": blob.get("isVersioningEnabled", False),
                    "change_feed": (blob.get("changeFeed") or {}).get("enabled", False),
                    "delete_retention": (blob.get("deleteRetentionPolicy") or {}).get(
                        "enabled", False
                    ),
                    "container_retention": (blob.get("containerDeleteRetentionPolicy") or {}).get(
                        "enabled", False
                    ),
                },
            }
        )
        return settings
    template = props["template"]
    config = props["configuration"]
    identity = value["identity"]
    settings.update(
        {
            "environment": props[
                "managedEnvironmentId" if kind == "azurerm_container_app" else "environmentId"
            ].lower(),
            "identity_type": identity["type"].lower(),
            "identities": sorted(x.lower() for x in identity.get("userAssignedIdentities", {})),
            "containers": containers(template["containers"], actual=True),
            "secrets_present": bool(config.get("secrets")),
            "registries_present": bool(config.get("registries")),
        }
    )
    if kind == "azurerm_container_app":
        ingress = config["ingress"]
        scale = template["scale"]
        settings.update(
            {
                "revision_mode": config["activeRevisionsMode"].lower(),
                "ingress": {
                    "external": ingress["external"],
                    "insecure": ingress.get("allowInsecure", False),
                    "port": ingress["targetPort"],
                    "transport": ingress["transport"].lower(),
                },
                "traffic": sorted(
                    (bool(x.get("latestRevision")), x["weight"]) for x in ingress["traffic"]
                ),
                # ARM omits/defaults minReplicas as null when scale-to-zero is configured.
                "replicas": [scale.get("minReplicas") or 0, scale["maxReplicas"]],
                "http_scale": sorted(
                    (
                        x["name"],
                        (x.get("http") or {}).get("metadata", {}).get("concurrentRequests"),
                        bool((x.get("http") or {}).get("auth")),
                    )
                    for x in scale.get("rules", [])
                ),
                "dapr_present": bool(config.get("dapr")),
            }
        )
        probe_names = {
            "Liveness": "liveness_probe",
            "Readiness": "readiness_probe",
            "Startup": "startup_probe",
        }
        settings["probes"] = sorted(
            (
                probe_names.get(x["type"], "unknown"),
                (x.get("httpGet") or {}).get("path"),
                (x.get("httpGet") or {}).get("port"),
                (x.get("httpGet") or {}).get("scheme", "HTTP").lower(),
            )
            for x in first(template["containers"]).get("probes", [])
        )
    else:
        schedule = config["scheduleTriggerConfig"]
        settings["schedule"] = {
            "type": config["triggerType"].lower(),
            "cron": schedule["cronExpression"],
            "parallelism": schedule["parallelism"],
            "completion": schedule["replicaCompletionCount"],
            "retry": config["replicaRetryLimit"],
            "timeout": config["replicaTimeout"],
        }
    return settings


def observe(state, fetch=get_arm, allow_empty=False):
    resources = [
        x
        for x in state.get("values", {}).get("root_module", {}).get("resources", [])
        if x.get("mode") == "managed"
    ]
    report = {
        "method": "ARM GET vs Terraform state; no provider refresh or secret-value request",
        "drift": [],
        "read_errors": [],
        "checked_fields": {},
        "excluded": [
            "computed provider-only metadata",
            "secret values",
            "Queue and static websites",
        ],
        "raw_state_or_values_exported": False,
    }
    if not resources and allow_empty:
        report["status"] = "not-deployed"
        return report, 0
    if {r["address"] for r in resources} != EXPECTED:
        report["read_errors"].append({"reason": "unexpected-state-inventory"})
        return report, 1
    for resource in resources:
        address, kind, value = resource["address"], resource["type"], resource["values"]
        try:
            provider_path, version = VERSIONS[kind]
            if f"/providers/{provider_path}/".lower() not in value["id"].lower():
                raise ReadError("unexpected-resource-type")
            live = fetch(value["id"], version)
            if live is None:
                report["drift"].append(
                    {"address": address, "actions": ["delete"], "fields": ["existence"]}
                )
                continue
            blob = None
            if kind == "azurerm_storage_account":
                service = fetch(value["id"] + "/blobServices/default", version)
                if service is None:
                    raise ReadError("blob-service-unavailable")
                blob = service["properties"]
            wanted, actual = expected_settings(kind, value), actual_settings(kind, live, blob)
            report["checked_fields"][address] = sorted(wanted)
            fields = sorted(key for key in wanted if wanted[key] != actual[key])
            if fields:
                report["drift"].append(
                    {"address": address, "actions": ["update"], "fields": fields}
                )
        except ReadError as error:
            report["read_errors"].append({"address": address, "reason": str(error)})
        except (KeyError, TypeError, ValueError):
            report["read_errors"].append(
                {"address": address, "reason": "unsupported-response-or-state-shape"}
            )
    return report, 1 if report["read_errors"] else 2 if report["drift"] else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("state")
    parser.add_argument("--allow-empty", action="store_true")
    args = parser.parse_args()
    result, status = observe(json.loads(Path(args.state).read_text()), allow_empty=args.allow_empty)
    print(json.dumps(result, indent=2))
    sys.exit(status)
