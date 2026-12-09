terraform {
  required_version = ">= 1.10, < 2.0"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
  }
  backend "azurerm" {
    use_oidc         = true
    use_azuread_auth = true
    key              = "projet-g7-portelune.tfstate"
  }
}

provider "azurerm" {
  features {
    storage {
      # Portelune manages Blob through ARM; it does not use Queue or static websites.
      # Avoid data-plane probes that require permissions absent from the PLAN identity.
      data_plane_available = false
    }
  }
  resource_provider_registrations = "none"
  storage_use_azuread             = true
}
