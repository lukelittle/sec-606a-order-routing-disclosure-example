# Cost and Cleanup

## Cost Breakdown

### Monthly Costs (Development Environment)

| Service | Usage | Cost |
|---------|-------|------|
| **S3 Storage** | ~1 GB reports | $0.023/GB = $0.02 |
| **S3 Requests** | ~100 PUT/GET | $0.005/1000 = $0.00 |
| **DynamoDB** | ~4 writes/month | $1.25/million = $0.00 |
| **AWS Batch** | 4 runs × 5 min | $0.04048/vCPU-hour × 0.25 × 0.083 = $0.01 |
| **Step Functions** | 4 executions | $0.025/1000 = $0.00 |
| **CloudWatch Logs** | ~100 MB | $0.50/GB = $0.05 |
| **ECR Storage** | ~500 MB | $0.10/GB = $0.05 |
| **Data Transfer** | Minimal | $0.00 |
| **Total** | | **~$0.13/month** |

### Quarterly Costs

Since reports run quarterly, actual compute costs are even lower:

- **Q1**: 1 execution = $0.01
- **Q2**: 1 execution = $0.01
- **Q3**: 1 execution = $0.01
- **Q4**: 1 execution = $0.01
- **Storage**: $0.02/month × 3 = $0.06
- **Total per quarter**: ~$0.07

**Annual cost**: ~$0.28 + storage growth

## Cost Optimization Strategies

### 1. Use Fargate Spot

Reduce compute costs by 70%:

```hcl
# In terraform/modules/batch/main.tf
compute_resources {
  type = "FARGATE_SPOT"  # Instead of "FARGATE"
  max_vcpus = 4
}
```

Spot pricing: $0.01235/vCPU-hour (vs $0.04048 on-demand)

**Caveat**: Spot instances can be interrupted. For quarterly batch jobs, this is acceptable—just retry if interrupted.

### 2. S3 Lifecycle Policies

Automatically archive old reports:

```hcl
lifecycle_rule {
  id     = "archive-old-reports"
  status = "Enabled"
  
  # Move to Glacier after 90 days
  transition {
    days          = 90
    storage_class = "GLACIER"
  }
  
  # Delete after 7 years (regulatory retention)
  expiration {
    days = 2555
  }
}
```

Storage costs:
- S3 Standard: $0.023/GB/month
- Glacier: $0.004/GB/month (83% savings)

### 3. DynamoDB On-Demand Pricing

Already configured for minimal cost:

```hcl
billing_mode = "PAY_PER_REQUEST"
```

Only pay for actual reads/writes:
- Write: $1.25 per million
- Read: $0.25 per million

For 4 writes/month: $0.000005/month

### 4. CloudWatch Logs Retention

Reduce log retention period:

```hcl
retention_in_days = 30  # Instead of indefinite
```

Costs:
- Ingestion: $0.50/GB
- Storage: $0.03/GB/month
- 30-day retention: ~$0.05/month
- 365-day retention: ~$0.60/month

### 5. Right-Size Compute Resources

Current configuration:
```hcl
resourceRequirements = [
  { type = "VCPU", value = "0.25" },
  { type = "MEMORY", value = "512" }
]
```

This is sufficient for up to ~1M orders. Only increase if needed.

### 6. Delete Unused ECR Images

```bash
# List images
aws ecr list-images --repository-name sec-606a-batch-job

# Delete old images (keep latest 3)
aws ecr batch-delete-image \
  --repository-name sec-606a-batch-job \
  --image-ids imageTag=old-tag
```

### 7. Use S3 Intelligent-Tiering

For unpredictable access patterns:

```hcl
resource "aws_s3_bucket_intelligent_tiering_configuration" "reports" {
  bucket = aws_s3_bucket.reports.id
  name   = "EntireReportsBucket"
  
  tiering {
    access_tier = "ARCHIVE_ACCESS"
    days        = 90
  }
}
```

Automatically moves objects to cheaper tiers based on access patterns.

## Cost Monitoring

### Set Up Billing Alerts

```bash
# Create SNS topic
aws sns create-topic --name sec-606a-billing-alerts

# Subscribe email
aws sns subscribe \
  --topic-arn arn:aws:sns:us-east-1:ACCOUNT_ID:sec-606a-billing-alerts \
  --protocol email \
  --notification-endpoint your-email@example.com

# Create billing alarm
aws cloudwatch put-metric-alarm \
  --alarm-name sec-606a-monthly-cost \
  --alarm-description "Alert if monthly cost exceeds $5" \
  --metric-name EstimatedCharges \
  --namespace AWS/Billing \
  --statistic Maximum \
  --period 86400 \
  --evaluation-periods 1 \
  --threshold 5 \
  --comparison-operator GreaterThanThreshold \
  --alarm-actions arn:aws:sns:us-east-1:ACCOUNT_ID:sec-606a-billing-alerts
```

### Enable Cost Explorer

1. Navigate to AWS Billing Console
2. Enable Cost Explorer
3. Create custom reports filtered by tag: `Project=sec-606a`

### Tag All Resources

Already configured in Terraform:

```hcl
default_tags {
  tags = {
    Project     = "sec-606a"
    Environment = "dev"
    ManagedBy   = "Terraform"
  }
}
```

Use these tags to track costs in Cost Explorer.

## Cleanup

### Option 1: Destroy Everything

```bash
cd terraform/envs/dev

# Empty S3 bucket first (Terraform can't delete non-empty buckets)
S3_BUCKET=$(terraform output -raw s3_bucket_name)
aws s3 rm s3://$S3_BUCKET --recursive

# Destroy all resources
terraform destroy
```

Type `yes` when prompted.

This removes:
- S3 bucket
- DynamoDB table
- ECR repository
- Batch compute environment and job queue
- Step Functions state machine
- EventBridge rule
- IAM roles and policies
- CloudWatch log groups

**Warning**: This is irreversible. All reports and metadata will be deleted.

### Option 2: Disable Scheduled Execution Only

Keep infrastructure but stop automatic runs:

```bash
# Disable EventBridge rule
aws events disable-rule --name sec-606a-quarterly-dev
```

This stops scheduled executions but keeps all infrastructure and data.

Cost: ~$0.10/month (storage only, no compute)

### Option 3: Archive and Pause

1. Download all reports from S3
2. Disable EventBridge rule
3. Delete old CloudWatch logs
4. Keep infrastructure for future use

```bash
# Download all reports
aws s3 sync s3://$S3_BUCKET/reports/ ./archived-reports/

# Disable schedule
aws events disable-rule --name sec-606a-quarterly-dev

# Delete old logs
aws logs delete-log-group --log-group-name /aws/batch/sec-606a
aws logs delete-log-group --log-group-name /aws/stepfunctions/sec-606a-dev
```

Cost: ~$0.05/month

## Cost Comparison: Alternatives

### Alternative 1: Always-On EC2

```
t3.small instance: $0.0208/hour × 730 hours = $15.18/month
EBS storage: $0.10/GB × 20 GB = $2.00/month
Total: ~$17/month
```

**Savings with serverless**: 99% ($17 vs $0.13)

### Alternative 2: Managed Airflow (MWAA)

```
Minimum environment: $0.49/hour × 730 hours = $357.70/month
```

**Savings with serverless**: 99.96% ($357 vs $0.13)

### Alternative 3: AWS Glue

```
DPU-hour: $0.44/hour
1 DPU × 0.083 hours = $0.037/run
4 runs/month = $0.15/month
```

**Comparable cost**, but Glue is overkill for this use case.

## Production Cost Estimates

For a real broker-dealer with higher volume:

| Scenario | Orders/Quarter | Processing Time | Monthly Cost |
|----------|----------------|-----------------|--------------|
| Small firm | 1M | 5 minutes | $0.50 |
| Medium firm | 10M | 30 minutes | $2.00 |
| Large firm | 100M | 3 hours | $15.00 |

Even at large scale, costs remain very low due to:
- Quarterly execution (not continuous)
- Efficient batch processing
- Serverless architecture

## Cost Allocation

For educational/research use:

```hcl
tags = {
  Project     = "sec-606a"
  Environment = "dev"
  CostCenter  = "research"
  Owner       = "student-name"
}
```

Use tags to:
- Track costs per student/project
- Allocate costs to research budgets
- Generate cost reports

## Free Tier Considerations

AWS Free Tier includes:
- **S3**: 5 GB storage, 20,000 GET requests, 2,000 PUT requests
- **DynamoDB**: 25 GB storage, 25 read/write capacity units
- **CloudWatch**: 10 custom metrics, 5 GB logs
- **ECR**: 500 MB storage

This project stays well within free tier limits for the first year.

## Unexpected Cost Scenarios

### Scenario 1: Accidental Infinite Loop

If batch job enters infinite loop:
- Fargate charges by the second
- Max cost: $0.04048/hour × 24 hours = $0.97/day

**Mitigation**: Set Step Functions timeout:

```json
{
  "TimeoutSeconds": 3600  // 1 hour max
}
```

### Scenario 2: Data Transfer Costs

If downloading large reports frequently:
- Data transfer out: $0.09/GB (after 100 GB/month)

**Mitigation**: Use S3 Select to query data in place instead of downloading.

### Scenario 3: Forgotten Resources

If you forget to destroy resources:
- Storage costs accumulate: $0.023/GB/month
- 100 GB after 1 year: $2.30/month

**Mitigation**: Set up billing alerts (see above).

## Summary

This project demonstrates that regulatory reporting systems can be:
- **Extremely cost-effective**: ~$0.13/month
- **Scalable**: Costs grow linearly with usage
- **Efficient**: Serverless architecture eliminates waste

Key cost drivers:
1. Storage (S3, ECR): ~60% of cost
2. Compute (Batch): ~30% of cost
3. Logs (CloudWatch): ~10% of cost

Optimization priorities:
1. Use Fargate Spot for compute
2. Implement S3 lifecycle policies
3. Reduce log retention periods
4. Delete unused ECR images

## Next Steps

- Review observability setup: [Observability](07-observability.md)
- Understand audit requirements: [Reproducibility and Audit](08-reproducibility-and-audit.md)
