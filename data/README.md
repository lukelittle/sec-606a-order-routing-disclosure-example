# Data Directory

This directory contains order routing data for SEC Rule 606(a) processing.

## Generating Sample Data

Generate synthetic order data for testing:

```bash
python tools/generate_synthetic_data.py --year 2024 --quarter 1
```

This creates `sample_orders.csv` with realistic order routing patterns.

## Data Schema

### Input: orders.csv

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| order_id | string | Unique order identifier | ORD00001234 |
| account_id | string | Customer account ID | ACC1234 |
| symbol | string | Security symbol | AAPL |
| security_type | string | NMS_STOCK or OPTION | NMS_STOCK |
| order_type | string | MARKET or LIMIT | MARKET |
| directed_flag | boolean | Customer specified venue? | false |
| route_venue | string | Venue code | XNAS, BATS, EDGX |
| order_received_ts | ISO datetime | When order received | 2024-01-15T10:30:00 |
| routed_ts | ISO datetime | When order routed | 2024-01-15T10:30:00.123 |
| qty | integer | Order quantity | 100 |

### Sample Row

```csv
order_id,account_id,symbol,security_type,order_type,directed_flag,route_venue,order_received_ts,routed_ts,qty
ORD00001234,ACC1234,AAPL,NMS_STOCK,MARKET,false,BATS,2024-01-15T10:30:00,2024-01-15T10:30:00.123,100
```

## Venue Codes

Common routing venues:

- **XNAS**: NASDAQ
- **XNYS**: New York Stock Exchange
- **BATS**: BATS Global Markets
- **EDGX**: EDGX Exchange
- **ARCA**: NYSE Arca

## Data Characteristics

The synthetic data generator creates realistic patterns:

### Non-Directed vs Directed
- 80% non-directed (broker has routing discretion)
- 20% directed (customer specified venue)

### Security Types
- 50% NMS stocks
- 50% listed options

### Order Types
- 60% market orders
- 40% limit orders

### PFOF Simulation

The generator simulates payment for order flow bias:

**Market Orders** (higher PFOF):
- BATS: 45% (disproportionately high)
- XNAS: 15%
- XNYS: 15%
- EDGX: 15%
- ARCA: 10%

**Limit Orders** (lower PFOF):
- More evenly distributed across venues

This creates realistic patterns where market orders are preferentially routed to PFOF-paying venues.

## Data Versioning

For production use, version your datasets:

```
data/
  v1/
    orders.csv
    metadata.json
  v2/
    orders.csv
    metadata.json
```

Each version should include metadata:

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

## Data Quality Checks

Before processing, verify:

1. **Date range**: Orders cover target quarter
2. **Required columns**: All columns present
3. **Data types**: Correct types for each column
4. **Valid values**: 
   - security_type in (NMS_STOCK, OPTION)
   - order_type in (MARKET, LIMIT)
   - directed_flag is boolean
5. **No nulls**: Critical fields not null

## File Formats

### CSV (Recommended for small datasets)
- Easy to inspect
- Works with Excel/spreadsheets
- ~1 GB for 10M orders

### Parquet (Recommended for large datasets)
- Columnar format
- Compressed
- Faster to read
- ~200 MB for 10M orders

Generate Parquet:

```bash
python tools/generate_synthetic_data.py \
  --year 2024 \
  --quarter 1 \
  --format parquet
```

## S3 Upload

For AWS deployment, upload to S3:

```bash
# Get bucket name from Terraform
S3_BUCKET=$(cd terraform/envs/dev && terraform output -raw s3_bucket_name)

# Upload data
aws s3 cp data/sample_orders.csv s3://$S3_BUCKET/data/orders.csv

# Or upload versioned
aws s3 cp data/sample_orders.csv s3://$S3_BUCKET/data/v1/orders.csv
```

## Data Retention

For regulatory compliance:
- Retain input data for 7 years
- Version all datasets
- Record checksums
- Document data sources

## Privacy Note

⚠️ **Never commit real customer data to git!**

This directory is gitignored. Only synthetic/sample data should be used for development and testing.

## Next Steps

1. Generate sample data
2. Inspect with pandas or Excel
3. Run local report
4. Validate output

See [QUICK_START.md](../QUICK_START.md) for full workflow.
