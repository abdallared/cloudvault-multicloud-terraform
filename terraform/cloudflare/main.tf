terraform {
  required_version = ">= 1.5.0"

  required_providers {
    cloudflare = {
      source  = "cloudflare/cloudflare"
      version = "~> 4.40"
    }
  }
}

# Reads CLOUDFLARE_API_TOKEN from environment (never hardcoded in Git)
provider "cloudflare" {}

# =============================================================================
# 1. Edge Storage: Cloudflare Workers KV (Encrypted at Rest)
# =============================================================================

resource "cloudflare_workers_kv_namespace" "edge_kv" {
  account_id = var.cloudflare_account_id
  title      = "${var.worker_name}-kv"
}

# =============================================================================
# 2. Edge Compute: Cloudflare Worker (Global Serverless Auto-Scaling + HTTPS)
# =============================================================================

resource "cloudflare_workers_script" "cloudvault_edge" {
  account_id = var.cloudflare_account_id
  name       = var.worker_name
  content    = file("${path.module}/../../cloudflare-app/worker.js")
  module     = true

  kv_namespace_binding {
    name         = "EDGE_KV"
    namespace_id = cloudflare_workers_kv_namespace.edge_kv.id
  }
}
