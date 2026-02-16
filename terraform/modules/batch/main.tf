variable "project_name" {
  description = "Project name for resource naming"
  type        = string
}

variable "environment" {
  description = "Environment (dev, prod)"
  type        = string
}

variable "s3_bucket_name" {
  description = "S3 bucket name for data access"
  type        = string
}

variable "dynamodb_table_name" {
  description = "DynamoDB table name for metadata"
  type        = string
}

variable "tags" {
  description = "Common tags for all resources"
  type        = map(string)
  default     = {}
}

# ECR repository for batch job container
resource "aws_ecr_repository" "batch_job" {
  name                 = "${var.project_name}-batch-job"
  image_tag_mutability = "MUTABLE"
  
  image_scanning_configuration {
    scan_on_push = true
  }
  
  tags = var.tags
}

# IAM role for Batch job execution
resource "aws_iam_role" "batch_execution" {
  name = "${var.project_name}-batch-execution-${var.environment}"
  
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "ecs-tasks.amazonaws.com"
        }
      }
    ]
  })
  
  tags = var.tags
}

# Policy for S3 access
resource "aws_iam_role_policy" "batch_s3_access" {
  name = "s3-access"
  role = aws_iam_role.batch_execution.id
  
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:PutObject",
          "s3:ListBucket"
        ]
        Resource = [
          "arn:aws:s3:::${var.s3_bucket_name}",
          "arn:aws:s3:::${var.s3_bucket_name}/*"
        ]
      }
    ]
  })
}

# Policy for DynamoDB access
resource "aws_iam_role_policy" "batch_dynamodb_access" {
  name = "dynamodb-access"
  role = aws_iam_role.batch_execution.id
  
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "dynamodb:PutItem",
          "dynamodb:GetItem",
          "dynamodb:Query"
        ]
        Resource = "arn:aws:dynamodb:*:*:table/${var.dynamodb_table_name}"
      }
    ]
  })
}

# Policy for CloudWatch Logs
resource "aws_iam_role_policy" "batch_logs" {
  name = "cloudwatch-logs"
  role = aws_iam_role.batch_execution.id
  
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = "arn:aws:logs:*:*:*"
      }
    ]
  })
}

# Batch compute environment
resource "aws_batch_compute_environment" "main" {
  compute_environment_name = "${var.project_name}-compute-${var.environment}"
  type                     = "MANAGED"
  
  compute_resources {
    type      = "FARGATE"
    max_vcpus = 4
    
    subnets         = data.aws_subnets.default.ids
    security_group_ids = [aws_security_group.batch.id]
  }
  
  tags = var.tags
}

# Security group for Batch
resource "aws_security_group" "batch" {
  name        = "${var.project_name}-batch-${var.environment}"
  description = "Security group for Batch compute environment"
  vpc_id      = data.aws_vpc.default.id
  
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
  
  tags = var.tags
}

# Batch job queue
resource "aws_batch_job_queue" "main" {
  name     = "${var.project_name}-queue-${var.environment}"
  state    = "ENABLED"
  priority = 1
  
  compute_environments = [
    aws_batch_compute_environment.main.arn
  ]
  
  tags = var.tags
}

# Batch job definition
resource "aws_batch_job_definition" "rule606a" {
  name = "${var.project_name}-rule606a-${var.environment}"
  type = "container"
  
  platform_capabilities = ["FARGATE"]
  
  container_properties = jsonencode({
    image = "${aws_ecr_repository.batch_job.repository_url}:latest"
    
    fargatePlatformConfiguration = {
      platformVersion = "LATEST"
    }
    
    resourceRequirements = [
      {
        type  = "VCPU"
        value = "0.25"
      },
      {
        type  = "MEMORY"
        value = "512"
      }
    ]
    
    executionRoleArn = aws_iam_role.batch_execution.arn
    jobRoleArn       = aws_iam_role.batch_execution.arn
    
    environment = [
      {
        name  = "S3_BUCKET"
        value = var.s3_bucket_name
      },
      {
        name  = "DYNAMODB_TABLE"
        value = var.dynamodb_table_name
      }
    ]
    
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        "awslogs-group"         = "/aws/batch/${var.project_name}"
        "awslogs-region"        = data.aws_region.current.name
        "awslogs-stream-prefix" = "rule606a"
      }
    }
  })
  
  tags = var.tags
}

# CloudWatch log group
resource "aws_cloudwatch_log_group" "batch" {
  name              = "/aws/batch/${var.project_name}"
  retention_in_days = 30
  
  tags = var.tags
}

# Data sources
data "aws_vpc" "default" {
  default = true
}

data "aws_subnets" "default" {
  filter {
    name   = "vpc-id"
    values = [data.aws_vpc.default.id]
  }
}

data "aws_region" "current" {}

output "job_queue_arn" {
  value = aws_batch_job_queue.main.arn
}

output "job_definition_arn" {
  value = aws_batch_job_definition.rule606a.arn
}

output "ecr_repository_url" {
  value = aws_ecr_repository.batch_job.repository_url
}
