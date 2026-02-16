# Deploy to AWS

This guide walks through deploying the SEC Rule 606(a) system to AWS using Terraform.

## Prerequisites

### 1. AWS Account
- Active AWS account with appropriate permissions
- IAM user or role with admin access (for initial setup)

### 2. AWS CLI
```bash
# Install AWS CLI
brew install awscli  # macOS
# or
pip install awscli

# Configure credentials
aws configure
```

### 3. Terraform
```bash
# Install Terraform
brew install terraform  # macOS
# or download from https://www.terraform.io/downloads

# Verify installation
terraform version
```

### 4. Docker
```bash
# Install Docker Desktop
# Download from https://www.docker.com/products/docker-desktop

# Verify installation
docker --version
```

## Deployment Steps

### Step 1: Clone Repository

```bash
git clone https://github.com/yourusername/sec-606a-order-routing-disclosure.git
cd sec-606a-order-routing-disclosure
```

### Step 2: Review Terraform Configuration

```bash
cd terraform/envs/dev
cat variables.tf
```

Default values:
- `aws_region`: us-east-1
- `project_name`: sec-606a
- `environment`: dev

Customize if needed:
```bash
# Create terraform.tfvars
cat > terraform.tfvars <<EOF
aws_region = "us-west-2"
project_name = "my-606a"
environment = "dev"
EOF
```

### Step 3: Initialize Terraform

```bash
terraform init
```

This downloads required providers and modules.

### Step 4: Plan Deployment

```bash
terraform plan
```

Review the resources that will be created:
- S3 bucket for reports
- DynamoDB table for metadata
- ECR repository for container images
- AWS Batch compute environment and job queue
- Step Functions state machine
- EventBridge scheduled rule
- IAM roles and policies
- CloudWatch log groups

### Step 5: Apply Infrastructure

```bash
terraform apply
```

Type `yes` when prompted.

Deployment takes approximately 3-5 minutes.

### Step 6: Build and Push Container Image

```bash
# Get ECR repository URL from Terraform output
ECR_REPO=$(terraform output -raw ecr_repository_url)

# Authenticate Docker to ECR
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin $ECR_REPO

# Build container image
cd ../../..  # Back to repo root
docker build -t sec-606a-batch -f Dockerfile .

# Tag image
docker tag sec-606a-batch:latest $ECR_REPO:latest

# Push to ECR
docker push $ECR_REPO:latest
```

### Step 7: Upload Sample Data

```bash
# Generate synthetic data
python tools/generate_synthetic_data.py --year 2024 --quarter 1 --num-orders 10000

# Get S3 bucket name
S3_BUCKET=$(cd terraform/envs/dev && terraform output -raw s3_bucket_name)

# Upload to S3
aws s3 cp data/sample_orders.csv s3://$S3_BUCKET/data/orders.csv
```

### Step 8: Verify Deployment

```bash
# Check S3 bucket
aws s3 ls s3://$S3_BUCKET/

# Check DynamoDB table
DYNAMODB_TABLE=$(cd terraform/envs/dev && terraform output -raw dynamodb_table_name)
aws dynamodb describe-table --table-name $DYNAMODB_TABLE

# Check Step Functions state machine
STATE_MACHINE=$(cd terraform/envs/dev && terraform output -raw state_machine_arn)
aws stepfunctions describe-state-machine --state-machine-arn $STATE_MACHINE
```

## Dockerfile

Create `Dockerfile` in repo root:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY batch/ ./batch/
COPY tools/ ./tools/

# Set entrypoint
ENTRYPOINT ["python", "-m", "batch.job"]
```

## Manual Test Execution

Trigger a manual report run:

```bash
cd terraform/envs/dev

# Get state machine ARN
STATE_MACHINE_ARN=$(terraform output -raw state_machine_arn)

# Start execution
aws stepfunctions start-execution \
  --state-machine-arn $STATE_MACHINE_ARN \
  --name "manual-test-$(date +%Y%m%d-%H%M%S)" \
  --input '{"year": 2024, "quarter": 1}'
```

Monitor execution:

```bash
# List executions
aws stepfunctions list-executions \
  --state-machine-arn $STATE_MACHINE_ARN \
  --max-results 5

# Get execution details
EXECUTION_ARN="<arn-from-above>"
aws stepfunctions describe-execution \
  --execution-arn $EXECUTION_ARN
```

## View Outputs

After successful execution:

```bash
# List reports
aws s3 ls s3://$S3_BUCKET/reports/year=2024/quarter=Q1/ --recursive

# Download report
aws s3 cp s3://$S3_BUCKET/reports/year=2024/quarter=Q1/<run_id>/disclosure_report.html ./

# Open in browser
open disclosure_report.html
```

## Troubleshooting

### Issue: Container fails to start

Check CloudWatch logs:

```bash
aws logs tail /aws/batch/sec-606a --follow
```

### Issue: Batch job fails

Check job status:

```bash
# List recent jobs
aws batch list-jobs --job-queue sec-606a-queue-dev --job-status FAILED

# Describe specific job
aws batch describe-jobs --jobs <job-id>
```

### Issue: No data in S3

Verify data upload:

```bash
aws s3 ls s3://$S3_BUCKET/data/
```

### Issue: Terraform apply fails

Common causes:
- Insufficient IAM permissions
- Resource name conflicts
- Region capacity issues

Check Terraform error output for specific issue.

## Cost Monitoring

Set up billing alert:

```bash
# Create SNS topic for alerts
aws sns create-topic --name sec-606a-billing-alerts

# Subscribe your email
aws sns subscribe \
  --topic-arn arn:aws:sns:us-east-1:ACCOUNT_ID:sec-606a-billing-alerts \
  --protocol email \
  --notification-endpoint your-email@example.com

# Create billing alarm (via CloudWatch)
aws cloudwatch put-metric-alarm \
  --alarm-name sec-606a-monthly-cost \
  --alarm-description "Alert if monthly cost exceeds $10" \
  --metric-name EstimatedCharges \
  --namespace AWS/Billing \
  --statistic Maximum \
  --period 86400 \
  --evaluation-periods 1 \
  --threshold 10 \
  --comparison-operator GreaterThanThreshold \
  --alarm-actions arn:aws:sns:us-east-1:ACCOUNT_ID:sec-606a-billing-alerts
```

## Security Hardening

### 1. Enable S3 Bucket Logging

```bash
aws s3api put-bucket-logging \
  --bucket $S3_BUCKET \
  --bucket-logging-status file://logging-config.json
```

### 2. Enable DynamoDB Point-in-Time Recovery

Already enabled in Terraform configuration.

### 3. Restrict IAM Permissions

Review and tighten IAM policies after initial deployment.

### 4. Enable AWS CloudTrail

```bash
aws cloudtrail create-trail \
  --name sec-606a-audit-trail \
  --s3-bucket-name my-cloudtrail-bucket
```

## Cleanup

To destroy all resources:

```bash
cd terraform/envs/dev

# Delete S3 objects first (Terraform can't delete non-empty buckets)
aws s3 rm s3://$S3_BUCKET --recursive

# Destroy infrastructure
terraform destroy
```

Type `yes` when prompted.

## Next Steps

- Run your first quarterly report: [Run Quarterly Report](06-run-quarterly-report.md)
- Set up monitoring: [Observability](07-observability.md)
- Understand audit requirements: [Reproducibility and Audit](08-reproducibility-and-audit.md)
