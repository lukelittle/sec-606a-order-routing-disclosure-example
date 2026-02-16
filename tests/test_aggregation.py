"""
Unit tests for SEC Rule 606(a) aggregation logic.
"""

import pandas as pd
import pytest
from datetime import datetime, timedelta
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from batch.job import Rule606aProcessor


@pytest.fixture
def sample_orders():
    """Generate sample order data for testing."""
    orders = []
    base_date = datetime(2024, 1, 1)
    
    # Generate 100 orders across Q1 2024
    for i in range(100):
        day_offset = (i % 90)  # Spread across 90 days (Q1)
        order_date = base_date + timedelta(days=day_offset)
        
        orders.append({
            'order_id': f'ORD{i:05d}',
            'account_id': f'ACC{i % 10}',
            'symbol': 'AAPL',
            'security_type': 'NMS_STOCK' if i % 2 == 0 else 'OPTION',
            'order_type': 'MARKET' if i % 3 == 0 else 'LIMIT',
            'directed_flag': False if i % 5 != 0 else True,  # 80% non-directed
            'route_venue': ['XNAS', 'BATS', 'EDGX'][i % 3],
            'order_received_ts': order_date.isoformat(),
            'routed_ts': (order_date + timedelta(milliseconds=100)).isoformat(),
            'qty': 100
        })
    
    return pd.DataFrame(orders)


def test_filter_non_directed_orders(sample_orders):
    """Test filtering of non-directed orders."""
    processor = Rule606aProcessor(2024, 1)
    filtered = processor.filter_non_directed_orders(sample_orders)
    
    # Should filter out directed orders (20% of total)
    assert len(filtered) == 80  # 80% of 100
    assert all(filtered['directed_flag'] == False)


def test_derive_time_periods(sample_orders):
    """Test derivation of month and quarter from timestamps."""
    processor = Rule606aProcessor(2024, 1)
    df = processor.derive_time_periods(sample_orders)
    
    assert 'month' in df.columns
    assert 'derived_quarter' in df.columns
    assert 'derived_year' in df.columns
    
    # All orders should be in 2024
    assert all(df['derived_year'] == 2024)
    
    # Orders should be in Q1 (months 1, 2, 3)
    assert all(df['derived_quarter'] == 1)


def test_filter_quarter(sample_orders):
    """Test filtering for specific quarter."""
    processor = Rule606aProcessor(2024, 1)
    df = processor.derive_time_periods(sample_orders)
    filtered = processor.filter_quarter(df)
    
    # All orders should be in Q1 2024
    assert len(filtered) == 100
    assert all(filtered['derived_year'] == 2024)
    assert all(filtered['derived_quarter'] == 1)


def test_compute_aggregations(sample_orders):
    """Test aggregation logic."""
    processor = Rule606aProcessor(2024, 1)
    
    # Prepare data
    df = processor.filter_non_directed_orders(sample_orders)
    df = processor.derive_time_periods(df)
    df = processor.filter_quarter(df)
    
    # Compute aggregations
    agg_df = processor.compute_aggregations(df)
    
    # Should have rows for each month/security_type/venue combination
    assert len(agg_df) > 0
    
    # Check required columns
    required_cols = ['month', 'security_type', 'venue', 'venue_order_count',
                     'pct_total', 'pct_market', 'pct_limit']
    for col in required_cols:
        assert col in agg_df.columns
    
    # Percentages should be between 0 and 100
    assert all(agg_df['pct_total'] >= 0)
    assert all(agg_df['pct_total'] <= 100)
    assert all(agg_df['pct_market'] >= 0)
    assert all(agg_df['pct_market'] <= 100)
    assert all(agg_df['pct_limit'] >= 0)
    assert all(agg_df['pct_limit'] <= 100)


def test_percentages_sum_to_100(sample_orders):
    """Test that percentages sum to approximately 100% for each month/security_type."""
    processor = Rule606aProcessor(2024, 1)
    
    # Prepare data
    df = processor.filter_non_directed_orders(sample_orders)
    df = processor.derive_time_periods(df)
    df = processor.filter_quarter(df)
    
    # Compute aggregations
    agg_df = processor.compute_aggregations(df)
    
    # Check that percentages sum to ~100% for each month/security_type
    for (month, sec_type), group in agg_df.groupby(['month', 'security_type']):
        total_pct = group['pct_total'].sum()
        assert abs(total_pct - 100.0) < 0.1, f"Percentages for {month} {sec_type} sum to {total_pct}"


def test_reproducibility(sample_orders):
    """Test that running twice produces identical results."""
    processor1 = Rule606aProcessor(2024, 1, run_id='test_run_1')
    processor2 = Rule606aProcessor(2024, 1, run_id='test_run_2')
    
    # Process same data twice
    df1 = processor1.filter_non_directed_orders(sample_orders.copy())
    df1 = processor1.derive_time_periods(df1)
    df1 = processor1.filter_quarter(df1)
    agg1 = processor1.compute_aggregations(df1)
    
    df2 = processor2.filter_non_directed_orders(sample_orders.copy())
    df2 = processor2.derive_time_periods(df2)
    df2 = processor2.filter_quarter(df2)
    agg2 = processor2.compute_aggregations(df2)
    
    # Results should be identical (except run_id)
    pd.testing.assert_frame_equal(
        agg1[['month', 'security_type', 'venue', 'pct_total', 'pct_market', 'pct_limit']],
        agg2[['month', 'security_type', 'venue', 'pct_total', 'pct_market', 'pct_limit']]
    )


def test_empty_quarter():
    """Test handling of quarter with no data."""
    processor = Rule606aProcessor(2024, 2)  # Q2
    
    # Create Q1 data only
    orders = pd.DataFrame([{
        'order_id': 'ORD00001',
        'account_id': 'ACC001',
        'symbol': 'AAPL',
        'security_type': 'NMS_STOCK',
        'order_type': 'MARKET',
        'directed_flag': False,
        'route_venue': 'XNAS',
        'order_received_ts': '2024-01-15T10:00:00',
        'routed_ts': '2024-01-15T10:00:00.100',
        'qty': 100
    }])
    
    df = processor.filter_non_directed_orders(orders)
    df = processor.derive_time_periods(df)
    df = processor.filter_quarter(df)
    
    # Should have no data for Q2
    assert len(df) == 0


def test_venue_distribution():
    """Test that venue distribution is calculated correctly."""
    # Create controlled dataset
    orders = []
    base_date = datetime(2024, 1, 1)
    
    # 60 orders to BATS, 40 to XNAS (all non-directed, NMS_STOCK, MARKET)
    for i in range(100):
        venue = 'BATS' if i < 60 else 'XNAS'
        orders.append({
            'order_id': f'ORD{i:05d}',
            'account_id': 'ACC001',
            'symbol': 'AAPL',
            'security_type': 'NMS_STOCK',
            'order_type': 'MARKET',
            'directed_flag': False,
            'route_venue': venue,
            'order_received_ts': base_date.isoformat(),
            'routed_ts': base_date.isoformat(),
            'qty': 100
        })
    
    df = pd.DataFrame(orders)
    processor = Rule606aProcessor(2024, 1)
    
    df = processor.filter_non_directed_orders(df)
    df = processor.derive_time_periods(df)
    df = processor.filter_quarter(df)
    agg_df = processor.compute_aggregations(df)
    
    # Check BATS percentage
    bats_row = agg_df[agg_df['venue'] == 'BATS'].iloc[0]
    assert bats_row['pct_total'] == 60.0
    
    # Check XNAS percentage
    xnas_row = agg_df[agg_df['venue'] == 'XNAS'].iloc[0]
    assert xnas_row['pct_total'] == 40.0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
