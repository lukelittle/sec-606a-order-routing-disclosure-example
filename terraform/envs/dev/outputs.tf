output "s3_bucket_name" {
  description = "Name of the S3 bucket for reports"
  value       = module.s3.bucket_name
}

output "dynamodb_table_name" {
  description = "Name of the DynamoDB metadata table"
  value       = module.dynamodb.table_name
}

output "state_machine_arn" {
  description = "ARN of the Step Functions state machine"
  value       = module.step_functions.state_machine_arn
}

output "ecr_repository_url" {
  description = "URL of the ECR repository for batch job"
  value       = module.batch.ecr_repository_url
}

output "manual_execution_command" {
  description = "Command to manually trigger a quarterly report"
  value       = <<-EOT
    aws stepfunctions start-execution \
      --state-machine-arn ${module.step_functions.state_machine_arn} \
      --name "manual-$(date +%Y%m%d-%H%M%S)" \
      --input '{"year": 2024, "quarter": 1}'
  EOT
}
