#!/usr/bin/env python3
"""
Generate synthetic order routing data for SEC 606(a) testing.

This tool creates realistic order data with configurable routing patterns
to simulate payment-for-order-flow bias and venue preferences.
"""

import argparse
import random
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
from faker import Faker

fake = Faker()
Faker.seed(42)
random.seed(42)


class SyntheticOrderGenerator:
    """Generate synthetic order routing data."""
    
    VENUES = ['XNAS', 'XNYS', 'BATS', 'EDGX', 'ARCA']
    SECURITY_TYPES = ['NMS_STOCK', 'OPTION']
    ORDER_TYPES = ['MARKET', 'LIMIT']
    
    # Simulate PFOF bias: some venues get more market orders
    VENUE_WEIGHTS = {
        'XNAS': 0.25,
        'XNYS': 0.20,
        'BATS': 0.30,  # Higher weight - simulates PFOF preference
        'EDGX': 0.15,
        'ARCA': 0.10
    }
    
    def __init__(self, year: int, quarter: int, num_orders: int = 10000):
        self.year = year
        self.quarter = quarter
        self.num_orders = num_orders
        self.start_date, self.end_date = self._get_quarter_dates()
    
    def _get_quarter_dates(self):
        """Get start and end dates for the quarter."""
        quarter_months = {
            1: (1, 3),
            2: (4, 6),
            3: (7, 9),
            4: (10, 12)
        }
        
        start_month, end_month = quarter_months[self.quarter]
        start_date = datetime(self.year, start_month, 1)
        
        # Last day of end month
        if end_month == 12:
            end_date = datetime(self.year + 1, 1, 1) - timedelta(days=1)
        else:
            end_date = datetime(self.year, end_month + 1, 1) - timedelta(days=1)
        
        return start_date, end_date
    
    def _random_timestamp(self):
        """Generate random timestamp within quarter."""
        delta = self.end_date - self.start_date
        random_seconds = random.randint(0, int(delta.total_seconds()))
        return self.start_date + timedelta(seconds=random_seconds)
    
    def _select_venue(self, order_type: str) -> str:
        """Select venue with bias based on order type."""
        # Market orders have stronger PFOF bias toward BATS
        if order_type == 'MARKET':
            weights = {
                'XNAS': 0.15,
                'XNYS': 0.15,
                'BATS': 0.45,  # Strong PFOF preference
                'EDGX': 0.15,
                'ARCA': 0.10
            }
        else:
            # Limit orders more evenly distributed
            weights = self.VENUE_WEIGHTS
        
        venues = list(weights.keys())
        venue_weights = list(weights.values())
        return random.choices(venues, weights=venue_weights)[0]
    
    def generate(self) -> pd.DataFrame:
        """Generate synthetic order data."""
        print(f"Generating {self.num_orders} orders for Q{self.quarter} {self.year}...")
        
        orders = []
        
        for i in range(self.num_orders):
            order_received_ts = self._random_timestamp()
            routed_ts = order_received_ts + timedelta(milliseconds=random.randint(10, 500))
            
            # 80% non-directed, 20% directed
            directed_flag = random.random() < 0.2
            
            security_type = random.choice(self.SECURITY_TYPES)
            order_type = random.choice(self.ORDER_TYPES)
            
            # Select venue based on order type (simulates PFOF)
            venue = self._select_venue(order_type)
            
            order = {
                'order_id': f'ORD{i+1:08d}',
                'account_id': f'ACC{random.randint(1000, 9999)}',
                'symbol': fake.lexify(text='????', letters='ABCDEFGHIJKLMNOPQRSTUVWXYZ'),
                'security_type': security_type,
                'order_type': order_type,
                'directed_flag': directed_flag,
                'route_venue': venue,
                'order_received_ts': order_received_ts.isoformat(),
                'routed_ts': routed_ts.isoformat(),
                'qty': random.randint(1, 1000) * 100
            }
            
            orders.append(order)
        
        df = pd.DataFrame(orders)
        
        print(f"\nGenerated order statistics:")
        print(f"  Total orders: {len(df)}")
        print(f"  Non-directed: {len(df[df['directed_flag'] == False])} ({len(df[df['directed_flag'] == False])/len(df)*100:.1f}%)")
        print(f"  Directed: {len(df[df['directed_flag'] == True])} ({len(df[df['directed_flag'] == True])/len(df)*100:.1f}%)")
        print(f"\nVenue distribution (non-directed market orders):")
        
        non_directed_market = df[(df['directed_flag'] == False) & (df['order_type'] == 'MARKET')]
        venue_counts = non_directed_market['route_venue'].value_counts()
        for venue, count in venue_counts.items():
            pct = count / len(non_directed_market) * 100
            print(f"  {venue}: {count} ({pct:.1f}%)")
        
        return df


def main():
    parser = argparse.ArgumentParser(
        description='Generate synthetic order routing data'
    )
    parser.add_argument('--year', type=int, required=True, help='Year')
    parser.add_argument('--quarter', type=int, required=True, choices=[1, 2, 3, 4], 
                       help='Quarter (1-4)')
    parser.add_argument('--num-orders', type=int, default=10000, 
                       help='Number of orders to generate (default: 10000)')
    parser.add_argument('--output', default='data/sample_orders.csv', 
                       help='Output file path')
    parser.add_argument('--format', choices=['csv', 'parquet'], default='csv',
                       help='Output format (default: csv)')
    
    args = parser.parse_args()
    
    # Create output directory
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Generate data
    generator = SyntheticOrderGenerator(args.year, args.quarter, args.num_orders)
    df = generator.generate()
    
    # Save to file
    if args.format == 'csv':
        df.to_csv(args.output, index=False)
    else:
        df.to_parquet(args.output, index=False)
    
    print(f"\n✓ Saved to {args.output}")
    print(f"\nRun the report:")
    print(f"  make local-quarter YEAR={args.year} Q={args.quarter}")


if __name__ == '__main__':
    main()
