output "application_url" {
  value = "https://${azurerm_container_app.vault.ingress[0].fqdn}"
}
output "image" {
  value = var.image
}
output "container_app_name" {
  value = azurerm_container_app.vault.name
}
