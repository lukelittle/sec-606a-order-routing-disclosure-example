# SEC Rule 606(a) Order Routing Disclosure System

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Educational Purpose

This repository implements a simplified SEC Rule 606(a) quarterly order routing disclosure reporting system for graduate-level computer science students studying distributed systems and cloud architecture.

**⚠️ DISCLAIMER**: This is an educational example only. It uses synthetic data and simplified regulatory interpretation. This is not legal advice and is not intended for production regulatory filing.

## What You'll Learn

- Deterministic batch processing architecture
- Regulatory reporting system design
- Reproducibility and idempotency patterns
- Data governance and auditability
- Infrastructure-as-Code with Terraform
- Difference between streaming controls and scheduled disclosures

## What is SEC Rule 606(a)?

SEC Rule 606(a) under Regulation NMS requires broker-dealers to publicly publish quarterly reports describing the routing of non-directed customer orders in NMS stocks and listed options. Reports must:

- Be broken down by month within the quarter
- Disclose venues to which orders were routed
- Show percentage of total non-directed orders routed to each venue
- Show percentage of market orders vs limit orders routed to each venue
- Disclose material aspects of payment for order flow (PFOF) or routing incentives
- Be made publicly available and updated quarterly

**References**:
- [17 CFR 242.606](https://www.law.cornell.edu/cfr/text/17/242.606) (Cornell LII)
- [SEC Rule 606 Overview](https://www.sec.gov/rules/final/34-43590.htm)
- FINRA guidance on routing transparency and best execution

## Architecture

This system uses AWS serverless services for a reproducible quarterly batch pipeline:

```
┌─────────────────┐
│  EventBridge    │  Quarterly Cron
│  (Scheduled)    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Step Functions  │  Orchestration
│   Workflow      │
└────────┬────────┘
         │
         ▼
┌─────────────────┐       ┌──────────────┐
│   AWS Batch     │──────▶│  S3 Bucket   │
│  (Spark/Python) │       │   Reports    │
└─────────────────┘       └──────────────┘
         │
         ▼
┌─────────────────┐
│   DynamoDB      │  Run Metadata
│   Audit Table   │
└─────────────────┘
```

**Services Used**:
- Amazon S3 (raw data, curated data, report artifacts)
- AWS Batch (containerized Python batch job)
- AWS Step Functions (orchestration)
- Amazon EventBridge (quarterly scheduling)
- Amazon DynamoDB (run metadata tracking)
- Amazon Athena (optional querying)
- Amazon CloudWatch (logs and metrics)
- Terraform (infrastructure provisioning)

## Quick Start

### Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Generate synthetic data
python tools/generate_synthetic_data.py --year 2024 --quarter 1

# Run report locally
make local-quarter YEAR=2024 Q=1

# View output
open dist/disclosure_report.html
```

### AWS Deployment

```bash
# Configure AWS credentials
export AWS_PROFILE=your-profile

# Deploy infrastructure
cd terraform/envs/dev
terraform init
terraform apply

# Trigger manual run
aws stepfunctions start-execution \
  --state-machine-arn $(terraform output -raw state_machine_arn) \
  --input '{"year": 2024, "quarter": 1}'
```

## Repository Structure

```
.
├── README.md
├── Makefile
├── requirements.txt
├── batch/
│   └── job.py                    # Main batch processing logic
├── services/
│   └── orchestrator_lambda/      # Step Functions orchestration
├── local/
│   └── run_report.py             # Local development runner
├── tools/
│   ├── generate_synthetic_data.py
│   └── validate_output.py
├── terraform/
│   ├── modules/                  # Reusable Terraform modules
│   └── envs/
│       └── dev/                  # Development environment
├── docs/
│   ├── 00-overview.md
│   ├── 01-what-is-sec-606a.md
│   ├── 02-routing-vs-best-execution.md
│   ├── 03-batch-architecture-design.md
│   ├── 04-aggregation-math.md
│   ├── 05-deploy-aws.md
│   ├── 06-run-quarterly-report.md
│   ├── 07-observability.md
│   ├── 08-reproducibility-and-audit.md
│   └── 09-cost-and-cleanup.md
└── blog/
    └── posts/
        └── sec-rule-606a-order-routing-disclosure.md
```

## Documentation

Comprehensive workshop documentation is available in the `docs/` directory:

1. [Overview](docs/00-overview.md)
2. [What is SEC Rule 606(a)?](docs/01-what-is-sec-606a.md)
3. [Routing vs Best Execution](docs/02-routing-vs-best-execution.md)
4. [Batch Architecture Design](docs/03-batch-architecture-design.md)
5. [Aggregation Math](docs/04-aggregation-math.md)
6. [Deploy to AWS](docs/05-deploy-aws.md)
7. [Run Quarterly Report](docs/06-run-quarterly-report.md)
8. [Observability](docs/07-observability.md)
9. [Reproducibility and Audit](docs/08-reproducibility-and-audit.md)
10. [Cost and Cleanup](docs/09-cost-and-cleanup.md)

## Key Features

### Deterministic Processing
- Parameterized by year and quarter
- Idempotent re-runs produce consistent results
- Input dataset versioning

### Audit Trail
- DynamoDB metadata tracking
- Run ID, timestamp, input version
- Code version (git commit hash)
- Output checksums

### Multiple Output Formats
- CSV (machine-readable)
- JSON (structured data)
- HTML (human-readable disclosure)

### Reproducibility
- Versioned S3 paths: `s3://bucket/reports/year=YYYY/quarter=QX/run_timestamp/`
- Historical run tracking
- Deterministic aggregation logic

## Cost Estimate

Running this system in AWS (dev environment):
- S3 storage: ~$0.50/month
- AWS Batch (quarterly): ~$0.10/run
- DynamoDB (on-demand): ~$0.25/month
- Step Functions: ~$0.025/run
- **Total**: ~$1-2/month

See [Cost and Cleanup](docs/09-cost-and-cleanup.md) for details.

## Cleanup

```bash
cd terraform/envs/dev
terraform destroy
```

## License

MIT License - See LICENSE file for details.

## Contributing

This is an educational project. Contributions that improve clarity, add test cases, or enhance documentation are welcome.

## Acknowledgments

Built for graduate-level distributed systems education. Inspired by real-world regulatory reporting requirements but simplified for learning purposes.
