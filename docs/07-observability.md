# Observability

## Overview

Observability is critical for regulatory systems. Every execution must be traceable, debuggable, and auditable.

## Logging Strategy

### Three-Layer Logging

```
1. Application Logs (Python)
   ↓
2. Container Logs (Docker stdout/stderr)
   ↓
3. CloudWatch Logs (AWS)
```

### Application Logging

```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Structured logging
logger.info(f"Processing Q{quarter} {year}", extra={
    'year': year,
    'quarter': quarter,
    'run_id': run_id
})
```

### CloudWatch Log Groups

```
/aws/batch/sec-606a              # Batch job logs
/aws/stepfunctions/sec-606a-dev  # Step Functions execution logs
```

### Querying Logs

```bash
# Tail logs in real-time
aws logs tail /aws/batch/sec-606a --follow

# Filter by pattern
aws logs filter-log-events \
  --log-group-name /aws/batch/sec-606a \
  --filter-pattern "ERROR"

# Query with CloudWatch Insights
aws logs start-query \
  --log-group-name /aws/batch/sec-606a \
  --start-time $(date -u -d '1 hour ago' +%s) \
  --end-time $(date -u +%s) \
  --query-string 'fields @timestamp, @message | filter @message like /ERROR/ | sort @timestamp desc'
```

## Metrics

### Custom CloudWatch Metrics

```python
import boto3

cloudwatch = boto3.client('cloudwatch')

# Record processing metrics
cloudwatch.put_metric_data(
    Namespace='SEC606a',
    MetricData=[
        {
            'MetricName': 'OrdersProcessed',
            'Value': total_orders,
            'Unit': 'Count',
            'Dimensions': [
                {'Name': 'Year', 'Value': str(year)},
                {'Name': 'Quarter', 'Value': f'Q{quarter}'}
            ]
        },
        {
            'MetricName': 'ProcessingDuration',
            'Value': duration_seconds,
            'Unit': 'Seconds'
        }
    ]
)
```

### Built-In Metrics

AWS automatically tracks:

**Step Functions:**
- ExecutionTime
- ExecutionsFailed
- ExecutionsSucceeded
- ExecutionsStarted

**AWS Batch:**
- JobDuration
- JobsFailed
- JobsSucceeded
- JobsSubmitted

**S3:**
- NumberOfObjects
- BucketSizeBytes

**DynamoDB:**
- ConsumedReadCapacityUnits
- ConsumedWriteCapacityUnits

### Viewing Metrics

```bash
# Get metric statistics
aws cloudwatch get-metric-statistics \
  --namespace AWS/States \
  --metric-name ExecutionTime \
  --dimensions Name=StateMachineArn,Value=<arn> \
  --start-time 2024-01-01T00:00:00Z \
  --end-time 2024-04-01T00:00:00Z \
  --period 86400 \
  --statistics Average,Maximum
```

## Tracing

### Execution Tracing

Every execution has a unique trace:

```
EventBridge Event ID
    ↓
Step Functions Execution ARN
    ↓
Batch Job ID
    ↓
CloudWatch Log Stream
```

### Correlation IDs

```python
# In batch job
run_id = os.getenv('RUN_ID', datetime.utcnow().strftime("%Y%m%d_%H%M%S"))

# Log with correlation ID
logger.info(f"Starting processing", extra={'run_id': run_id})
```

### X-Ray Integration (Optional)

Enable AWS X-Ray for distributed tracing:

```hcl
# In Step Functions
tracing_configuration {
  enabled = true
}
```

View traces in X-Ray console to see:
- End-to-end execution flow
- Service dependencies
- Performance bottlenecks

## Alerting

### CloudWatch Alarms

#### Alarm 1: Job Failures

```bash
aws cloudwatch put-metric-alarm \
  --alarm-name sec-606a-job-failures \
  --alarm-description "Alert on batch job failures" \
  --metric-name JobsFailed \
  --namespace AWS/Batch \
  --statistic Sum \
  --period 300 \
  --evaluation-periods 1 \
  --threshold 1 \
  --comparison-operator GreaterThanOrEqualToThreshold \
  --alarm-actions arn:aws:sns:us-east-1:ACCOUNT_ID:sec-606a-alerts
```

#### Alarm 2: Long Execution Time

```bash
aws cloudwatch put-metric-alarm \
  --alarm-name sec-606a-long-execution \
  --alarm-description "Alert if execution exceeds 30 minutes" \
  --metric-name ExecutionTime \
  --namespace AWS/States \
  --statistic Maximum \
  --period 300 \
  --evaluation-periods 1 \
  --threshold 1800000 \
  --comparison-operator GreaterThanThreshold \
  --alarm-actions arn:aws:sns:us-east-1:ACCOUNT_ID:sec-606a-alerts
```

#### Alarm 3: No Executions

```bash
aws cloudwatch put-metric-alarm \
  --alarm-name sec-606a-missing-execution \
  --alarm-description "Alert if no execution in 100 days" \
  --metric-name ExecutionsSucceeded \
  --namespace AWS/States \
  --statistic Sum \
  --period 8640000 \
  --evaluation-periods 1 \
  --threshold 1 \
  --comparison-operator LessThanThreshold \
  --alarm-actions arn:aws:sns:us-east-1:ACCOUNT_ID:sec-606a-alerts
```

### SNS Notifications

```bash
# Create SNS topic
aws sns create-topic --name sec-606a-alerts

# Subscribe email
aws sns subscribe \
  --topic-arn arn:aws:sns:us-east-1:ACCOUNT_ID:sec-606a-alerts \
  --protocol email \
  --notification-endpoint your-email@example.com

# Subscribe SMS (optional)
aws sns subscribe \
  --topic-arn arn:aws:sns:us-east-1:ACCOUNT_ID:sec-606a-alerts \
  --protocol sms \
  --notification-endpoint +1234567890
```

## Dashboards

### CloudWatch Dashboard

Create a dashboard to visualize key metrics:

```json
{
  "widgets": [
    {
      "type": "metric",
      "properties": {
        "metrics": [
          ["AWS/States", "ExecutionsSucceeded"],
          [".", "ExecutionsFailed"]
        ],
        "period": 86400,
        "stat": "Sum",
        "region": "us-east-1",
        "title": "Step Functions Executions"
      }
    },
    {
      "type": "metric",
      "properties": {
        "metrics": [
          ["AWS/Batch", "JobDuration"]
        ],
        "period": 300,
        "stat": "Average",
        "region": "us-east-1",
        "title": "Batch Job Duration"
      }
    },
    {
      "type": "log",
      "properties": {
        "query": "SOURCE '/aws/batch/sec-606a' | fields @timestamp, @message | filter @message like /ERROR/ | sort @timestamp desc | limit 20",
        "region": "us-east-1",
        "title": "Recent Errors"
      }
    }
  ]
}
```

Create dashboard:

```bash
aws cloudwatch put-dashboard \
  --dashboard-name sec-606a-monitoring \
  --dashboard-body file://dashboard.json
```

## Audit Trail

### Execution History

Query DynamoDB for execution history:

```python
import boto3

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table('sec-606a-run-metadata-dev')

# Query by year/quarter
response = table.query(
    IndexName='year-quarter-index',
    KeyConditionExpression='year_quarter = :yq',
    ExpressionAttributeValues={
        ':yq': '2024-Q1'
    }
)

for item in response['Items']:
    print(f"Run: {item['run_id']}, Timestamp: {item['run_timestamp']}")
```

### S3 Access Logs

Enable S3 access logging:

```hcl
resource "aws_s3_bucket_logging" "reports" {
  bucket = aws_s3_bucket.reports.id
  
  target_bucket = aws_s3_bucket.logs.id
  target_prefix = "s3-access-logs/"
}
```

### CloudTrail

Enable CloudTrail for API audit:

```bash
aws cloudtrail create-trail \
  --name sec-606a-audit \
  --s3-bucket-name my-cloudtrail-bucket

aws cloudtrail start-logging --name sec-606a-audit
```

CloudTrail records:
- Who triggered executions
- When resources were created/modified
- What API calls were made

## Debugging

### Debug Failed Execution

1. **Get execution ARN from Step Functions:**

```bash
aws stepfunctions list-executions \
  --state-machine-arn <state-machine-arn> \
  --status-filter FAILED \
  --max-results 1
```

2. **Get execution details:**

```bash
aws stepfunctions describe-execution \
  --execution-arn <execution-arn>
```

3. **Get execution history:**

```bash
aws stepfunctions get-execution-history \
  --execution-arn <execution-arn> \
  --max-results 100
```

4. **Find Batch job ID:**

```bash
# Extract from execution history
JOB_ID=$(aws stepfunctions get-execution-history \
  --execution-arn <execution-arn> \
  --query 'events[?type==`TaskStateEntered`].taskScheduledEventDetails.parameters' \
  --output text | jq -r '.jobId')
```

5. **Get Batch job logs:**

```bash
aws batch describe-jobs --jobs $JOB_ID

# Get log stream name from output
LOG_STREAM="<log-stream-name>"

aws logs get-log-events \
  --log-group-name /aws/batch/sec-606a \
  --log-stream-name $LOG_STREAM
```

### Common Error Patterns

#### Error: "No data for specified quarter"

```
2024-04-01 12:00:00 - WARNING - No orders found for Q1 2024
```

**Cause**: Input data doesn't contain orders for target quarter.

**Debug**:
```bash
# Check S3 data
aws s3 cp s3://$S3_BUCKET/data/orders.csv - | head -n 100

# Verify date range
python -c "
import pandas as pd
df = pd.read_csv('orders.csv')
df['order_received_ts'] = pd.to_datetime(df['order_received_ts'])
print(df['order_received_ts'].min(), df['order_received_ts'].max())
"
```

#### Error: "Memory limit exceeded"

```
ResourceInitializationError: failed to create shim: OOM
```

**Cause**: Dataset too large for allocated memory.

**Solution**: Increase Fargate resources:

```hcl
resourceRequirements = [
  { type = "VCPU", value = "0.5" },
  { type = "MEMORY", value = "1024" }
]
```

## Performance Monitoring

### Execution Time Tracking

```python
import time

start_time = time.time()

# ... processing ...

duration = time.time() - start_time
logger.info(f"Processing completed in {duration:.2f} seconds")

# Record metric
cloudwatch.put_metric_data(
    Namespace='SEC606a',
    MetricData=[{
        'MetricName': 'ProcessingDuration',
        'Value': duration,
        'Unit': 'Seconds'
    }]
)
```

### Memory Usage Tracking

```python
import psutil

process = psutil.Process()
memory_mb = process.memory_info().rss / 1024 / 1024

logger.info(f"Memory usage: {memory_mb:.2f} MB")
```

## Log Retention

Configure retention periods:

```hcl
resource "aws_cloudwatch_log_group" "batch" {
  name              = "/aws/batch/sec-606a"
  retention_in_days = 30  # Adjust based on needs
}
```

Options:
- 1, 3, 5, 7, 14, 30, 60, 90, 120, 150, 180, 365, 400, 545, 731, 1827, 3653 days
- Never expire (not recommended for cost)

## Next Steps

- Understand reproducibility requirements: [Reproducibility and Audit](08-reproducibility-and-audit.md)
- Review cost optimization: [Cost and Cleanup](09-cost-and-cleanup.md)
