variable "cloudflare_account_id" {
  description = "Cloudflare Account ID (pass via TF_VAR_cloudflare_account_id)"
  type        = string
}

variable "worker_name" {
  description = "Cloudflare Worker script name"
  type        = string
  default     = "cloudvault-edge"
}

variable "workers_subdomain" {
  description = "Your Cloudflare workers.dev subdomain (e.g. abdallared)"
  type        = string
  default     = "abdreda4444"
}
