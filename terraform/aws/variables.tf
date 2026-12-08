variable "aws_region" {
  description = "AWS region for deployment"
  type        = string
  default     = "eu-north-1"
}

variable "project_name" {
  description = "Base prefix for all AWS resources"
  type        = string
  default     = "cloudvault"
}

variable "environment" {
  description = "Deployment environment"
  type        = string
  default     = "prod"
}

variable "alert_email" {
  description = "Email address to receive CloudWatch SNS alert notifications"
  type        = string
  default     = "abdreda4444@gmail.com"
}

variable "cloudflare_worker_url" {
  description = "Optional Cloudflare Worker HTTPS URL for cross-cloud UI benchmark"
  type        = string
  default     = "https://cloudvault-edge.abdreda4444.workers.dev"
}
