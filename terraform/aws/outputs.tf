output "api_url" {
  description = "Public HTTPS URL of CloudVault on AWS API Gateway"
  value       = aws_apigatewayv2_api.http_api.api_endpoint
}

output "health_url" {
  description = "Public health check endpoint"
  value       = "${aws_apigatewayv2_api.http_api.api_endpoint}/health"
}

output "benchmark_url" {
  description = "Public benchmark endpoint for Locust load testing"
  value       = "${aws_apigatewayv2_api.http_api.api_endpoint}/api/benchmark"
}

output "s3_bucket_name" {
  description = "Encrypted S3 bucket for file vault"
  value       = aws_s3_bucket.files.bucket
}

output "dynamodb_tables" {
  description = "Encrypted DynamoDB tables"
  value = {
    users = aws_dynamodb_table.users.name
    notes = aws_dynamodb_table.notes.name
  }
}

output "cloudwatch_dashboard_url" {
  description = "Direct link to the AWS CloudWatch Monitoring Dashboard"
  value       = "https://${var.aws_region}.console.aws.amazon.com/cloudwatch/home?region=${var.aws_region}#dashboards:name=${aws_cloudwatch_dashboard.main.dashboard_name}"
}

output "sns_topic_arn" {
  description = "SNS Topic ARN for CloudWatch email alerts"
  value       = aws_sns_topic.alerts.arn
}
