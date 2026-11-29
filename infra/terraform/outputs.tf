output "team_namespaces" {
  description = "Namespaces managed by Terraform"
  value       = sort([for ns in kubernetes_namespace_v1.team : ns.metadata[0].name])
}
