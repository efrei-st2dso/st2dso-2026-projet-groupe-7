data "azurerm_resource_group" "project" {
  name = var.resource_group_name
}

locals {
  tags         = { project = "portelune", group = "7", managed_by = "terraform" }
  storage_name = "stg7${substr(sha256(data.azurerm_resource_group.project.id), 0, 18)}"
  runtime_env = {
    PORTELUNE_ENV              = "production"
    STORAGE_ACCOUNT_URL        = azurerm_storage_account.vault.primary_blob_endpoint
    MANAGED_IDENTITY_CLIENT_ID = azurerm_user_assigned_identity.app.client_id
    ENTRA_TENANT_ID            = var.entra_tenant_id
    ENTRA_AUDIENCE             = var.entra_audience
    AGENT_OBJECT_IDS           = join(",", var.agent_object_ids)
  }
}

resource "azurerm_user_assigned_identity" "app" {
  name                = "projet-g7-portelune-runtime"
  location            = var.location
  resource_group_name = data.azurerm_resource_group.project.name
  tags                = local.tags
}

resource "azurerm_storage_account" "vault" {
  name                            = local.storage_name
  location                        = var.location
  resource_group_name             = data.azurerm_resource_group.project.name
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  account_kind                    = "StorageV2"
  min_tls_version                 = "TLS1_2"
  https_traffic_only_enabled      = true
  shared_access_key_enabled       = false
  default_to_oauth_authentication = true
  allow_nested_items_to_be_public = false
  public_network_access_enabled   = true
  tags                            = local.tags
  blob_properties {
    versioning_enabled       = false
    change_feed_enabled      = false
    last_access_time_enabled = false
    # No soft deletion/version history: purge must actually remove synthetic documents.
  }
}

resource "azurerm_storage_container" "metadata" {
  name                  = "metadata"
  storage_account_id    = azurerm_storage_account.vault.id
  container_access_type = "private"
}
resource "azurerm_storage_container" "documents" {
  name                  = "documents"
  storage_account_id    = azurerm_storage_account.vault.id
  container_access_type = "private"
}

resource "azurerm_role_assignment" "blob" {
  scope                = azurerm_storage_account.vault.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = azurerm_user_assigned_identity.app.principal_id
}

resource "azurerm_container_app" "vault" {
  name                         = "projet-g7-portelune"
  resource_group_name          = data.azurerm_resource_group.project.name
  container_app_environment_id = var.container_app_environment_id
  revision_mode                = "Single"
  tags                         = local.tags
  identity {
    type         = "UserAssigned"
    identity_ids = [azurerm_user_assigned_identity.app.id]
  }
  ingress {
    external_enabled           = true
    allow_insecure_connections = false
    target_port                = 8000
    transport                  = "http"
    traffic_weight {
      latest_revision = true
      percentage      = 100
    }
  }
  template {
    min_replicas = 0
    max_replicas = 2
    http_scale_rule {
      name                = "requests"
      concurrent_requests = "20"
    }
    container {
      name   = "vault"
      image  = var.image
      cpu    = 0.25
      memory = "0.5Gi"
      dynamic "env" {
        for_each = local.runtime_env
        content {
          name  = env.key
          value = env.value
        }
      }
      liveness_probe {
        transport        = "HTTP"
        port             = 8000
        path             = "/healthz"
        initial_delay    = 10
        interval_seconds = 30
      }
      readiness_probe {
        transport        = "HTTP"
        port             = 8000
        path             = "/healthz"
        interval_seconds = 10
      }
      startup_probe {
        transport               = "HTTP"
        port                    = 8000
        path                    = "/healthz"
        interval_seconds        = 5
        failure_count_threshold = 30
      }
    }
  }
  depends_on = [azurerm_role_assignment.blob, azurerm_storage_container.metadata, azurerm_storage_container.documents]
}

resource "azurerm_container_app_job" "purge" {
  name                         = "projet-g7-portelune-purge"
  location                     = var.location
  resource_group_name          = data.azurerm_resource_group.project.name
  container_app_environment_id = var.container_app_environment_id
  replica_timeout_in_seconds   = 600
  replica_retry_limit          = 2
  tags                         = local.tags
  identity {
    type         = "UserAssigned"
    identity_ids = [azurerm_user_assigned_identity.app.id]
  }
  schedule_trigger_config {
    cron_expression          = "0 * * * *"
    parallelism              = 1
    replica_completion_count = 1
  }
  template {
    container {
      name    = "purge"
      image   = var.image
      cpu     = 0.25
      memory  = "0.5Gi"
      command = ["python", "-m", "portelune.purge"]
      dynamic "env" {
        for_each = local.runtime_env
        content {
          name  = env.key
          value = env.value
        }
      }
    }
  }
  depends_on = [azurerm_role_assignment.blob, azurerm_storage_container.metadata, azurerm_storage_container.documents]
}

resource "azurerm_monitor_action_group" "security" {
  name                = "projet-g7-portelune-alerts"
  resource_group_name = data.azurerm_resource_group.project.name
  short_name          = "g7security"
  tags                = local.tags
  email_receiver {
    name                    = "on-call"
    email_address           = var.alert_email
    use_common_alert_schema = true
  }
}

resource "azurerm_monitor_metric_alert" "attack" {
  name                = "projet-g7-portelune-access-denied"
  resource_group_name = data.azurerm_resource_group.project.name
  scopes              = [azurerm_container_app.vault.id]
  description         = "Au moins 10 refus HTTP 401/403/404 en 5 minutes : vérifier les accès et le runbook."
  severity            = 2
  frequency           = "PT1M"
  window_size         = "PT5M"
  tags                = local.tags
  criteria {
    metric_namespace = "Microsoft.App/containerapps"
    metric_name      = "Requests"
    aggregation      = "Total"
    operator         = "GreaterThanOrEqual"
    threshold        = 10
    dimension {
      name     = "statusCode"
      operator = "Include"
      values   = ["401", "403", "404"]
    }
  }
  action {
    action_group_id = azurerm_monitor_action_group.security.id
  }
}

resource "azurerm_monitor_metric_alert" "errors" {
  name                = "projet-g7-portelune-server-errors"
  resource_group_name = data.azurerm_resource_group.project.name
  scopes              = [azurerm_container_app.vault.id]
  severity            = 1
  frequency           = "PT1M"
  window_size         = "PT5M"
  tags                = local.tags
  criteria {
    metric_namespace = "Microsoft.App/containerapps"
    metric_name      = "Requests"
    aggregation      = "Total"
    operator         = "GreaterThanOrEqual"
    threshold        = 5
    dimension {
      name     = "statusCodeCategory"
      operator = "Include"
      values   = ["5xx"]
    }
  }
  action {
    action_group_id = azurerm_monitor_action_group.security.id
  }
}
