# Batch Architecture Design

## Overview

This document explains the technical architecture of the SEC Rule 606(a) batch processing system, focusing on design decisions, data flow, and AWS service selection.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                    Quarterly Trigger                             │
│                                                                  │
│  ┌────────────────────────────────────────────────────────┐    │
│  │  EventBridge Scheduled Rule                            │    │
│  │  cron(0 9 1 1,4,7,10 ? *)                             │    │
│  │  Triggers: Jan 1, Apr 1, Jul 1, Oct 1 at 9 AM UTC    │    │
│  └──────────────────────┬─────────────────────────────────┘    │
└─────────────────────────┼──────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│                  Orchestration Layer                             │
│                                                                  │
│  ┌────────────────────────────────────────────────────────┐    │
│  │  AWS Step Functions State Machine                      │    │
│  │                                                         │    │
│  │  States:                                               │    │
│  │  1. ValidateInput                                      │    │
│  │     • Check year/quarter parameters                    │    │
│  │     • Generate run_id                                  │    │
│  │                                                         │    │
│  │  2. ExecuteBatchJob                                    │    │
│  │     • Submit job to AWS Batch                          │    │
│  │     • Wait for completion (.sync)                      │    │
│  │                                                         │    │
│  │  3. RecordMetadata                                     │    │
│  │     • Log completion                                   │    │
│  │                                                         │    │
│  │  Error Handling:                                       │    │
│  │  • Catch failures                                      │    │
│  │  • Log to CloudWatch                                   │    │
│  └──────────────────────┬─────────────────────────────────┘    │
└─────────────────────────┼──────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Compute Layer                                  │
│                                                                  │
│  ┌────────────────────────────────────────────────────────┐    │
│  │  AWS Batch (Fargate)                                   │    │
│  │                                                         │    │
│  │  Container: Python 3.11                                │    │
│  │  Resources: 0.25 vCPU, 512 MB RAM                     │    │
│  │                                                         │    │
│  │  Job Steps:                                            │    │
│  │  1. Load data from S3                                  │    │
│  │  2. Filter non-directed orders                         │    │
│  │  3. Derive time periods                                │    │
│  │  4. Filter for target quarter                          │    │
│  │  5. Compute aggregations                               │    │
│  │  6. Generate CSV output                                │    │
│  │  7. Generate JSON output                               │    │
│  │  8. Generate HTML output                               │    │
│  │  9. Write to S3                                        │    │
│  │  10. Save metadata                                     │    │
│  └──────────────────────┬─────────────────────────────────┘    │
└─────────────────────────┼──────────────────────────────────────┘
                          │
          ┌───────────────┴───────────────┐
          │                               │
          ▼                               ▼
┌──────────────────────┐        ┌──────────────────────┐
│   Storage Layer      │        │   Metadata Layer     │
│                      │        │                      │
│  Amazon S3           │        │  DynamoDB            │
│                      │        │                      │
│  Structure:          │        │  Table Schema:       │
│  /data/              │        │  • run_id (PK)       │
│    orders.csv        │        │  • run_timestamp(SK) │
│                      │        │  • year_quarter      │
│  /reports/           │        │  • input_version     │
│    year=YYYY/        │        │  • total_rows        │
│      quarter=QX/     │        │  • code_version      │
│        run_id/       │        │                      │
│          monthly.csv │        │  GSI:                │
│          quarterly.json│      │  • year_quarter      │
│          report.html │        │                      │
│          metadata.json│       │                      │
└──────────────────────┘        └──────────────────────┘
```

## Design Decisions

### 1. Why AWS Batch Instead of Lambda?

**Chosen: AWS Batch (Fargate)**

Reasons:
- **Execution time**: Processing large datasets may exceed Lambda's 15-minute limit
- **Memory**: Pandas operations on large CSVs need more than Lambda's max 10GB
- **Flexibility**: Container-based approach allows any dependencies
- **Cost**: Fargate Spot pricing for batch jobs is very cost-effective
- **Simplicity**: No need to manage Lambda layers or deployment packages

**Not chosen: Lambda**
- Time limits too restrictive for large quarters
- Memory constraints for data processing
- More complex dependency management

### 2. Why Step Functions for Orchestration?

**Chosen: AWS Step Functions**

Reasons:
- **Visual workflow**: Easy to understand execution flow
- **Error handling**: Built-in retry and catch mechanisms
- **Audit trail**: Complete execution history
- **Integration**: Native integration with Batch (.sync pattern)
- **Serverless**: No infrastructure to manage

**Not chosen: Airflow/Prefect**
- Overkill for simple quarterly schedule
- Requires EC2 or ECS infrastructure
- More operational overhead

### 3. Why DynamoDB for Metadata?

**Chosen: DynamoDB**

Reasons:
- **Serverless**: No servers to manage
- **Cost**: Pay-per-request pricing ideal for quarterly writes
- **Performance**: Fast queries by run_id or year_quarter
- **Durability**: Built-in replication and backups

**Not chosen: RDS**
- Overkill for simple key-value metadata
- Requires always-on database instance
- Higher cost for infrequent access

### 4. Why S3 for Data Storage?

**Chosen: Amazon S3**

Reasons:
- **Durability**: 99.999999999% durability
- **Versioning**: Built-in version control
- **Lifecycle**: Automatic archival to Glacier
- **Cost**: Very low cost for storage
- **Integration**: Native integration with all AWS services

**Not chosen: EFS/EBS**
- More expensive
- Requires compute attachment
- No built-in versioning

## Data Flow

### Input Data Flow

```
1. Historical Orders (CSV/Parquet)
   ↓
2. Upload to S3: s3://bucket/data/orders.csv
   ↓
3. Batch job reads from S3
   ↓
4. Load into Pandas DataFrame
   ↓
5. Apply filters and transformations
```

### Processing Flow

```
1. Filter: directed_flag == false
   ↓
2. Filter: security_type in (NMS_STOCK, OPTION)
   ↓
3. Derive: month from order_received_ts
   ↓
4. Filter: year == target_year AND quarter == target_quarter
   ↓
5. Group by: month, security_type, venue
   ↓
6. Aggregate: count orders by type
   ↓
7. Calculate: percentages
```

### Output Data Flow

```
1. Generate CSV: monthly_summary.csv
   ↓
2. Generate JSON: quarterly_summary.json
   ↓
3. Generate HTML: disclosure_report.html
   ↓
4. Write to S3: s3://bucket/reports/year=YYYY/quarter=QX/run_id/
   ↓
5. Save metadata to DynamoDB
   ↓
6. Log completion to CloudWatch
```

## Determinism and Reproducibility

### Input Versioning

```
s3://bucket/data/
  v1/
    orders.csv
  v2/
    orders.csv
```

Each run records which input version was used, enabling exact reproduction.

### Output Versioning

```
s3://bucket/reports/
  year=2024/
    quarter=Q1/
      20240401_120000/  # First run
        monthly_summary.csv
        quarterly_summary.json
        disclosure_report.html
        run_metadata.json
      20240401_150000/  # Re-run (if needed)
        monthly_summary.csv
        quarterly_summary.json
        disclosure_report.html
        run_metadata.json
```

Each run gets its own directory, preserving history.

### Code Versioning

```python
metadata = {
    'code_version': os.getenv('GIT_COMMIT', 'unknown')
}
```

Container build process injects git commit hash, enabling exact code reproduction.

## Idempotency

### Safe Re-runs

Re-running the same quarter is safe because:

1. **New output directory**: Each run writes to timestamped path
2. **No destructive operations**: Previous runs are preserved
3. **Metadata tracking**: DynamoDB records all runs
4. **Deterministic logic**: Same input → same output

### Metadata Tracking

```python
{
  "run_id": "20240401_120000",
  "run_timestamp": "2024-04-01T12:00:00Z",
  "year": 2024,
  "quarter": 1,
  "input_dataset_version": "v1",
  "total_rows_processed": 1234567,
  "code_version": "abc123def456"
}
```

## Scheduling

### Quarterly Cron Expression

```
cron(0 9 1 1,4,7,10 ? *)
```

Breakdown:
- `0` - Minute: 0
- `9` - Hour: 9 AM UTC
- `1` - Day: 1st of month
- `1,4,7,10` - Month: January, April, July, October
- `?` - Day of week: Any
- `*` - Year: Every year

This triggers on:
- January 1 (Q4 of previous year)
- April 1 (Q1)
- July 1 (Q2)
- October 1 (Q3)

### Manual Execution

```bash
aws stepfunctions start-execution \
  --state-machine-arn arn:aws:states:... \
  --input '{"year": 2024, "quarter": 1}'
```

## Error Handling

### Step Functions Retry Logic

```json
{
  "Catch": [
    {
      "ErrorEquals": ["States.ALL"],
      "Next": "JobFailed"
    }
  ]
}
```

### Batch Job Failures

If batch job fails:
1. Step Functions catches error
2. Logs to CloudWatch
3. Sends SNS notification (optional)
4. Execution marked as failed
5. Can be manually retried

## Observability

### CloudWatch Logs

- **Step Functions**: Execution history and state transitions
- **Batch Jobs**: Container stdout/stderr
- **Lambda** (if used): Function invocations

### CloudWatch Metrics

- Batch job duration
- Step Functions execution count
- S3 object count
- DynamoDB read/write units

### Audit Trail

Every execution creates:
1. Step Functions execution record
2. CloudWatch log streams
3. DynamoDB metadata entry
4. S3 output artifacts

## Cost Optimization

### Fargate Spot

Use Fargate Spot for 70% cost savings:
```hcl
compute_resources {
  type = "FARGATE_SPOT"
}
```

### S3 Lifecycle

Archive old reports to Glacier:
```hcl
transition {
  days          = 90
  storage_class = "GLACIER"
}
```

### DynamoDB On-Demand

Pay only for actual reads/writes:
```hcl
billing_mode = "PAY_PER_REQUEST"
```

## Security

### IAM Least Privilege

Each component has minimal permissions:
- Batch job: Read S3 data, write S3 reports, write DynamoDB
- Step Functions: Submit Batch jobs, write logs
- EventBridge: Start Step Functions executions

### Encryption

- **S3**: Server-side encryption (AES-256)
- **DynamoDB**: Encryption at rest
- **CloudWatch**: Encrypted logs

### Network Isolation

- Batch jobs run in VPC
- Security groups restrict traffic
- No public internet access required

## Scalability

### Current Design

- Processes ~10M orders in ~5 minutes
- 0.25 vCPU, 512 MB RAM sufficient

### Scaling Options

If data volume grows:
1. Increase Fargate resources (up to 4 vCPU, 30 GB RAM)
2. Use Spark on AWS Glue for distributed processing
3. Partition input data by month
4. Process months in parallel

## Next Steps

- Understand the aggregation logic: [Aggregation Math](04-aggregation-math.md)
- Deploy the infrastructure: [Deploy to AWS](05-deploy-aws.md)
