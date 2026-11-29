terraform {
  required_version = ">= 1.17.0"

  required_providers {
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "3.6.0"
    }
  }

  # Terraform's memory (the state) lives inside the cluster as a Secret,
  # and a Lease works as the lock so two people can't change things at once.
  backend "kubernetes" {
    secret_suffix = "sovereign-platform"
    namespace     = "platform"
    config_path   = "~/.kube/config"
  }
}
