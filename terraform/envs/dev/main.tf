terraform {
  required_version = ">= 1.0"
  
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
  
  default_tags {
    tags = {
      Project     = var.project_name
      Environment = var.environment
      ManagedBy   = "Terraform"
      Purpose     = "SEC Rule 606(a) Educational System"
    }
  }
}

locals {
  common_tags = {
    Project     = var.project_name
    Environment = var.environment
  }
}

# S3 module
module "s3" {
  source = "../../modules/s3"
  
  project_name = var.project_name
  environment  = var.environment
  tags         = local.common_tags
}

# DynamoDB module
module "dynamodb" {
  source = "../../modules/dynamodb"
  
  project_name = var.project_name
  environment  = var.environment
  tags         = local.common_tags
}

# Batch module
module "batch" {
  source = "../../modules/batch"
  
  project_name        = var.project_name
  environment         = var.environment
  s3_bucket_name      = module.s3.bucket_name
  dynamodb_table_name = module.dynamodb.table_name
  tags                = local.common_tags
}

# Step Functions module
module "step_functions" {
  source = "../../modules/step_functions"
  
  project_name              = var.project_name
  environment               = var.environment
  batch_job_queue_arn       = module.batch.job_queue_arn
  batch_job_definition_arn  = module.batch.job_definition_arn
  s3_bucket_name            = module.s3.bucket_name
  dynamodb_table_name       = module.dynamodb.table_name
  tags                      = local.common_tags
}
