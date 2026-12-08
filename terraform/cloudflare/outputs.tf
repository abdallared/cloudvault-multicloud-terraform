output "worker_name" {
  description = "Deployed Cloudflare Worker name"
  value       = cloudflare_workers_script.cloudvault_edge.name
}

output "kv_namespace_id" {
  description = "Cloudflare Workers KV namespace ID"
  value       = cloudflare_workers_kv_namespace.edge_kv.id
}

output "worker_url" {
  description = "Public HTTPS URL of the Cloudflare Worker"
  value       = "https://${var.worker_name}.${var.workers_subdomain}.workers.dev"
}
