import copy
import json

import pytest

from scripts.observe_arm import ReadError, get_arm, observe

BASE = (
    "/subscriptions/00000000-0000-0000-0000-000000000000/"
    "resourceGroups/rg-st2dso-projet-groupe-7/providers/"
)
STORAGE = BASE + "Microsoft.Storage/storageAccounts/stg7synthetic"
IDENTITY = BASE + "Microsoft.ManagedIdentity/userAssignedIdentities/runtime"
APP = BASE + "Microsoft.App/containerApps/projet-g7-portelune"
JOB = BASE + "Microsoft.App/jobs/projet-g7-portelune-purge"
ROLE = BASE + "Microsoft.Authorization/roleAssignments/role"


def fixture():
    # Synthetic ARM and Terraform structures, never production evidence.
    tags = {"project": "portelune", "group": "7", "managed_by": "terraform"}
    common = {"location": "francecentral", "tags": tags}
    storage = dict(
        common,
        id=STORAGE,
        account_tier="Standard",
        account_replication_type="LRS",
        min_tls_version="TLS1_2",
        https_traffic_only_enabled=True,
        shared_access_key_enabled=False,
        allow_nested_items_to_be_public=False,
        public_network_access_enabled=True,
        default_to_oauth_authentication=True,
        blob_properties=[{"versioning_enabled": False}],
        primary_access_key="planted-key",
    )
    blob = {"isVersioningEnabled": False}
    live = {
        STORAGE: dict(
            common,
            sku={"name": "Standard_LRS"},
            properties={
                "minimumTlsVersion": "TLS1_2",
                "supportsHttpsTrafficOnly": True,
                "allowSharedKeyAccess": False,
                "allowBlobPublicAccess": False,
                "publicNetworkAccess": "Enabled",
                "defaultToOAuthAuthentication": True,
            },
        ),
        STORAGE + "/blobServices/default": {"properties": blob},
        IDENTITY: dict(common),
    }
    values = {
        "azurerm_storage_account.vault": storage,
        "azurerm_user_assigned_identity.app": dict(common, id=IDENTITY),
    }
    for name in ["metadata", "documents", "auth"]:
        resource_id = STORAGE + "/blobServices/default/containers/" + name
        values["azurerm_storage_container." + name] = {
            "id": resource_id,
            "container_access_type": "private",
            "metadata": {},
        }
        live[resource_id] = {"properties": {"publicAccess": "None"}}
    values["azurerm_role_assignment.blob"] = {
        "id": ROLE,
        "scope": STORAGE,
        "principal_id": "runtime-principal",
        "role_definition_id": BASE + "Microsoft.Authorization/roleDefinitions/blob-contributor",
    }
    live[ROLE] = {
        "properties": {
            "scope": STORAGE,
            "principalId": "runtime-principal",
            "roleDefinitionId": values["azurerm_role_assignment.blob"]["role_definition_id"],
        }
    }
    environment = "/managedenvironments/cae-st2dso-partage"
    for address, resource_id, is_app in [
        ("azurerm_container_app.vault", APP, True),
        ("azurerm_container_app_job.purge", JOB, False),
    ]:
        container = {
            "name": "vault" if is_app else "purge",
            "image": "ghcr.io/test@sha256:" + "a" * 64,
            "cpu": 0.25,
            "memory": "0.5Gi",
            "env": [{"name": "PUBLIC_VALUE", "value": "planted-value"}],
        }
        template = {"container": [container]}
        arm_container = {
            "name": container["name"],
            "image": container["image"],
            "resources": {"cpu": 0.25, "memory": "0.5Gi"},
            "env": container["env"],
        }
        config = {"secrets": [], "registries": []}
        arm_template = {"containers": [arm_container]}
        values[address] = dict(
            common,
            id=resource_id,
            container_app_environment_id=environment,
            template=[template],
            identity=[{"type": "UserAssigned", "identity_ids": [IDENTITY]}],
        )
        props = {
            "managedEnvironmentId" if is_app else "environmentId": environment,
            "template": arm_template,
            "configuration": config,
        }
        live[resource_id] = dict(
            common,
            properties=props,
            identity={"type": "UserAssigned", "userAssignedIdentities": {IDENTITY: {}}},
        )
        if is_app:
            values[address].update(
                revision_mode="Single",
                ingress=[
                    {
                        "external_enabled": True,
                        "allow_insecure_connections": False,
                        "target_port": 8000,
                        "transport": "http",
                        "traffic_weight": [{"latest_revision": True, "percentage": 100}],
                    }
                ],
            )
            template.update(
                min_replicas=0,
                max_replicas=2,
                http_scale_rule=[{"name": "requests", "concurrent_requests": "20"}],
            )
            config.update(
                activeRevisionsMode="Single",
                ingress={
                    "external": True,
                    "allowInsecure": False,
                    "targetPort": 8000,
                    "transport": "Http",
                    "traffic": [{"latestRevision": True, "weight": 100}],
                },
            )
            arm_template["scale"] = {
                "minReplicas": 0,
                "maxReplicas": 2,
                "rules": [{"name": "requests", "http": {"metadata": {"concurrentRequests": "20"}}}],
            }
            for kind, remote in [
                ("liveness_probe", "Liveness"),
                ("readiness_probe", "Readiness"),
                ("startup_probe", "Startup"),
            ]:
                container[kind] = [{"path": "/healthz", "port": 8000, "transport": "HTTP"}]
                arm_container.setdefault("probes", []).append(
                    {
                        "type": remote,
                        "httpGet": {"path": "/healthz", "port": 8000, "scheme": "HTTP"},
                    }
                )
        else:
            values[address].update(
                replica_timeout_in_seconds=600,
                replica_retry_limit=2,
                schedule_trigger_config=[
                    {
                        "cron_expression": "0 * * * *",
                        "parallelism": 1,
                        "replica_completion_count": 1,
                    }
                ],
            )
            config.update(
                triggerType="Schedule",
                replicaTimeout=600,
                replicaRetryLimit=2,
                scheduleTriggerConfig={
                    "cronExpression": "0 * * * *",
                    "parallelism": 1,
                    "replicaCompletionCount": 1,
                },
            )
    state = {
        "values": {
            "root_module": {
                "resources": [
                    {
                        "address": address,
                        "mode": "managed",
                        "type": address.split(".")[0],
                        "values": value,
                    }
                    for address, value in values.items()
                ]
            }
        }
    }
    return copy.deepcopy(state), copy.deepcopy(live)


def test_observation_clean_and_never_exports_values():
    state, live = fixture()
    report, status = observe(state, fetch=lambda key, _: live[key])
    assert status == 0
    assert len(report["checked_fields"]) == 8
    assert "planted" not in json.dumps(report)
    assert "00000000" not in json.dumps(report)


@pytest.mark.parametrize(
    "mutation",
    ["tag", "public", "http", "key", "image", "secret", "purge", "role", "delete", "replicas"],
)
def test_live_security_or_tag_changes_detected(mutation):
    state, live = fixture()
    if mutation == "tag":
        live[STORAGE]["tags"]["manual"] = "planted-secret-value"
    elif mutation == "public":
        live[STORAGE + "/blobServices/default/containers/documents"]["properties"][
            "publicAccess"
        ] = "Blob"
    elif mutation in ["http", "key"]:
        live[STORAGE]["properties"][
            "supportsHttpsTrafficOnly" if mutation == "http" else "allowSharedKeyAccess"
        ] = mutation == "key"
    elif mutation == "replicas":
        live[APP]["properties"]["template"]["scale"]["minReplicas"] = 1
    elif mutation == "image":
        live[APP]["properties"]["template"]["containers"][0]["image"] = "evil:latest"
    elif mutation == "secret":
        live[APP]["properties"]["configuration"]["secrets"] = [{"name": "private-name"}]
    elif mutation == "purge":
        live[JOB]["properties"]["configuration"]["scheduleTriggerConfig"]["cronExpression"] = (
            "0 0 1 1 *"
        )
    elif mutation == "role":
        live[ROLE]["properties"]["roleDefinitionId"] = "owner"
    else:
        live[APP] = None
    report, status = observe(state, fetch=lambda key, _: live[key])
    assert status == 2
    assert report["drift"]
    assert "planted" not in json.dumps(report)
    assert "private-name" not in json.dumps(report)


def test_read_failure_and_missing_state_fail_closed():
    state, _ = fixture()

    def denied(*_):
        raise ReadError("arm-read-denied-or-failed")

    report, status = observe(state, fetch=denied)
    assert status == 1 and len(report["read_errors"]) == 8
    assert observe({})[1] == 1
    assert observe({}, allow_empty=True)[1] == 0


def test_azure_null_minimum_means_default_zero():
    state, live = fixture()
    live[APP]["properties"]["template"]["scale"]["minReplicas"] = None
    assert observe(state, fetch=lambda key, _: live[key])[1] == 0


def test_arm_reader_rejects_another_group_before_network(monkeypatch):
    monkeypatch.setenv("ARM_SUBSCRIPTION_ID", "00000000-0000-0000-0000-000000000000")
    with pytest.raises(ReadError, match="resource-outside-project"):
        get_arm(
            BASE.replace("groupe-7", "groupe-8") + "Microsoft.Storage/storageAccounts/other",
            "2025-08-01",
        )
    with pytest.raises(ReadError, match="resource-outside-project"):
        get_arm(BASE + "Microsoft.Storage/storageAccounts/../../other", "2025-08-01")
