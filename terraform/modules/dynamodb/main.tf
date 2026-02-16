variable "project_name" {
  description = "Project name for resource naming"
  type        = string
}

variable "environment" {
  description = "Environment (dev, prod)"
  type        = string
}

variable "tags" {
  description = "Common tags for all resources"
  type        = map(string)
  default     = {}
}

# DynamoDB table for run metadata tracking
resource "aws_dynamodb_table" "run_metadata" {
  name           = "${var.project_name}-run-metadata-${var.environment}"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "run_id"
  range_key      = "run_timestamp"
  
  attribute {
    name = "run_id"
    type = "S"
  }
  
  attribute {
    name = "run_timestamp"
    type = "S"
  }
  
  attribute {
    name = "year_quarter"
    type = "S"
  }
  
  # GSI for querying by year/quarter
  global_secondary_index {
    name            = "year-quarter-index"
    hash_key        = "year_quarter"
    range_key       = "run_timestamp"
    projection_type = "ALL"
  }
  
  point_in_time_recovery {
    enabled = true
  }
  
  tags = merge(var.tags, {
    Name = "${var.project_name}-run-metadata-${var.environment}"
  })
}

output "table_name" {
  value = aws_dynamodb_table.run_metadata.name
}

output "table_arn" {
  value = aws_dynamodb_table.run_metadata.arn
}
