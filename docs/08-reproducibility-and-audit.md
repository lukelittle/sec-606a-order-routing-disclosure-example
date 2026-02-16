# Reproducibility and Audit

## Why Reproducibility Matters

In regulatory systems, reproducibility is not optional. Auditors and regulators must be able to:

1. **Verify historical reports**: "Show me Q1 2024 again"
2. **Investigate discrepancies**: "Why did this number change?"
3. **Validate methodology**: "How was this calculated?"
4. **Trace data lineage**: "Where did this data come from?"

## The Reproducibility Challenge

A report is only reproducible if you can recreate it exactly. This requires tracking:

- **Input data version**: Which dataset was used?
- **Code version**: Which logic was executed?
- **Configuration**: What parameters were set?
- **Environment**: What dependencies were present?
- **Execution context**: When and how was it run?

## Our Reproducibility Strategy

### 1. Input Data Versioning

```
s3://bucket/data/
  v1/
    orders.csv
    metadata.json
  v2/
    orders.csv
    metadata.json
```

Each dataset version includes metadata:

```json
{
  "version": "v1",
  "created_at": "2024-01-01T00:00:00Z",
  "row_count": 1234567,
  "date_range": {
    "start": "2024-01-01",
    "end": "2024-03-31"
  },
  "checksum": "sha256:abc123..."
}
```

### 2. Code Versioning

Every container build includes git commit hash:

```dockerfile
ARG GIT_COMMIT=unknown
ENV GIT_COMMIT=${GIT_COMMIT}
```

Build script:

```bash
#!/bin/bash
GIT_COMMIT=$(git rev-parse HEAD)

docker build \
  --build-arg GIT_COMMIT=$GIT_COMMIT \
  -t sec-606a-batch:$GIT_COMMIT \
  .

docker tag sec-606a-batch:$GIT_COMMIT sec-606a-batch:latest
```

### 3. Output Versioning

Each execution writes to timestamped directory:

```
s3://bucket/reports/
  year=2024/
    quarter=Q1/
      20240401_090000/  # Scheduled run
        monthly_summary.csv
        quarterly_summary.json
        disclosure_report.html
        run_metadata.json
      20240415_120000/  # Manual re-run
        monthly_summary.csv
        quarterly_summary.json
        disclosure_report.html
        run_metadata.json
```

### 4. Metadata Tracking

Every execution records complete metadata:

```json
{
  "run_id": "20240401_090000",
  "run_timestamp": "2024-04-01T09:00:00Z",
  "year": 2024,
  "quarter": 1,
  "input_dataset_version": "v1",
  "input_dataset_path": "s3://bucket/data/v1/orders.csv",
  "input_dataset_checksum": "sha256:abc123...",
  "total_rows_processed": 1234567,
  "code_version": "abc123def456",
  "container_image": "123456789012.dkr.ecr.us-east-1.amazonaws.com/sec-606a-batch:abc123def456",
  "execution_arn": "arn:aws:states:...",
  "batch_job_id": "abc-123-def",
  "output_path": "s3://bucket/reports/year=2024/quarter=Q1/20240401_090000/",
  "output_checksums": {
    "monthly_summary.csv": "sha256:def456...",
    "quarterly_summary.json": "sha256:ghi789...",
    "disclosure_report.html": "sha256:jkl012..."
  }
}
```

## Reproducing a Historical Report

### Scenario: Auditor Request

> "We need to verify the Q1 2024 report that was filed on April 1, 2024."

### Step 1: Retrieve Metadata

```python
import boto3

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table('sec-606a-run-metadata-dev')

# Query by year/quarter
response = table.query(
    IndexName='year-quarter-index',
    KeyConditionExpression='year_quarter = :yq',
    ExpressionAttributeValues={':yq': '2024-Q1'}
)

# Find the April 1 run
original_run = [r for r in response['Items'] 
                if r['run_timestamp'].startswith('2024-04-01')][0]

print(f"Original run ID: {original_run['run_id']}")
print(f"Input version: {original_run['input_dataset_version']}")
print(f"Code version: {original_run['code_version']}")
```

### Step 2: Retrieve Input Data

```bash
# Download original input data
aws s3 cp \
  s3://bucket/data/v1/orders.csv \
  ./reproduction/input/orders.csv

# Verify checksum
sha256sum ./reproduction/input/orders.csv
# Should match: abc123...
```

### Step 3: Retrieve Code Version

```bash
# Checkout exact code version
git checkout abc123def456

# Or pull exact container image
docker pull 123456789012.dkr.ecr.us-east-1.amazonaws.com/sec-606a-batch:abc123def456
```

### Step 4: Re-run Processing

```bash
# Run with same parameters
python batch/job.py \
  --year 2024 \
  --quarter 1 \
  --input ./reproduction/input/orders.csv \
  --output ./reproduction/output/ \
  --run-id 20240401_090000_reproduction
```

### Step 5: Compare Outputs

```bash
# Download original outputs
aws s3 sync \
  s3://bucket/reports/year=2024/quarter=Q1/20240401_090000/ \
  ./reproduction/original/

# Compare CSV
diff ./reproduction/original/monthly_summary.csv \
     ./reproduction/output/monthly_summary.csv

# Compare JSON
diff <(jq -S . ./reproduction/original/quarterly_summary.json) \
     <(jq -S . ./reproduction/output/quarterly_summary.json)

# Verify checksums
sha256sum ./reproduction/output/monthly_summary.csv
# Should match: def456...
```

If outputs match exactly, reproduction is successful.

## Determinism Requirements

To ensure reproducibility, the processing logic must be deterministic:

### ✅ Deterministic Operations

```python
# Sorting
df = df.sort_values(['month', 'security_type', 'venue'])

# Grouping (on sorted data)
df.groupby(['month', 'security_type'])

# Aggregation
df['venue'].value_counts()

# Fixed rounding
round(percentage, 2)
```

### ❌ Non-Deterministic Operations

```python
# Random sampling
df.sample(n=1000)  # Different results each time

# Current timestamp in logic
df['processed_at'] = datetime.now()  # Changes each run

# Hash-based operations without seed
df.groupby('venue').apply(lambda x: x.sample(frac=0.1))

# Floating point without rounding
percentage = count / total  # May vary slightly
```

## Audit Trail Components

### 1. Execution Logs

CloudWatch logs capture every step:

```
2024-04-01 09:00:00 - INFO - Starting 606(a) processing for Q1 2024
2024-04-01 09:00:01 - INFO - Loading data from s3://bucket/data/v1/orders.csv
2024-04-01 09:00:02 - INFO - Loaded 1234567 orders
2024-04-01 09:00:03 - INFO - Filtering non-directed orders
2024-04-01 09:00:04 - INFO - Filtered to 987654 non-directed orders
...
2024-04-01 09:05:00 - INFO - Processing complete
```

### 2. Step Functions History

Complete execution history:

```json
{
  "events": [
    {
      "timestamp": "2024-04-01T09:00:00.000Z",
      "type": "ExecutionStarted",
      "executionStartedEventDetails": {
        "input": "{\"year\": 2024, \"quarter\": 1}"
      }
    },
    {
      "timestamp": "2024-04-01T09:00:01.000Z",
      "type": "TaskStateEntered",
      "stateEnteredEventDetails": {
        "name": "ExecuteBatchJob"
      }
    }
  ]
}
```

### 3. DynamoDB Metadata

Structured metadata for querying:

```python
# Query all runs for a quarter
response = table.query(
    IndexName='year-quarter-index',
    KeyConditionExpression='year_quarter = :yq',
    ExpressionAttributeValues={':yq': '2024-Q1'}
)

# Query by run ID
response = table.get_item(
    Key={
        'run_id': '20240401_090000',
        'run_timestamp': '2024-04-01T09:00:00Z'
    }
)
```

### 4. S3 Object Versioning

S3 versioning preserves all versions:

```bash
# List all versions of a file
aws s3api list-object-versions \
  --bucket $S3_BUCKET \
  --prefix reports/year=2024/quarter=Q1/

# Retrieve specific version
aws s3api get-object \
  --bucket $S3_BUCKET \
  --key reports/year=2024/quarter=Q1/20240401_090000/monthly_summary.csv \
  --version-id <version-id> \
  output.csv
```

## Data Lineage

Track data flow from source to report:

```
Raw Orders (S3)
    ↓ [Filter: directed_flag == false]
Non-Directed Orders
    ↓ [Filter: security_type in (NMS_STOCK, OPTION)]
Reportable Orders
    ↓ [Filter: year == 2024, quarter == 1]
Q1 2024 Orders
    ↓ [Group by: month, security_type, venue]
Aggregated Statistics
    ↓ [Calculate: percentages]
Final Report
```

Document lineage in metadata:

```json
{
  "lineage": {
    "source": "s3://bucket/data/v1/orders.csv",
    "transformations": [
      {
        "step": "filter_non_directed",
        "rows_before": 1234567,
        "rows_after": 987654
      },
      {
        "step": "filter_security_types",
        "rows_before": 987654,
        "rows_after": 987654
      },
      {
        "step": "filter_quarter",
        "rows_before": 987654,
        "rows_after": 246913
      },
      {
        "step": "aggregate",
        "rows_before": 246913,
        "rows_after": 30
      }
    ],
    "output": "s3://bucket/reports/year=2024/quarter=Q1/20240401_090000/"
  }
}
```

## Regulatory Examination

### Common Auditor Questions

**Q: "How was this percentage calculated?"**

A: Show aggregation logic in code + execution logs:

```python
# From batch/job.py, line 123
pct_total = (venue_order_count / total_orders) * 100
```

**Q: "What data was used?"**

A: Show metadata:

```json
{
  "input_dataset_version": "v1",
  "input_dataset_path": "s3://bucket/data/v1/orders.csv",
  "input_dataset_checksum": "sha256:abc123..."
}
```

**Q: "Can you reproduce this report?"**

A: Follow reproduction steps above and show identical outputs.

**Q: "Who triggered this execution?"**

A: Check CloudTrail:

```bash
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=ResourceName,AttributeValue=sec-606a-workflow-dev \
  --start-time 2024-04-01T00:00:00Z \
  --end-time 2024-04-02T00:00:00Z
```

## Retention Policy

### Regulatory Requirements

SEC Rule 17a-4 requires broker-dealers to retain records for:
- 6 years (general requirement)
- 3 years easily accessible

Our retention:
- **S3 reports**: 7 years (2555 days)
- **DynamoDB metadata**: Indefinite (low cost)
- **CloudWatch logs**: 30 days (sufficient for debugging)
- **CloudTrail**: 90 days (API audit)

### Lifecycle Policy

```hcl
lifecycle_rule {
  id     = "archive-and-expire"
  status = "Enabled"
  
  # Move to Glacier after 90 days
  transition {
    days          = 90
    storage_class = "GLACIER"
  }
  
  # Delete after 7 years
  expiration {
    days = 2555
  }
}
```

## Checksums and Integrity

### Computing Checksums

```python
import hashlib

def compute_checksum(file_path):
    sha256 = hashlib.sha256()
    with open(file_path, 'rb') as f:
        for chunk in iter(lambda: f.read(4096), b''):
            sha256.update(chunk)
    return f"sha256:{sha256.hexdigest()}"

# Record in metadata
checksums = {
    'monthly_summary.csv': compute_checksum('monthly_summary.csv'),
    'quarterly_summary.json': compute_checksum('quarterly_summary.json'),
    'disclosure_report.html': compute_checksum('disclosure_report.html')
}
```

### Verifying Integrity

```bash
# Verify file hasn't been tampered with
echo "def456... monthly_summary.csv" | sha256sum -c
```

## Best Practices

### 1. Never Overwrite Historical Data

❌ **Wrong**:
```python
s3.upload_file('report.csv', bucket, 'reports/Q1-2024/report.csv')
```

✅ **Correct**:
```python
s3.upload_file('report.csv', bucket, f'reports/year=2024/quarter=Q1/{run_id}/report.csv')
```

### 2. Always Record Metadata

❌ **Wrong**:
```python
# Just generate report
generate_report(year, quarter)
```

✅ **Correct**:
```python
# Generate report AND record metadata
result = generate_report(year, quarter)
save_metadata(result, input_version, code_version)
```

### 3. Use Immutable Infrastructure

❌ **Wrong**:
```bash
# SSH into server and update code
ssh server "cd /app && git pull"
```

✅ **Correct**:
```bash
# Build new container with version tag
docker build -t sec-606a:$GIT_COMMIT .
docker push sec-606a:$GIT_COMMIT
```

### 4. Test Reproducibility

```python
def test_reproducibility():
    # Run twice with same input
    result1 = process_606a(input_data, year=2024, quarter=1)
    result2 = process_606a(input_data, year=2024, quarter=1)
    
    # Outputs must be identical
    assert result1 == result2
```

## Next Steps

- Review cost optimization: [Cost and Cleanup](09-cost-and-cleanup.md)
- Return to overview: [Overview](00-overview.md)
