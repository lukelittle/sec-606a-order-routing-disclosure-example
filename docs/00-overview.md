# Overview: SEC Rule 606(a) Order Routing Disclosure System

## Purpose

This repository implements a simplified SEC Rule 606(a) quarterly order routing disclosure reporting system designed for graduate-level computer science students studying distributed systems and cloud architecture.

## Learning Objectives

By working through this project, you will learn:

1. **Deterministic Batch Processing**: How to build reproducible data pipelines that produce consistent results
2. **Regulatory Reporting Architecture**: Design patterns for compliance and audit systems
3. **Reproducibility and Idempotency**: Ensuring re-runs produce identical outputs
4. **Data Governance**: Versioning, lineage tracking, and audit trails
5. **Infrastructure-as-Code**: Using Terraform to provision cloud resources
6. **Auditability**: Recording metadata for regulatory examination
7. **Batch vs Streaming**: Understanding when to use scheduled vs real-time processing

## What This System Does

This system:

1. Ingests historical order routing data from S3
2. Filters for non-directed customer orders
3. Aggregates routing statistics by month, security type, and venue
4. Computes required percentages for 606(a) disclosure
5. Generates three output formats:
   - CSV (machine-readable)
   - JSON (structured data)
   - HTML (human-readable disclosure)
6. Stores outputs in versioned S3 paths
7. Records run metadata in DynamoDB
8. Supports deterministic re-runs for any quarter

## Architecture Overview

```
┌──────────────────────────────────────────────────────────────┐
│                     EventBridge Scheduler                     │
│              (Quarterly: Jan 1, Apr 1, Jul 1, Oct 1)         │
└────────────────────────────┬─────────────────────────────────┘
                             │
                             ▼
┌──────────────────────────────────────────────────────────────┐
│                   Step Functions Workflow                     │
│  ┌────────────┐   ┌────────────┐   ┌────────────┐           │
│  │  Validate  │──▶│   Execute  │──▶│   Record   │           │
│  │   Input    │   │ Batch Job  │   │  Metadata  │           │
│  └────────────┘   └────────────┘   └────────────┘           │
└────────────────────────────┬─────────────────────────────────┘
                             │
                             ▼
┌──────────────────────────────────────────────────────────────┐
│                      AWS Batch (Fargate)                      │
│                                                               │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  Python Container                                     │   │
│  │  • Load data from S3                                  │   │
│  │  • Filter non-directed orders                         │   │
│  │  • Compute aggregations                               │   │
│  │  • Generate CSV, JSON, HTML                           │   │
│  │  • Write to S3                                        │   │
│  └──────────────────────────────────────────────────────┘   │
└────────────────────────────┬─────────────────────────────────┘
                             │
                ┌────────────┴────────────┐
                ▼                         ▼
    ┌───────────────────┐     ┌───────────────────┐
    │   Amazon S3       │     │   DynamoDB        │
    │                   │     │                   │
    │  Reports:         │     │  Run Metadata:    │
    │  • CSV            │     │  • run_id         │
    │  • JSON           │     │  • timestamp      │
    │  • HTML           │     │  • input_version  │
    │                   │     │  • row_count      │
    └───────────────────┘     └───────────────────┘
```

## Key Design Principles

### 1. Determinism
Every run for a given quarter should produce identical results. This is achieved through:
- Parameterized execution (year, quarter)
- Versioned input datasets
- Consistent aggregation logic
- No random or time-dependent operations in core logic

### 2. Idempotency
Re-running the same quarter multiple times is safe and produces consistent outputs:
- Outputs are written to timestamped directories
- Previous runs are preserved
- Metadata tracks all executions

### 3. Auditability
Every execution is fully traceable:
- Run ID and timestamp
- Input dataset version
- Code version (git commit)
- Row counts and checksums
- Complete CloudWatch logs

### 4. Reproducibility
Historical reports can be regenerated:
- Input data is versioned and retained
- Code is version-controlled
- Infrastructure is defined as code
- Execution parameters are recorded

## Why Batch Processing?

SEC Rule 606(a) requires **quarterly** disclosure, not real-time reporting. This makes it an ideal candidate for batch processing:

- **Scheduled execution**: Reports are due quarterly, not continuously
- **Complete datasets**: We process all orders for a complete quarter
- **Deterministic results**: Batch processing ensures consistent aggregations
- **Cost efficiency**: No need for always-on streaming infrastructure
- **Simplicity**: Easier to test, debug, and audit than streaming systems

Contrast this with real-time trading controls (like best execution monitoring), which require streaming architectures.

## Repository Structure

```
.
├── batch/              # Core processing logic
├── local/              # Local development tools
├── tools/              # Data generation utilities
├── terraform/          # Infrastructure as Code
│   ├── modules/        # Reusable Terraform modules
│   └── envs/           # Environment configurations
├── docs/               # Workshop documentation
└── blog/               # Educational blog post
```

## Next Steps

1. Read [What is SEC Rule 606(a)?](01-what-is-sec-606a.md) to understand the regulatory context
2. Review [Batch Architecture Design](03-batch-architecture-design.md) for technical details
3. Follow [Deploy to AWS](05-deploy-aws.md) to set up the infrastructure
4. Run your first report with [Run Quarterly Report](06-run-quarterly-report.md)

## Disclaimer

⚠️ **Educational Purpose Only**

This is a simplified educational implementation using synthetic data. This is not legal advice and is not intended for production regulatory filing. Real-world 606(a) systems require additional complexity, legal review, and compliance oversight.
