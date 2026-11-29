# Namespaces for the teams that join Meridian Bank's platform in later modules.
locals {
  team_namespaces = {
    "ai-training"   = "Model training jobs"
    "ai-agents"     = "AI agents and their tools"
    "ai-security"   = "Security services"
    "observability" = "Logs, metrics and traces"
  }
}

resource "kubernetes_namespace_v1" "team" {
  for_each = local.team_namespaces

  metadata {
    name = each.key
    labels = merge(
      { "app.kubernetes.io/managed-by" = "terraform" },
      # ai-training joins the AI zone covered by the default-deny network policy (Lab 18)
      each.key == "ai-training" ? { "sovereign.local/zone" = "ai" } : {}
    )
    annotations = {
      "sovereign.local/purpose" = each.value
    }
  }
}

# A budget for the training team, so one big job can't take the whole cluster.
resource "kubernetes_resource_quota_v1" "training_budget" {
  metadata {
    name      = "training-budget"
    namespace = kubernetes_namespace_v1.team["ai-training"].metadata[0].name
  }

  spec {
    hard = {
      "requests.cpu"    = "4"
      "requests.memory" = "6Gi"
      "limits.memory"   = "8Gi"
      "pods"            = "20"
    }
  }
}
