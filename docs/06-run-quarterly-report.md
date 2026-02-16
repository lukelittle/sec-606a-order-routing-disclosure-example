# Run Quarterly Report

This guide explains how to generate SEC Rule 606(a) quarterly reports both locally and on AWS.

## Local Execution

### Step 1: Generate Synthetic Data

```bash
python tools/generate_synthetic_data.py \
  --year 2024 \
  --quarter 1 \
  --num-orders 10000 \
  --output data/sample_orders.csv
```

Output:
```
Generating 10000 orders for Q1 2024...

Generated order statistics:
  Total orders: 10000
  Non-directed: 8000 (80.0%)
  Directed: 2000 (20.0%)

Venue distribution (non-directed market orders):
  BATS: 2250 (45.0%)
  XNAS: 750 (15.0%)
  XNYS: 750 (15.0%)
  EDGX: 750 (15.0%)
  ARCA: 500 (10.0%)

✓ Saved to data/sample_orders.csv
```

### Step 2: Run Report Locally

```bash
make local-quarter YEAR=2024 Q=1
```

Or directly:

```bash
python local/run_report.py \
  --year 2024 \
  --quarter 1 \
  --input data/sample_orders.csv \
  --output dist/
```

Output:
```
============================================================
SEC Rule 606(a) Local Report Generator
============================================================
Year:    2024
Quarter: Q1
Input:   data/sample_orders.csv
Output:  dist/
============================================================

2024-04-01 12:00:00 - INFO - Loading data from data/sample_orders.csv
2024-04-01 12:00:00 - INFO - Loaded 10000 orders
2024-04-01 12:00:00 - INFO - Filtering non-directed orders
2024-04-01 12:00:00 - INFO - Filtered to 8000 non-directed orders
2024-04-01 12:00:00 - INFO - Deriving time periods
2024-04-01 12:00:00 - INFO - Filtering for Q1 2024
2024-04-01 12:00:00 - INFO - Filtered to 8000 orders in target quarter
2024-04-01 12:00:00 - INFO - Computing aggregations
2024-04-01 12:00:00 - INFO - Generated 30 aggregation rows
2024-04-01 12:00:00 - INFO - Writing CSV to dist/monthly_summary.csv
2024-04-01 12:00:00 - INFO - Writing JSON to dist/quarterly_summary.json
2024-04-01 12:00:00 - INFO - Writing HTML to dist/disclosure_report.html
2024-04-01 12:00:00 - INFO - Saved metadata to dist/run_metadata.json

✓ Report generated successfully!

Outputs:
  - dist/monthly_summary.csv
  - dist/quarterly_summary.json
  - dist/disclosure_report.html
  - dist/run_metadata.json

View the report:
  open dist/disclosure_report.html
```

### Step 3: Review Outputs

#### CSV Output (monthly_summary.csv)

```csv
month,security_type,venue,venue_order_count,pct_total,pct_market,pct_limit
2024-01,NMS_STOCK,BATS,1200,45.0,60.0,30.0
2024-01,NMS_STOCK,XNAS,667,25.0,20.0,30.0
2024-01,NMS_STOCK,XNYS,533,20.0,15.0,25.0
2024-01,NMS_STOCK,EDGX,267,10.0,5.0,15.0
```

#### JSON Output (quarterly_summary.json)

```json
{
  "report_metadata": {
    "year": 2024,
    "quarter": 1,
    "run_id": "20240401_120000",
    "run_timestamp": "2024-04-01T12:00:00Z",
    "total_rows": 30
  },
  "months": [
    {
      "month": "2024-01",
      "security_types": [
        {
          "security_type": "NMS_STOCK",
          "total_orders": 2667,
          "venues": [
            {
              "venue": "BATS",
              "order_count": 1200,
              "pct_total": 45.0,
              "pct_market": 60.0,
              "pct_limit": 30.0
            }
          ]
        }
      ]
    }
  ]
}
```

#### HTML Output (disclosure_report.html)

Open in browser to see formatted disclosure report with tables and styling.

## AWS Execution

### Manual Trigger

```bash
# Navigate to Terraform directory
cd terraform/envs/dev

# Get state machine ARN
STATE_MACHINE_ARN=$(terraform output -raw state_machine_arn)

# Trigger execution
aws stepfunctions start-execution \
  --state-machine-arn $STATE_MACHINE_ARN \
  --name "manual-q1-2024-$(date +%Y%m%d-%H%M%S)" \
  --input '{"year": 2024, "quarter": 1}'
```

Response:
```json
{
  "executionArn": "arn:aws:states:us-east-1:123456789012:execution:sec-606a-workflow-dev:manual-q1-2024-20240401-120000",
  "startDate": "2024-04-01T12:00:00.000Z"
}
```

### Monitor Execution

#### Via AWS CLI

```bash
# Get execution status
aws stepfunctions describe-execution \
  --execution-arn <execution-arn>
```

#### Via AWS Console

1. Navigate to Step Functions console
2. Click on state machine: `sec-606a-workflow-dev`
3. View execution list
4. Click on specific execution to see visual workflow

### View CloudWatch Logs

```bash
# Tail Step Functions logs
aws logs tail /aws/stepfunctions/sec-606a-dev --follow

# Tail Batch job logs
aws logs tail /aws/batch/sec-606a --follow
```

### Download Reports

```bash
# Get S3 bucket name
S3_BUCKET=$(terraform output -raw s3_bucket_name)

# List reports for Q1 2024
aws s3 ls s3://$S3_BUCKET/reports/year=2024/quarter=Q1/ --recursive

# Download specific run
RUN_ID="20240401_120000"
aws s3 sync \
  s3://$S3_BUCKET/reports/year=2024/quarter=Q1/$RUN_ID/ \
  ./downloaded-reports/

# View HTML report
open downloaded-reports/disclosure_report.html
```

## Scheduled Execution

The system automatically runs quarterly via EventBridge:

```
Schedule: cron(0 9 1 1,4,7,10 ? *)
```

Execution times (9 AM UTC):
- January 1: Q4 of previous year
- April 1: Q1
- July 1: Q2
- October 1: Q3

### Verify Schedule

```bash
# List EventBridge rules
aws events list-rules --name-prefix sec-606a

# Describe rule
aws events describe-rule --name sec-606a-quarterly-dev
```

### Disable Scheduled Execution

```bash
# Disable rule
aws events disable-rule --name sec-606a-quarterly-dev
```

### Re-enable Scheduled Execution

```bash
# Enable rule
aws events enable-rule --name sec-606a-quarterly-dev
```

## Re-running Historical Quarters

To regenerate a report for a previous quarter:

```bash
# Re-run Q4 2023
aws stepfunctions start-execution \
  --state-machine-arn $STATE_MACHINE_ARN \
  --name "rerun-q4-2023-$(date +%Y%m%d-%H%M%S)" \
  --input '{"year": 2023, "quarter": 4}'
```

This creates a new run directory while preserving the original:

```
s3://bucket/reports/year=2023/quarter=Q4/
  20240101_090000/  # Original scheduled run
  20240401_120000/  # Manual re-run
```

## Validating Output

### Check Row Counts

```bash
# Count rows in CSV
wc -l dist/monthly_summary.csv

# Expected: 3 months × 2 security types × 5 venues = 30 rows (+ 1 header)
```

### Verify Percentages Sum to 100%

```python
import pandas as pd

df = pd.read_csv('dist/monthly_summary.csv')

for (month, sec_type), group in df.groupby(['month', 'security_type']):
    total = group['pct_total'].sum()
    print(f"{month} {sec_type}: {total:.2f}%")
    assert abs(total - 100.0) < 0.01, f"Percentages don't sum to 100%: {total}"
```

### Compare Multiple Runs

```bash
# Generate report twice
python local/run_report.py --year 2024 --quarter 1 --input data/sample_orders.csv --output dist/run1/
python local/run_report.py --year 2024 --quarter 1 --input data/sample_orders.csv --output dist/run2/

# Compare outputs (should be identical)
diff dist/run1/monthly_summary.csv dist/run2/monthly_summary.csv
```

## Common Issues

### Issue: No data for quarter

```
Error: No data to process after filtering
```

**Cause**: Input data doesn't contain orders for the specified quarter.

**Solution**: Verify input data date range:

```python
import pandas as pd
df = pd.read_csv('data/sample_orders.csv')
df['order_received_ts'] = pd.to_datetime(df['order_received_ts'])
print(df['order_received_ts'].min(), df['order_received_ts'].max())
```

### Issue: Percentages don't sum to 100%

**Cause**: Rounding errors or data quality issues.

**Solution**: Check for:
- Missing venues
- Duplicate orders
- Incorrect filtering logic

### Issue: AWS Batch job fails

**Cause**: Container errors, insufficient resources, or S3 access issues.

**Solution**: Check CloudWatch logs:

```bash
aws logs tail /aws/batch/sec-606a --follow
```

## Performance Benchmarks

| Order Count | Processing Time | Memory Usage |
|-------------|-----------------|--------------|
| 10,000      | ~5 seconds      | ~100 MB      |
| 100,000     | ~15 seconds     | ~200 MB      |
| 1,000,000   | ~60 seconds     | ~500 MB      |
| 10,000,000  | ~5 minutes      | ~2 GB        |

Current Fargate configuration (0.25 vCPU, 512 MB) handles up to ~1M orders comfortably.

## Next Steps

- Set up monitoring and alerts: [Observability](07-observability.md)
- Understand audit requirements: [Reproducibility and Audit](08-reproducibility-and-audit.md)
- Review cost optimization: [Cost and Cleanup](09-cost-and-cleanup.md)
