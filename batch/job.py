#!/usr/bin/env python3
"""
SEC Rule 606(a) Order Routing Disclosure Batch Job

This module implements the core aggregation logic for quarterly
order routing disclosure reports as required by SEC Rule 606(a).
"""

import argparse
import json
import logging
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple

import boto3
import pandas as pd
from jinja2 import Template

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class Rule606aProcessor:
    """Process order routing data and generate 606(a) disclosure reports."""
    
    SECURITY_TYPES = ["NMS_STOCK", "OPTION"]
    ORDER_TYPES = ["MARKET", "LIMIT"]
    
    def __init__(self, year: int, quarter: int, run_id: str = None):
        self.year = year
        self.quarter = quarter
        self.run_id = run_id or datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        self.run_timestamp = datetime.utcnow().isoformat()
        
    def load_data(self, input_path: str) -> pd.DataFrame:
        """Load order data from CSV or Parquet."""
        logger.info(f"Loading data from {input_path}")
        
        if input_path.endswith('.parquet'):
            df = pd.read_parquet(input_path)
        elif input_path.endswith('.csv'):
            df = pd.read_csv(input_path)
        else:
            raise ValueError(f"Unsupported file format: {input_path}")
        
        logger.info(f"Loaded {len(df)} orders")
        return df
    
    def filter_non_directed_orders(self, df: pd.DataFrame) -> pd.DataFrame:
        """Filter for non-directed customer orders only."""
        logger.info("Filtering non-directed orders")
        
        # Convert directed_flag to boolean if needed
        if df['directed_flag'].dtype == 'object':
            df['directed_flag'] = df['directed_flag'].map({'true': True, 'false': False, True: True, False: False})
        
        filtered = df[
            (df['directed_flag'] == False) &
            (df['security_type'].isin(self.SECURITY_TYPES))
        ].copy()
        
        logger.info(f"Filtered to {len(filtered)} non-directed orders")
        return filtered
    
    def derive_time_periods(self, df: pd.DataFrame) -> pd.DataFrame:
        """Derive month and quarter from order timestamps."""
        logger.info("Deriving time periods")
        
        df['order_received_ts'] = pd.to_datetime(df['order_received_ts'])
        df['month'] = df['order_received_ts'].dt.to_period('M').astype(str)
        df['derived_quarter'] = df['order_received_ts'].dt.quarter
        df['derived_year'] = df['order_received_ts'].dt.year
        
        return df
    
    def filter_quarter(self, df: pd.DataFrame) -> pd.DataFrame:
        """Filter data for the specified quarter."""
        logger.info(f"Filtering for Q{self.quarter} {self.year}")
        
        filtered = df[
            (df['derived_year'] == self.year) &
            (df['derived_quarter'] == self.quarter)
        ].copy()
        
        logger.info(f"Filtered to {len(filtered)} orders in target quarter")
        
        if len(filtered) == 0:
            logger.warning(f"No orders found for Q{self.quarter} {self.year}")
        
        return filtered
    
    def compute_aggregations(self, df: pd.DataFrame) -> pd.DataFrame:
        """Compute 606(a) aggregations by month, security type, and venue."""
        logger.info("Computing aggregations")
        
        results = []
        
        # Group by month and security type
        for (month, security_type), month_df in df.groupby(['month', 'security_type']):
            total_orders = len(month_df)
            total_market = len(month_df[month_df['order_type'] == 'MARKET'])
            total_limit = len(month_df[month_df['order_type'] == 'LIMIT'])
            
            # Group by venue within this month/security_type
            for venue, venue_df in month_df.groupby('route_venue'):
                venue_order_count = len(venue_df)
                venue_market_count = len(venue_df[venue_df['order_type'] == 'MARKET'])
                venue_limit_count = len(venue_df[venue_df['order_type'] == 'LIMIT'])
                
                # Calculate percentages
                pct_total = (venue_order_count / total_orders * 100) if total_orders > 0 else 0
                pct_market = (venue_market_count / total_market * 100) if total_market > 0 else 0
                pct_limit = (venue_limit_count / total_limit * 100) if total_limit > 0 else 0
                
                results.append({
                    'month': month,
                    'security_type': security_type,
                    'venue': venue,
                    'venue_order_count': venue_order_count,
                    'pct_total': round(pct_total, 2),
                    'pct_market': round(pct_market, 2),
                    'pct_limit': round(pct_limit, 2),
                    'total_orders': total_orders,
                    'total_market': total_market,
                    'total_limit': total_limit
                })
        
        result_df = pd.DataFrame(results)
        logger.info(f"Generated {len(result_df)} aggregation rows")
        
        return result_df
    
    def generate_csv(self, df: pd.DataFrame, output_path: str):
        """Generate CSV output."""
        logger.info(f"Writing CSV to {output_path}")
        
        output_df = df[['month', 'security_type', 'venue', 'venue_order_count', 
                        'pct_total', 'pct_market', 'pct_limit']]
        output_df.to_csv(output_path, index=False)
    
    def generate_json(self, df: pd.DataFrame, output_path: str):
        """Generate structured JSON output."""
        logger.info(f"Writing JSON to {output_path}")
        
        output = {
            'report_metadata': {
                'year': self.year,
                'quarter': self.quarter,
                'run_id': self.run_id,
                'run_timestamp': self.run_timestamp,
                'total_rows': len(df)
            },
            'months': []
        }
        
        for month in sorted(df['month'].unique()):
            month_data = {
                'month': month,
                'security_types': []
            }
            
            month_df = df[df['month'] == month]
            
            for security_type in self.SECURITY_TYPES:
                sec_df = month_df[month_df['security_type'] == security_type]
                
                if len(sec_df) == 0:
                    continue
                
                security_data = {
                    'security_type': security_type,
                    'total_orders': int(sec_df.iloc[0]['total_orders']),
                    'venues': []
                }
                
                for _, row in sec_df.iterrows():
                    security_data['venues'].append({
                        'venue': row['venue'],
                        'order_count': int(row['venue_order_count']),
                        'pct_total': float(row['pct_total']),
                        'pct_market': float(row['pct_market']),
                        'pct_limit': float(row['pct_limit'])
                    })
                
                month_data['security_types'].append(security_data)
            
            output['months'].append(month_data)
        
        with open(output_path, 'w') as f:
            json.dump(output, f, indent=2)
    
    def generate_html(self, df: pd.DataFrame, output_path: str):
        """Generate HTML disclosure report."""
        logger.info(f"Writing HTML to {output_path}")
        
        template = Template(HTML_TEMPLATE)
        
        html = template.render(
            year=self.year,
            quarter=self.quarter,
            run_id=self.run_id,
            run_timestamp=self.run_timestamp,
            months=self._prepare_html_data(df)
        )
        
        with open(output_path, 'w') as f:
            f.write(html)
    
    def _prepare_html_data(self, df: pd.DataFrame) -> List[Dict]:
        """Prepare data structure for HTML template."""
        months_data = []
        
        for month in sorted(df['month'].unique()):
            month_df = df[df['month'] == month]
            
            security_types_data = []
            for security_type in self.SECURITY_TYPES:
                sec_df = month_df[month_df['security_type'] == security_type]
                
                if len(sec_df) == 0:
                    continue
                
                venues_data = sec_df.to_dict('records')
                
                security_types_data.append({
                    'security_type': security_type,
                    'venues': venues_data
                })
            
            months_data.append({
                'month': month,
                'security_types': security_types_data
            })
        
        return months_data
    
    def save_metadata(self, output_dir: str, total_rows: int, input_version: str = "v1"):
        """Save run metadata for audit purposes."""
        metadata = {
            'run_id': self.run_id,
            'run_timestamp': self.run_timestamp,
            'year': self.year,
            'quarter': self.quarter,
            'total_rows_processed': total_rows,
            'input_dataset_version': input_version,
            'code_version': os.getenv('GIT_COMMIT', 'unknown')
        }
        
        metadata_path = os.path.join(output_dir, 'run_metadata.json')
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        logger.info(f"Saved metadata to {metadata_path}")
    
    def process(self, input_path: str, output_dir: str) -> Dict:
        """Execute full processing pipeline."""
        logger.info(f"Starting 606(a) processing for Q{self.quarter} {self.year}")
        
        # Create output directory
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        # Load and process data
        df = self.load_data(input_path)
        df = self.filter_non_directed_orders(df)
        df = self.derive_time_periods(df)
        df = self.filter_quarter(df)
        
        if len(df) == 0:
            logger.error("No data to process after filtering")
            return {'status': 'error', 'message': 'No data for specified quarter'}
        
        # Compute aggregations
        agg_df = self.compute_aggregations(df)
        
        # Generate outputs
        self.generate_csv(agg_df, os.path.join(output_dir, 'monthly_summary.csv'))
        self.generate_json(agg_df, os.path.join(output_dir, 'quarterly_summary.json'))
        self.generate_html(agg_df, os.path.join(output_dir, 'disclosure_report.html'))
        
        # Save metadata
        self.save_metadata(output_dir, len(df))
        
        logger.info("Processing complete")
        
        return {
            'status': 'success',
            'run_id': self.run_id,
            'total_orders_processed': len(df),
            'output_dir': output_dir
        }


HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>SEC Rule 606(a) Order Routing Disclosure - Q{{ quarter }} {{ year }}</title>
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .header {
            background-color: #003d7a;
            color: white;
            padding: 30px;
            border-radius: 8px;
            margin-bottom: 30px;
        }
        .header h1 {
            margin: 0 0 10px 0;
            font-size: 28px;
        }
        .header p {
            margin: 5px 0;
            opacity: 0.9;
        }
        .disclaimer {
            background-color: #fff3cd;
            border-left: 4px solid #ffc107;
            padding: 15px;
            margin-bottom: 30px;
            border-radius: 4px;
        }
        .month-section {
            background-color: white;
            padding: 25px;
            margin-bottom: 25px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        .month-section h2 {
            color: #003d7a;
            border-bottom: 2px solid #003d7a;
            padding-bottom: 10px;
            margin-top: 0;
        }
        .security-type {
            margin: 20px 0;
        }
        .security-type h3 {
            color: #555;
            font-size: 18px;
        }
        table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 15px;
        }
        th {
            background-color: #f8f9fa;
            padding: 12px;
            text-align: left;
            border-bottom: 2px solid #dee2e6;
            font-weight: 600;
        }
        td {
            padding: 10px 12px;
            border-bottom: 1px solid #dee2e6;
        }
        tr:hover {
            background-color: #f8f9fa;
        }
        .footer {
            margin-top: 40px;
            padding: 20px;
            background-color: white;
            border-radius: 8px;
            font-size: 14px;
            color: #666;
        }
        .metadata {
            font-size: 12px;
            color: #999;
            margin-top: 10px;
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>SEC Rule 606(a) Order Routing Disclosure</h1>
        <p><strong>Reporting Period:</strong> Q{{ quarter }} {{ year }}</p>
        <p><strong>Report Generated:</strong> {{ run_timestamp }}</p>
        <p><strong>Run ID:</strong> {{ run_id }}</p>
    </div>

    <div class="disclaimer">
        <strong>⚠️ Educational Example Only</strong><br>
        This is a simplified educational implementation using synthetic data. 
        This is not legal advice and is not intended for production regulatory filing.
    </div>

    {% for month_data in months %}
    <div class="month-section">
        <h2>{{ month_data.month }}</h2>
        
        {% for sec_type in month_data.security_types %}
        <div class="security-type">
            <h3>{{ sec_type.security_type }}</h3>
            
            <table>
                <thead>
                    <tr>
                        <th>Venue</th>
                        <th>Order Count</th>
                        <th>% of Total Orders</th>
                        <th>% of Market Orders</th>
                        <th>% of Limit Orders</th>
                    </tr>
                </thead>
                <tbody>
                    {% for venue in sec_type.venues %}
                    <tr>
                        <td><strong>{{ venue.venue }}</strong></td>
                        <td>{{ venue.venue_order_count }}</td>
                        <td>{{ venue.pct_total }}%</td>
                        <td>{{ venue.pct_market }}%</td>
                        <td>{{ venue.pct_limit }}%</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
        {% endfor %}
    </div>
    {% endfor %}

    <div class="footer">
        <h3>Disclosure Statement</h3>
        <p>
            This report is provided pursuant to SEC Rule 606(a) under Regulation NMS. 
            The data reflects the routing of non-directed customer orders in NMS stocks 
            and listed options during the reporting period.
        </p>
        <p>
            Orders are routed to venues based on factors including execution quality, 
            speed, and cost. The firm may receive payment for order flow or other 
            routing incentives from certain venues.
        </p>
        <p>
            For questions regarding this disclosure, please contact our compliance department.
        </p>
        
        <div class="metadata">
            <strong>References:</strong><br>
            17 CFR 242.606 | SEC Rule 606 Overview | FINRA Best Execution Guidance
        </div>
    </div>
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description='SEC Rule 606(a) Batch Processor')
    parser.add_argument('--year', type=int, required=True, help='Report year')
    parser.add_argument('--quarter', type=int, required=True, choices=[1, 2, 3, 4], help='Report quarter')
    parser.add_argument('--input', required=True, help='Input data path (CSV or Parquet)')
    parser.add_argument('--output', required=True, help='Output directory')
    parser.add_argument('--run-id', help='Optional run ID (auto-generated if not provided)')
    
    args = parser.parse_args()
    
    processor = Rule606aProcessor(args.year, args.quarter, args.run_id)
    result = processor.process(args.input, args.output)
    
    if result['status'] == 'success':
        logger.info(f"Success: {result}")
        sys.exit(0)
    else:
        logger.error(f"Failed: {result}")
        sys.exit(1)


if __name__ == '__main__':
    main()
