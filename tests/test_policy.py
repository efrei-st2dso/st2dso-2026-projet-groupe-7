import copy

import pytest

from scripts.check_plan import EXPECTED, evaluate
from scripts.check_release import check


def safe_plan():
    # Synthetic fixture, not an Azure/Terraform execution result.
    resources = []
    for address in sorted(EXPECTED):
        kind = address.split(".")[0]
        after = {"resource_group_name": "rg-st2dso-projet-groupe-7"}
        if kind == "azurerm_storage_account":
            after.update(
                shared_access_key_enabled=False,
                https_traffic_only_enabled=True,
                allow_nested_items_to_be_public=False,
                min_tls_version="TLS1_2",
                account_tier="Standard",
                account_replication_type="LRS",
                blob_properties=[{"versioning_enabled": False}],
            )
        if kind == "azurerm_storage_container":
            after["container_access_type"] = "private"
        if kind in {"azurerm_container_app", "azurerm_container_app_job"}:
            after.update(
                container_app_environment_id="/managedenvironments/cae-st2dso-partage",
                template=[
                    {
                        "max_replicas": 2,
                        "container": [
                            {
                                "image": "ghcr.io/efrei-st2dso/st2dso-2026-projet-groupe-7@sha256:"
                                + "a" * 64,
                                "env": [
                                    {"name": "PORTELUNE_ENV", "value": "production"},
                                    {
                                        "name": "GITHUB_OAUTH_CLIENT_ID",
                                        "value": "synthetic-client-id",
                                    },
                                    {"name": "GITHUB_AGENT_IDS", "value": "[104194626,124362575]"},
                                    {
                                        "name": "PUBLIC_ORIGIN",
                                        "value": "https://projet-g7-portelune.wonderfulcliff-67725120.francecentral.azurecontainerapps.io",
                                    },
                                ],
                            }
                        ],
                    }
                ],
            )
            if kind == "azurerm_container_app":
                after["ingress"] = [{"allow_insecure_connections": False}]
        if kind == "azurerm_role_assignment":
            after["role_definition_name"] = "Storage Blob Data Contributor"
        resources.append(
            {"address": address, "type": kind, "change": {"after": after, "actions": ["create"]}}
        )
    return {"resource_changes": resources}


def test_safe_plan_accepted():
    assert evaluate(safe_plan()) == []


@pytest.mark.parametrize(
    "address,key,value",
    [
        ("azurerm_storage_account.vault", "shared_access_key_enabled", True),
        ("azurerm_storage_account.vault", "min_tls_version", "TLS1_0"),
        ("azurerm_storage_container.documents", "container_access_type", "blob"),
        ("azurerm_role_assignment.blob", "role_definition_name", "Owner"),
        ("azurerm_container_app.vault", "ingress", [{"allow_insecure_connections": True}]),
        ("azurerm_container_app.vault", "template", [{"container": [{"image": "evil:latest"}]}]),
    ],
)
def test_unsafe_mutations_blocked(address, key, value):
    plan = safe_plan()
    resource = next(r for r in plan["resource_changes"] if r["address"] == address)
    resource["change"]["after"][key] = value
    assert evaluate(plan)


def test_missing_resource_and_deletion_blocked():
    plan = safe_plan()
    removed = copy.deepcopy(plan)
    removed["resource_changes"].pop()
    assert evaluate(removed)
    plan["resource_changes"][0]["change"]["actions"] = ["delete", "create"]
    assert evaluate(plan)


def test_release_fails_with_unconfirmed_governance():
    assert check({})


def test_release_rejects_esn_approval_and_initiation():
    from scripts.check_release import REQUIRED

    env = dict.fromkeys(REQUIRED, "configured")
    env.update(
        PROTECTIONS_VERIFIED="true",
        RELEASE_APPROVERS='["employee1","employee2"]',
        TF_VAR_agent_github_ids="[104194626,124362575]",
        ESN_LOGIN="contractor",
        GITHUB_ACTOR="employee1",
    )
    assert check(env, deployment=True) == []
    env["GITHUB_ACTOR"] = "contractor"
    assert check(env) == []  # ESN may contribute and obtain a read-only plan.
    assert check(env, deployment=True)
    env["GITHUB_ACTOR"] = "employee1"
    env["RELEASE_APPROVERS"] = '["employee1","contractor"]'
    assert check(env)


def test_first_plan_with_no_or_empty_image_gets_only_the_preview():
    from scripts.plan_image import PREFIX, select

    assert select({}) == PREFIX + "0" * 64
    assert select({"image": {"value": ""}}) == PREFIX + "0" * 64
    real = PREFIX + "b" * 64
    assert select({"image": {"value": real}}) == real
    with pytest.raises(ValueError):
        select({"image": {"value": "evil:latest"}})
