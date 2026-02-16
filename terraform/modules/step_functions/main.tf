variable "project_name" {
  description = "Project name for resource naming"
  type        = string
}

variable "environment" {
  description = "Environment (dev, prod)"
  type        = string
}

variable "batch_job_queue_arn" {
  description = "ARN of the Batch job queue"
  type        = string
}

variable "batch_job_definition_arn" {
  description = "ARN of the Batch job definition"
  type        = string
}

variable "s3_bucket_name" {
  description = "S3 bucket name"
  type        = string
}

variable "dynamodb_table_name" {
  description = "DynamoDB table name"
  type        = string
}

variable "tags" {
  description = "Common tags for all resources"
  type        = map(string)
  default     = {}
}

# IAM role for Step Functions
resource "aws_iam_role" "step_functions" {
  name = "${var.project_name}-step-functions-${var.environment}"
  
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "states.amazonaws.com"
        }
      }
    ]
  })
  
  tags = var.tags
}

# Policy for Batch job submission
resource "aws_iam_role_policy" "batch_submit" {
  name = "batch-submit"
  role = aws_iam_role.step_functions.id
  
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "batch:SubmitJob",
          "batch:DescribeJobs",
          "batch:TerminateJob"
        ]
        Resource = "*"
      },
      {
        Effect = "Allow"
        Action = [
          "events:PutTargets",
          "events:PutRule",
          "events:DescribeRule"
        ]
        Resource = "*"
      }
    ]
  })
}

# Step Functions state machine
resource "aws_sfn_state_machine" "rule606a_workflow" {
  name     = "${var.project_name}-workflow-${var.environment}"
  role_arn = aws_iam_role.step_functions.arn
  
  definition = jsonencode({
    Comment = "SEC Rule 606(a) Quarterly Report Workflow"
    StartAt = "ValidateInput"
    States = {
      ValidateInput = {
        Type = "Pass"
        Comment = "Validate input parameters"
        Parameters = {
          "year.$"    = "$.year"
          "quarter.$" = "$.quarter"
          "run_id.$"  = "$$.Execution.Name"
        }
        Next = "ExecuteBatchJob"
      }
      
      ExecuteBatchJob = {
        Type = "Task"
        Resource = "arn:aws:states:::batch:submitJob.sync"
        Parameters = {
          "JobName.$"       = "$$.Execution.Name"
          "JobQueue"        = var.batch_job_queue_arn
          "JobDefinition"   = var.batch_job_definition_arn
          "ContainerOverrides" = {
            "Command.$" = "States.Array('--year', States.Format('{}', $.year), '--quarter', States.Format('{}', $.quarter), '--input', States.Format('s3://${var.s3_bucket_name}/data/orders.csv'), '--output', States.Format('s3://${var.s3_bucket_name}/reports/year={}/quarter=Q{}/{}/', $.year, $.quarter, $.run_id))"
          }
        }
        Next = "RecordMetadata"
        Catch = [
          {
            ErrorEquals = ["States.ALL"]
            Next = "JobFailed"
          }
        ]
      }
      
      RecordMetadata = {
        Type = "Pass"
        Comment = "Metadata recorded by batch job"
        Next = "JobSucceeded"
      }
      
      JobSucceeded = {
        Type = "Succeed"
      }
      
      JobFailed = {
        Type = "Fail"
        Error = "BatchJobFailed"
        Cause = "The batch processing job failed"
      }
    }
  })
  
  logging_configuration {
    log_destination        = "${aws_cloudwatch_log_group.step_functions.arn}:*"
    include_execution_data = true
    level                  = "ALL"
  }
  
  tags = var.tags
}

# CloudWatch log group for Step Functions
resource "aws_cloudwatch_log_group" "step_functions" {
  name              = "/aws/stepfunctions/${var.project_name}-${var.environment}"
  retention_in_days = 30
  
  tags = var.tags
}

# EventBridge rule for quarterly execution
resource "aws_cloudwatch_event_rule" "quarterly_trigger" {
  name                = "${var.project_name}-quarterly-${var.environment}"
  description         = "Trigger 606(a) report quarterly"
  schedule_expression = "cron(0 9 1 1,4,7,10 ? *)"  # 9 AM UTC on first day of Q1,Q2,Q3,Q4
  
  tags = var.tags
}

# EventBridge target
resource "aws_cloudwatch_event_target" "step_functions" {
  rule      = aws_cloudwatch_event_rule.quarterly_trigger.name
  target_id = "StepFunctionsTarget"
  arn       = aws_sfn_state_machine.rule606a_workflow.arn
  role_arn  = aws_iam_role.eventbridge.arn
  
  input = jsonencode({
    year    = "$.time"  # Will be transformed by input transformer
    quarter = "$.time"
  })
}

# IAM role for EventBridge
resource "aws_iam_role" "eventbridge" {
  name = "${var.project_name}-eventbridge-${var.environment}"
  
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "events.amazonaws.com"
        }
      }
    ]
  })
  
  tags = var.tags
}

resource "aws_iam_role_policy" "eventbridge_step_functions" {
  name = "step-functions-execution"
  role = aws_iam_role.eventbridge.id
  
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "states:StartExecution"
        ]
        Resource = aws_sfn_state_machine.rule606a_workflow.arn
      }
    ]
  })
}

output "state_machine_arn" {
  value = aws_sfn_state_machine.rule606a_workflow.arn
}

output "state_machine_name" {
  value = aws_sfn_state_machine.rule606a_workflow.name
}
