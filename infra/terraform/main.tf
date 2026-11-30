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
      # ai-training (Lab 18) and ai-agents (Lab 71) join the AI zone covered by the default-deny network policy
      contains(["ai-training", "ai-agents"], each.key) ? { "sovereign.local/zone" = "ai" } : {}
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

  # GPUs (Lab 26): training may use 3 of the 4 GPUs, so one always stays free for serving
  spec {
    hard = {
      "requests.cpu"            = "4"
      "requests.memory"         = "6Gi"
      "limits.memory"           = "8Gi"
      "pods"                    = "20"
      "requests.nvidia.com/gpu" = "3"
    }
  }
}

# A GPU budget for the serving team (Lab 26). Only GPUs are capped here, so Pods in
# ai-serving that don't use GPUs need no extra settings.
resource "kubernetes_resource_quota_v1" "serving_budget" {
  metadata {
    name      = "serving-budget"
    namespace = "ai-serving"
  }

  spec {
    hard = {
      "requests.nvidia.com/gpu" = "1"
    }
  }
}

# Sensible defaults for training Pods that don't declare their own (Lab 26).
# With these, a Pod without a resources block is accepted by the training budget.
resource "kubernetes_limit_range_v1" "training_defaults" {
  metadata {
    name      = "training-defaults"
    namespace = kubernetes_namespace_v1.team["ai-training"].metadata[0].name
  }

  spec {
    limit {
      type = "Container"
      default_request = {
        cpu    = "100m"
        memory = "128Mi"
      }
      default = {
        memory = "256Mi"
      }
    }
  }
}
