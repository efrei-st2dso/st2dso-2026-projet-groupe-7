# Entirely mocked: these tests never authenticate or create Azure resources.
mock_provider "azurerm" {
  mock_data "azurerm_resource_group" {
    defaults = {
      id   = "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/rg-st2dso-projet-groupe-7"
      name = "rg-st2dso-projet-groupe-7"
    }
  }
}
variables {
  resource_group_name          = "rg-st2dso-projet-groupe-7"
  container_app_environment_id = "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/shared/providers/Microsoft.App/managedEnvironments/cae-st2dso-partage"
  image                        = "ghcr.io/efrei-st2dso/st2dso-2026-projet-groupe-7@sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  github_oauth_client_id       = "synthetic-client-id"
  agent_github_ids             = [104194626, 124362575]
}
run "safe_architecture" {
  command = plan
  assert {
    condition     = azurerm_storage_account.vault.shared_access_key_enabled == false && azurerm_storage_container.documents.container_access_type == "private"
    error_message = "Le coffre doit interdire les clés partagées et l'accès anonyme."
  }
  assert {
    condition     = azurerm_container_app.vault.ingress[0].allow_insecure_connections == false
    error_message = "L'entrée publique doit imposer HTTPS."
  }
  assert {
    condition     = azurerm_container_app_job.purge.schedule_trigger_config[0].cron_expression == "0 * * * *"
    error_message = "La purge doit tourner chaque heure."
  }
}
run "reject_wrong_group" {
  command = plan
  variables {
    resource_group_name = "other-project"
  }
  expect_failures = [var.resource_group_name]
}
run "reject_mutable_image" {
  command = plan
  variables {
    image = "ghcr.io/efrei-st2dso/st2dso-2026-projet-groupe-7:latest"
  }
  expect_failures = [var.image]
}

run "reject_esn_agent" {
  command = plan
  variables {
    agent_github_ids = [104194626, 125288108]
  }
  expect_failures = [var.agent_github_ids]
}
