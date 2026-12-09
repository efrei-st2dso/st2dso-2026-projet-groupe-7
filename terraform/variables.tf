variable "resource_group_name" {
  type = string
  validation {
    condition     = var.resource_group_name == "rg-st2dso-projet-groupe-7"
    error_message = "Seul le groupe de ressources attribué au groupe 7 est autorisé."
  }
}
variable "location" {
  type    = string
  default = "francecentral"
  validation {
    condition     = var.location == "francecentral"
    error_message = "Région autorisée : francecentral."
  }
}
variable "container_app_environment_id" {
  type = string
  validation {
    condition     = endswith(lower(var.container_app_environment_id), "/managedenvironments/cae-st2dso-partage")
    error_message = "Réutiliser exclusivement l'environnement partagé."
  }
}
variable "image" {
  type = string
  validation {
    condition     = can(regex("^ghcr\\.io/efrei-st2dso/st2dso-2026-projet-groupe-7@sha256:[0-9a-f]{64}$", var.image))
    error_message = "Image GHCR du dépôt identifiée par digest SHA-256 obligatoire."
  }
}
variable "entra_tenant_id" {
  type = string
  validation {
    condition     = can(regex("^[a-fA-F0-9-]{36}$", var.entra_tenant_id))
    error_message = "Identifiant du tenant Entra obligatoire."
  }
}
variable "entra_audience" {
  type = string
  validation {
    condition     = length(var.entra_audience) > 10
    error_message = "Audience de l'API Entra enregistrée obligatoire."
  }
}
variable "agent_object_ids" {
  type = list(string)
  validation {
    condition     = length(var.agent_object_ids) > 0 && alltrue([for id in var.agent_object_ids : can(regex("^[a-fA-F0-9-]{36}$", id))])
    error_message = "Fournir au moins un identifiant objet d'agent autorisé."
  }
}
variable "alert_email" {
  type = string
  validation {
    condition     = can(regex("^[^@ ]+@[^@ ]+\\.[^@ ]+$", var.alert_email)) && !endswith(var.alert_email, ".example")
    error_message = "Une adresse de réception réelle et validée est obligatoire."
  }
}
