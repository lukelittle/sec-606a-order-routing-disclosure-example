#!/usr/bin/env python3
"""
Validate SEC Rule 606(a) report outputs.

This tool checks that generated reports meet quality standards:
- Percentages sum to 100%
- No negative values
- Required columns present
- Data types correct
"""

import argparse
import json
import sys
from pathlib import Path

import pandas as pd


class ReportValidator:
    """Validate 606(a) report outputs."""
    
    def __init__(self, output_dir: str):
        self.output_dir = Path(output_dir)
        self.errors = []
        self.warnings = []
    
    def validate_all(self) -> bool:
        """Run all validation checks."""
        print(f"Validating reports in {self.output_dir}")
        print("=" * 60)
        
        self.validate_csv()
        self.validate_json()
        self.validate_html()
        self.validate_metadata()
        
        print("\n" + "=" * 60)
        print(f"Validation complete: {len(self.errors)} errors, {len(self.warnings)} warnings")
        
        if self.errors:
            print("\nErrors:")
            for error in self.errors:
                print(f"  ✗ {error}")
        
        if self.warnings:
            print("\nWarnings:")
            for warning in self.warnings:
                print(f"  ⚠ {warning}")
        
        return len(self.errors) == 0
    
    def validate_csv(self):
        """Validate CSV output."""
        print("\nValidating CSV...")
        
        csv_path = self.output_dir / 'monthly_summary.csv'
        
        if not csv_path.exists():
            self.errors.append("CSV file not found: monthly_summary.csv")
            return
        
        try:
            df = pd.read_csv(csv_path)
        except Exception as e:
            self.errors.append(f"Failed to read CSV: {e}")
            return
        
        # Check required columns
        required_cols = ['month', 'security_type', 'venue', 'venue_order_count',
                        'pct_total', 'pct_market', 'pct_limit']
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            self.errors.append(f"Missing columns in CSV: {missing_cols}")
        
        # Check for empty data
        if len(df) == 0:
            self.errors.append("CSV contains no data")
            return
        
        # Check percentages
        if 'pct_total' in df.columns:
            if any(df['pct_total'] < 0):
                self.errors.append("Negative percentages found in pct_total")
            if any(df['pct_total'] > 100):
                self.errors.append("Percentages > 100% found in pct_total")
        
        # Check that percentages sum to ~100% for each month/security_type
        if all(col in df.columns for col in ['month', 'security_type', 'pct_total']):
            for (month, sec_type), group in df.groupby(['month', 'security_type']):
                total = group['pct_total'].sum()
                if abs(total - 100.0) > 0.1:
                    self.errors.append(
                        f"Percentages for {month} {sec_type} sum to {total:.2f}%, not 100%"
                    )
        
        print(f"  ✓ CSV validation complete ({len(df)} rows)")
    
    def validate_json(self):
        """Validate JSON output."""
        print("\nValidating JSON...")
        
        json_path = self.output_dir / 'quarterly_summary.json'
        
        if not json_path.exists():
            self.errors.append("JSON file not found: quarterly_summary.json")
            return
        
        try:
            with open(json_path) as f:
                data = json.load(f)
        except Exception as e:
            self.errors.append(f"Failed to read JSON: {e}")
            return
        
        # Check structure
        if 'report_metadata' not in data:
            self.errors.append("Missing 'report_metadata' in JSON")
        
        if 'months' not in data:
            self.errors.append("Missing 'months' in JSON")
            return
        
        # Check metadata fields
        metadata = data.get('report_metadata', {})
        required_metadata = ['year', 'quarter', 'run_id', 'run_timestamp']
        missing_metadata = [f for f in required_metadata if f not in metadata]
        if missing_metadata:
            self.errors.append(f"Missing metadata fields: {missing_metadata}")
        
        # Check months structure
        months = data.get('months', [])
        if len(months) == 0:
            self.warnings.append("No months in JSON output")
        
        for month_data in months:
            if 'month' not in month_data:
                self.errors.append("Month missing 'month' field")
            if 'security_types' not in month_data:
                self.errors.append("Month missing 'security_types' field")
        
        print(f"  ✓ JSON validation complete ({len(months)} months)")
    
    def validate_html(self):
        """Validate HTML output."""
        print("\nValidating HTML...")
        
        html_path = self.output_dir / 'disclosure_report.html'
        
        if not html_path.exists():
            self.errors.append("HTML file not found: disclosure_report.html")
            return
        
        try:
            with open(html_path) as f:
                html = f.read()
        except Exception as e:
            self.errors.append(f"Failed to read HTML: {e}")
            return
        
        # Basic checks
        if '<!DOCTYPE html>' not in html:
            self.warnings.append("HTML missing DOCTYPE declaration")
        
        if 'SEC Rule 606(a)' not in html:
            self.errors.append("HTML missing SEC Rule 606(a) title")
        
        if 'Educational Example Only' not in html:
            self.warnings.append("HTML missing educational disclaimer")
        
        print(f"  ✓ HTML validation complete ({len(html)} bytes)")
    
    def validate_metadata(self):
        """Validate metadata file."""
        print("\nValidating metadata...")
        
        metadata_path = self.output_dir / 'run_metadata.json'
        
        if not metadata_path.exists():
            self.errors.append("Metadata file not found: run_metadata.json")
            return
        
        try:
            with open(metadata_path) as f:
                metadata = json.load(f)
        except Exception as e:
            self.errors.append(f"Failed to read metadata: {e}")
            return
        
        # Check required fields
        required_fields = ['run_id', 'run_timestamp', 'year', 'quarter',
                          'total_rows_processed', 'input_dataset_version']
        missing_fields = [f for f in required_fields if f not in metadata]
        if missing_fields:
            self.errors.append(f"Missing metadata fields: {missing_fields}")
        
        # Check data types
        if 'year' in metadata and not isinstance(metadata['year'], int):
            self.errors.append("Metadata 'year' should be integer")
        
        if 'quarter' in metadata and not isinstance(metadata['quarter'], int):
            self.errors.append("Metadata 'quarter' should be integer")
        
        if 'total_rows_processed' in metadata and not isinstance(metadata['total_rows_processed'], int):
            self.errors.append("Metadata 'total_rows_processed' should be integer")
        
        print(f"  ✓ Metadata validation complete")


def main():
    parser = argparse.ArgumentParser(
        description='Validate SEC 606(a) report outputs'
    )
    parser.add_argument('--output-dir', required=True,
                       help='Directory containing report outputs')
    
    args = parser.parse_args()
    
    validator = ReportValidator(args.output_dir)
    success = validator.validate_all()
    
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
