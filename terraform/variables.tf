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
variable "github_oauth_client_id" {
  type = string
  validation {
    condition     = can(regex("^[A-Za-z0-9_.-]{10,100}$", var.github_oauth_client_id))
    error_message = "Client ID public de l’application OAuth GitHub enregistrée obligatoire."
  }
}
variable "agent_github_ids" {
  type = list(number)
  validation {
    condition     = length(distinct(var.agent_github_ids)) >= 2 && alltrue([for id in var.agent_github_ids : contains([104194626, 124362575, 134039655], id)])
    error_message = "Au moins deux salariés du groupe ; l’identité ESN et les inconnus sont exclus."
  }
}
