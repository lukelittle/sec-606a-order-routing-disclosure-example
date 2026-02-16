#!/usr/bin/env python3
"""
Local development runner for SEC 606(a) reports.

This script allows running the quarterly report generation locally
without requiring AWS credentials or infrastructure.
"""

import argparse
import sys
from pathlib import Path

# Add parent directory to path to import batch module
sys.path.insert(0, str(Path(__file__).parent.parent))

from batch.job import Rule606aProcessor


def main():
    parser = argparse.ArgumentParser(
        description='Run SEC 606(a) quarterly report locally'
    )
    parser.add_argument('--year', type=int, required=True, help='Report year')
    parser.add_argument('--quarter', type=int, required=True, choices=[1, 2, 3, 4], 
                       help='Report quarter (1-4)')
    parser.add_argument('--input', required=True, help='Input CSV or Parquet file')
    parser.add_argument('--output', default='./dist', help='Output directory (default: ./dist)')
    
    args = parser.parse_args()
    
    print(f"\n{'='*60}")
    print(f"SEC Rule 606(a) Local Report Generator")
    print(f"{'='*60}")
    print(f"Year:    {args.year}")
    print(f"Quarter: Q{args.quarter}")
    print(f"Input:   {args.input}")
    print(f"Output:  {args.output}")
    print(f"{'='*60}\n")
    
    # Check input file exists
    if not Path(args.input).exists():
        print(f"Error: Input file not found: {args.input}")
        print("\nGenerate sample data first:")
        print(f"  python tools/generate_synthetic_data.py --year {args.year} --quarter {args.quarter}")
        sys.exit(1)
    
    # Create processor and run
    processor = Rule606aProcessor(args.year, args.quarter)
    result = processor.process(args.input, args.output)
    
    if result['status'] == 'success':
        print(f"\n✓ Report generated successfully!")
        print(f"\nOutputs:")
        print(f"  - {args.output}/monthly_summary.csv")
        print(f"  - {args.output}/quarterly_summary.json")
        print(f"  - {args.output}/disclosure_report.html")
        print(f"  - {args.output}/run_metadata.json")
        print(f"\nView the report:")
        print(f"  open {args.output}/disclosure_report.html")
        print()
        sys.exit(0)
    else:
        print(f"\n✗ Report generation failed: {result.get('message', 'Unknown error')}")
        sys.exit(1)


if __name__ == '__main__':
    main()
