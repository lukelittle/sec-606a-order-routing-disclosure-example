# Quick Start Guide

Get up and running with the SEC Rule 606(a) system in 5 minutes.

## Local Development (No AWS Required)

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Generate Sample Data

```bash
python tools/generate_synthetic_data.py --year 2024 --quarter 1
```

### 3. Run Report

```bash
make local-quarter YEAR=2024 Q=1
```

### 4. View Output

```bash
open dist/disclosure_report.html
```

That's it! You've generated your first 606(a) report.

## AWS Deployment (Optional)

### Prerequisites

- AWS account
- AWS CLI configured
- Terraform installed
- Docker installed

### 1. Deploy Infrastructure

```bash
cd terraform/envs/dev
terraform init
terraform apply
```

### 2. Build and Push Container

```bash
# Get ECR URL from Terraform output
ECR_REPO=$(terraform output -raw ecr_repository_url)

# Build and push
cd ../../..
./scripts/build-and-push.sh us-east-1 $ECR_REPO
```

### 3. Upload Data

```bash
# Get S3 bucket name
S3_BUCKET=$(cd terraform/envs/dev && terraform output -raw s3_bucket_name)

# Upload sample data
aws s3 cp data/sample_orders.csv s3://$S3_BUCKET/data/orders.csv
```

### 4. Trigger Report

```bash
# Get state machine ARN
STATE_MACHINE=$(cd terraform/envs/dev && terraform output -raw state_machine_arn)

# Start execution
aws stepfunctions start-execution \
  --state-machine-arn $STATE_MACHINE \
  --input '{"year": 2024, "quarter": 1}'
```

### 5. Download Report

```bash
# Wait ~5 minutes for execution to complete

# List reports
aws s3 ls s3://$S3_BUCKET/reports/year=2024/quarter=Q1/ --recursive

# Download latest report
aws s3 sync s3://$S3_BUCKET/reports/year=2024/quarter=Q1/<run_id>/ ./reports/

# View
open reports/disclosure_report.html
```

## Common Commands

### Generate Different Quarters

```bash
# Q1 (Jan-Mar)
python tools/generate_synthetic_data.py --year 2024 --quarter 1
make local-quarter YEAR=2024 Q=1

# Q2 (Apr-Jun)
python tools/generate_synthetic_data.py --year 2024 --quarter 2
make local-quarter YEAR=2024 Q=2

# Q3 (Jul-Sep)
python tools/generate_synthetic_data.py --year 2024 --quarter 3
make local-quarter YEAR=2024 Q=3

# Q4 (Oct-Dec)
python tools/generate_synthetic_data.py --year 2024 --quarter 4
make local-quarter YEAR=2024 Q=4
```

### Run Tests

```bash
pytest tests/ -v
```

### Validate Output

```bash
python tools/validate_output.py --output-dir dist/
```

### Clean Up

```bash
# Local
make clean

# AWS
cd terraform/envs/dev
terraform destroy
```

## Troubleshooting

### Issue: "No module named 'batch'"

**Solution**: Run from repository root, not from subdirectory.

### Issue: "No data for specified quarter"

**Solution**: Ensure generated data matches the quarter you're processing:

```bash
python tools/generate_synthetic_data.py --year 2024 --quarter 1
make local-quarter YEAR=2024 Q=1  # Must match!
```

### Issue: AWS credentials not configured

**Solution**: Configure AWS CLI:

```bash
aws configure
```

## Next Steps

- Read the full documentation: [docs/00-overview.md](docs/00-overview.md)
- Understand the regulatory context: [docs/01-what-is-sec-606a.md](docs/01-what-is-sec-606a.md)
- Learn the architecture: [docs/03-batch-architecture-design.md](docs/03-batch-architecture-design.md)
- Read the blog post: [blog/posts/sec-rule-606a-order-routing-disclosure.md](blog/posts/sec-rule-606a-order-routing-disclosure.md)

## Getting Help

- Check the [documentation](docs/)
- Review [CONTRIBUTING.md](CONTRIBUTING.md)
- Open an issue on GitHub

## Educational Use

This project is designed for learning. Experiment with:

- Modifying aggregation logic
- Adding new output formats
- Implementing additional validations
- Optimizing for larger datasets
- Adding monitoring and alerting

Have fun learning about regulatory systems and cloud architecture!
