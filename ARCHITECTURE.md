# Architecture Documentation

## System Architecture

### High-Level Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                         Trigger Layer                            │
│                                                                  │
│  ┌────────────────────────────────────────────────────────┐    │
│  │  Amazon EventBridge                                    │    │
│  │  • Quarterly cron: Jan 1, Apr 1, Jul 1, Oct 1        │    │
│  │  • 9 AM UTC execution                                 │    │
│  │  • Automatic parameter injection (year, quarter)      │    │
│  └──────────────────────┬─────────────────────────────────┘    │
└─────────────────────────┼──────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│                     Orchestration Layer                          │
│                                                                  │
│  ┌────────────────────────────────────────────────────────┐    │
│  │  AWS Step Functions State Machine                      │    │
│  │                                                         │    │
│  │  ┌──────────────┐                                      │    │
│  │  │ Validate     │  Check parameters                    │    │
│  │  │ Input        │  Generate run_id                     │    │
│  │  └──────┬───────┘                                      │    │
│  │         │                                               │    │
│  │         ▼                                               │    │
│  │  ┌──────────────┐                                      │    │
│  │  │ Execute      │  Submit to AWS Batch                 │    │
│  │  │ Batch Job    │  Wait for completion (.sync)         │    │
│  │  └──────┬───────┘                                      │    │
│  │         │                                               │    │
│  │         ▼                                               │    │
│  │  ┌──────────────┐                                      │    │
│  │  │ Record       │  Log completion                      │    │
│  │  │ Metadata     │  Update status                       │    │
│  │  └──────────────┘                                      │    │
│  │                                                         │    │
│  │  Error Handling:                                       │    │
│  │  • Catch all failures                                  │    │
│  │  • Log to CloudWatch                                   │    │
│  │  • Optional SNS notification                           │    │
│  └──────────────────────┬─────────────────────────────────┘    │
└─────────────────────────┼──────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│                       Compute Layer                              │
│                                                                  │
│  ┌────────────────────────────────────────────────────────┐    │
│  │  AWS Batch (Fargate)                                   │    │
│  │                                                         │    │
│  │  Container: Python 3.11                                │    │
│  │  Resources: 0.25 vCPU, 512 MB RAM                     │    │
│  │  Timeout: 1 hour                                       │    │
│  │                                                         │    │
│  │  Processing Steps:                                     │    │
│  │  1. Load data from S3                                  │    │
│  │     └─ Read CSV/Parquet                                │    │
│  │  2. Filter non-directed orders                         │    │
│  │     └─ directed_flag == false                          │    │
│  │  3. Filter security types                              │    │
│  │     └─ NMS_STOCK, OPTION                               │    │
│  │  4. Derive time periods                                │    │
│  │     └─ Extract month, quarter, year                    │    │
│  │  5. Filter target quarter                              │    │
│  │     └─ Match year and quarter                          │    │
│  │  6. Compute aggregations                               │    │
│  │     └─ Group by month, security_type, venue            │    │
│  │     └─ Calculate percentages                           │    │
│  │  7. Generate CSV output                                │    │
│  │     └─ monthly_summary.csv                             │    │
│  │  8. Generate JSON output                               │    │
│  │     └─ quarterly_summary.json                          │    │
│  │  9. Generate HTML output                               │    │
│  │     └─ disclosure_report.html                          │    │
│  │  10. Write to S3                                       │    │
│  │     └─ Versioned path with run_id                      │    │
│  │  11. Save metadata                                     │    │
│  │     └─ run_metadata.json                               │    │
│  │  12. Record to DynamoDB                                │    │
│  │     └─ Audit trail entry                               │    │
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
│  Bucket Structure:   │        │  Table Schema:       │
│  /data/              │        │  PK: run_id          │
│    orders.csv        │        │  SK: run_timestamp   │
│    v1/               │        │                      │
│      orders.csv      │        │  Attributes:         │
│      metadata.json   │        │  • year              │
│                      │        │  • quarter           │
│  /reports/           │        │  • year_quarter      │
│    year=YYYY/        │        │  • input_version     │
│      quarter=QX/     │        │  • total_rows        │
│        run_id/       │        │  • code_version      │
│          monthly.csv │        │  • checksums         │
│          quarterly.json│      │                      │
│          report.html │        │  GSI:                │
│          metadata.json│       │  • year_quarter      │
│                      │        │    (for queries)     │
│  Features:           │        │                      │
│  • Versioning        │        │  Features:           │
│  • Encryption        │        │  • Point-in-time     │
│  • Lifecycle rules   │        │    recovery          │
│  • Access logging    │        │  • On-demand billing │
└──────────────────────┘        └──────────────────────┘
```

## Data Flow

### Input Data Flow

```
1. Historical Orders (CSV/Parquet)
   │
   ├─ Source: Trading system
   ├─ Format: CSV or Parquet
   ├─ Size: ~1 GB per quarter (10M orders)
   │
   ▼
2. Upload to S3
   │
   ├─ Path: s3://bucket/data/orders.csv
   ├─ Versioning: Enabled
   ├─ Encryption: AES-256
   │
   ▼
3. Batch Job Reads
   │
   ├─ Pandas DataFrame
   ├─ Memory: ~500 MB
   ├─ Processing: In-memory
   │
   ▼
4. Filtering & Transformation
   │
   ├─ Filter: Non-directed orders (80%)
   ├─ Filter: Reportable security types
   ├─ Filter: Target quarter
   ├─ Result: ~2M orders for quarter
   │
   ▼
5. Aggregation
   │
   ├─ Group by: month, security_type, venue
   ├─ Calculate: Percentages
   ├─ Result: ~30 aggregated rows
   │
   ▼
6. Output Generation
   │
   ├─ CSV: Machine-readable
   ├─ JSON: Structured data
   ├─ HTML: Human-readable
   │
   ▼
7. Write to S3
   │
   └─ Path: s3://bucket/reports/year=YYYY/quarter=QX/run_id/
```

### Metadata Flow

```
1. Execution Start
   │
   ├─ EventBridge triggers Step Functions
   ├─ Parameters: {year: 2024, quarter: 1}
   ├─ Generate: run_id = timestamp
   │
   ▼
2. Batch Job Execution
   │
   ├─ Record: Input dataset version
   ├─ Record: Code version (git commit)
   ├─ Record: Row counts at each step
   │
   ▼
3. Output Generation
   │
   ├─ Compute: Output checksums (SHA-256)
   ├─ Record: Output paths
   │
   ▼
4. Metadata Persistence
   │
   ├─ Write: run_metadata.json to S3
   ├─ Write: Entry to DynamoDB
   │
   ▼
5. Audit Trail Complete
   │
   └─ Queryable by: run_id, year_quarter, timestamp
```

## Component Details

### 1. EventBridge Scheduler

**Purpose**: Trigger quarterly report generation automatically

**Configuration**:
```
Schedule: cron(0 9 1 1,4,7,10 ? *)
Timezone: UTC
Target: Step Functions state machine
```

**Execution Times**:
- January 1, 9:00 AM UTC → Q4 of previous year
- April 1, 9:00 AM UTC → Q1
- July 1, 9:00 AM UTC → Q2
- October 1, 9:00 AM UTC → Q3

**Input Transformation**:
```json
{
  "year": "<current-year>",
  "quarter": "<derived-from-month>"
}
```

### 2. Step Functions State Machine

**Purpose**: Orchestrate execution workflow

**States**:

1. **ValidateInput**
   - Type: Pass
   - Validates year and quarter parameters
   - Generates run_id from execution name

2. **ExecuteBatchJob**
   - Type: Task
   - Resource: AWS Batch
   - Integration: .sync (wait for completion)
   - Timeout: 1 hour
   - Retry: 2 attempts with exponential backoff

3. **RecordMetadata**
   - Type: Pass
   - Logs completion (actual recording done by batch job)

4. **JobSucceeded**
   - Type: Succeed
   - Marks execution as successful

5. **JobFailed**
   - Type: Fail
   - Triggered by catch block
   - Logs error details

**Error Handling**:
- Catches all errors (States.ALL)
- Logs to CloudWatch
- Optional SNS notification
- Preserves execution history

### 3. AWS Batch

**Purpose**: Execute containerized processing job

**Compute Environment**:
- Type: Fargate (serverless)
- Max vCPUs: 4
- Networking: Default VPC
- Security: Egress-only

**Job Definition**:
- Platform: Fargate
- Container: Python 3.11
- vCPU: 0.25
- Memory: 512 MB
- Timeout: 1 hour

**Container**:
- Base: python:3.11-slim
- Dependencies: pandas, boto3, jinja2
- Entrypoint: python -m batch.job
- Environment:
  - S3_BUCKET
  - DYNAMODB_TABLE
  - GIT_COMMIT

**IAM Permissions**:
- S3: GetObject, PutObject, ListBucket
- DynamoDB: PutItem, GetItem, Query
- CloudWatch: CreateLogStream, PutLogEvents

### 4. S3 Storage

**Purpose**: Store input data and output reports

**Bucket Configuration**:
- Versioning: Enabled
- Encryption: AES-256 (server-side)
- Public access: Blocked
- Lifecycle: Archive to Glacier after 90 days

**Directory Structure**:
```
/data/
  orders.csv              # Current dataset
  v1/
    orders.csv            # Versioned dataset
    metadata.json         # Dataset metadata
  v2/
    orders.csv
    metadata.json

/reports/
  year=2024/
    quarter=Q1/
      20240401_090000/    # First run
        monthly_summary.csv
        quarterly_summary.json
        disclosure_report.html
        run_metadata.json
      20240415_120000/    # Re-run
        monthly_summary.csv
        quarterly_summary.json
        disclosure_report.html
        run_metadata.json
```

**Access Patterns**:
- Read: Batch job reads input data
- Write: Batch job writes reports
- Query: Athena for historical analysis (optional)

### 5. DynamoDB

**Purpose**: Track execution metadata for audit

**Table Schema**:
```
Primary Key:
  Partition Key: run_id (String)
  Sort Key: run_timestamp (String)

Attributes:
  year (Number)
  quarter (Number)
  year_quarter (String)  # "2024-Q1"
  input_dataset_version (String)
  input_dataset_path (String)
  input_dataset_checksum (String)
  total_rows_processed (Number)
  code_version (String)
  container_image (String)
  execution_arn (String)
  batch_job_id (String)
  output_path (String)
  output_checksums (Map)
  status (String)

Global Secondary Index:
  Name: year-quarter-index
  Partition Key: year_quarter
  Sort Key: run_timestamp
  Projection: ALL
```

**Query Patterns**:
1. Get specific run: `run_id = "20240401_090000"`
2. Get all runs for quarter: `year_quarter = "2024-Q1"`
3. Get latest run: Query by year_quarter, sort by timestamp DESC

**Billing**: On-demand (pay per request)

### 6. CloudWatch

**Purpose**: Logging, metrics, and monitoring

**Log Groups**:
- `/aws/batch/sec-606a`: Batch job logs
- `/aws/stepfunctions/sec-606a-dev`: Step Functions logs

**Metrics**:
- Custom: OrdersProcessed, ProcessingDuration
- Built-in: ExecutionTime, JobDuration

**Alarms**:
- Job failures
- Long execution times
- Missing executions

**Retention**: 30 days (configurable)

## Security Architecture

### Network Security

```
┌─────────────────────────────────────────┐
│  VPC (Default)                          │
│                                         │
│  ┌───────────────────────────────────┐ │
│  │  Private Subnets                  │ │
│  │                                   │ │
│  │  ┌─────────────────────────────┐ │ │
│  │  │  Batch Compute Environment  │ │ │
│  │  │  • No public IP             │ │ │
│  │  │  • Egress only              │ │ │
│  │  │  • Security group           │ │ │
│  │  └─────────────────────────────┘ │ │
│  │                                   │ │
│  │  Outbound:                        │ │
│  │  • S3 (via VPC endpoint)         │ │
│  │  • DynamoDB (via VPC endpoint)   │ │
│  │  • ECR (for container pull)      │ │
│  │  • CloudWatch (for logs)         │ │
│  └───────────────────────────────────┘ │
└─────────────────────────────────────────┘
```

### IAM Security

**Principle of Least Privilege**:

1. **Batch Execution Role**:
   - S3: Read data, write reports (specific bucket only)
   - DynamoDB: Write metadata (specific table only)
   - CloudWatch: Write logs

2. **Step Functions Role**:
   - Batch: Submit jobs, describe jobs
   - CloudWatch: Write logs

3. **EventBridge Role**:
   - Step Functions: Start execution (specific state machine only)

**No Cross-Account Access**: All resources in same account

### Data Security

**Encryption**:
- S3: AES-256 server-side encryption
- DynamoDB: Encryption at rest
- CloudWatch: Encrypted logs
- In-transit: TLS 1.2+

**Access Control**:
- S3: Bucket policies + IAM
- DynamoDB: IAM only
- No public access

## Scalability

### Current Capacity

- Orders per quarter: Up to 1M
- Processing time: ~5 minutes
- Memory usage: ~500 MB
- Cost: ~$0.01 per run

### Scaling Options

**Vertical Scaling** (increase resources):
```hcl
resourceRequirements = [
  { type = "VCPU", value = "1.0" },    # 4x increase
  { type = "MEMORY", value = "2048" }  # 4x increase
]
```

Capacity: Up to 10M orders

**Horizontal Scaling** (parallel processing):
```python
# Process months in parallel
for month in months:
    submit_batch_job(year, quarter, month)
```

Capacity: 100M+ orders

**Technology Upgrade** (Spark):
```
AWS Glue (Spark) instead of Batch (Pandas)
```

Capacity: 1B+ orders

## Disaster Recovery

### Backup Strategy

**S3**:
- Versioning: Enabled
- Cross-region replication: Optional
- Lifecycle: Archive to Glacier

**DynamoDB**:
- Point-in-time recovery: Enabled
- On-demand backups: Manual
- Retention: 35 days

**Code**:
- Git repository: GitHub
- Container images: ECR with lifecycle policy

### Recovery Procedures

**Scenario 1: Accidental deletion**
- S3: Restore from version history
- DynamoDB: Point-in-time recovery

**Scenario 2: Region failure**
- Deploy to different region
- Restore data from backups
- Update DNS/endpoints

**Scenario 3: Data corruption**
- Identify last good run from metadata
- Re-run from that point
- Compare outputs

## Monitoring and Alerting

### Health Checks

1. **Execution Success Rate**
   - Metric: ExecutionsSucceeded / ExecutionsStarted
   - Threshold: < 95%
   - Action: Alert

2. **Processing Duration**
   - Metric: ExecutionTime
   - Threshold: > 30 minutes
   - Action: Alert

3. **Data Quality**
   - Check: Percentages sum to 100%
   - Check: No negative values
   - Action: Fail job

### Dashboards

**Operations Dashboard**:
- Execution history (last 30 days)
- Success/failure rate
- Average processing time
- Cost trends

**Data Quality Dashboard**:
- Row counts by quarter
- Venue distribution
- Order type breakdown
- Anomaly detection

## Cost Architecture

### Cost Breakdown

**Fixed Costs** (monthly):
- S3 storage: $0.02
- DynamoDB: $0.00 (on-demand)
- ECR: $0.05
- Total: ~$0.07/month

**Variable Costs** (per execution):
- Batch compute: $0.01
- Step Functions: $0.00
- Data transfer: $0.00
- Total: ~$0.01/execution

**Quarterly Cost**: ~$0.10 (1 execution + storage)

**Annual Cost**: ~$0.40 + storage growth

### Cost Optimization

1. Use Fargate Spot (70% savings)
2. S3 lifecycle to Glacier (83% savings)
3. DynamoDB on-demand (vs provisioned)
4. Right-size compute resources
5. Delete old ECR images

## Next Steps

- Review detailed documentation: [docs/](docs/)
- Deploy infrastructure: [docs/05-deploy-aws.md](docs/05-deploy-aws.md)
- Run first report: [docs/06-run-quarterly-report.md](docs/06-run-quarterly-report.md)
