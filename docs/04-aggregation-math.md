# Aggregation Math: Computing 606(a) Statistics

## Overview

This document explains the mathematical logic for computing SEC Rule 606(a) routing statistics. Understanding this logic is critical for implementing deterministic, reproducible reports.

## Input Data Schema

```python
{
  'order_id': str,           # Unique order identifier
  'account_id': str,         # Customer account
  'symbol': str,             # Security symbol
  'security_type': str,      # "NMS_STOCK" or "OPTION"
  'order_type': str,         # "MARKET" or "LIMIT"
  'directed_flag': bool,     # True if customer specified venue
  'route_venue': str,        # Venue code (e.g., "XNAS", "BATS")
  'order_received_ts': datetime,  # When order received
  'routed_ts': datetime,     # When order routed
  'qty': int                 # Order quantity
}
```

## Step 1: Filter Non-Directed Orders

**Rule**: Only include orders where `directed_flag == False`

```python
filtered = df[df['directed_flag'] == False]
```

**Rationale**: Rule 606(a) only applies to orders where the broker had routing discretion. Directed orders (where customer specified venue) are excluded.

**Example**:
```
Input: 10,000 orders
  - 8,000 non-directed (directed_flag == False)
  - 2,000 directed (directed_flag == True)

Output: 8,000 orders
```

## Step 2: Filter Security Types

**Rule**: Only include `security_type` in `["NMS_STOCK", "OPTION"]`

```python
filtered = filtered[filtered['security_type'].isin(['NMS_STOCK', 'OPTION'])]
```

**Rationale**: Rule 606(a) applies to NMS stocks and listed options. Other security types (e.g., OTC stocks, bonds) have different rules.

## Step 3: Derive Time Periods

**Rule**: Extract month and quarter from `order_received_ts`

```python
df['month'] = df['order_received_ts'].dt.to_period('M')  # "2024-01"
df['quarter'] = df['order_received_ts'].dt.quarter       # 1, 2, 3, or 4
df['year'] = df['order_received_ts'].dt.year             # 2024
```

**Rationale**: Reports must be broken down by month within the quarter.

## Step 4: Filter Target Quarter

**Rule**: Only include orders from the target year and quarter

```python
filtered = df[
    (df['year'] == target_year) &
    (df['quarter'] == target_quarter)
]
```

**Example**:
```
Target: Q1 2024 (January, February, March 2024)

Include:
  - 2024-01-15 ✓
  - 2024-02-20 ✓
  - 2024-03-31 ✓

Exclude:
  - 2023-12-31 ✗ (wrong year)
  - 2024-04-01 ✗ (wrong quarter)
```

## Step 5: Compute Aggregations

This is the core logic. For each combination of `(month, security_type)`, we compute venue statistics.

### 5.1: Group by Month and Security Type

```python
for (month, security_type), month_df in df.groupby(['month', 'security_type']):
    # Process this month/security_type combination
```

### 5.2: Compute Totals

For each month/security_type group:

```python
total_orders = len(month_df)
total_market = len(month_df[month_df['order_type'] == 'MARKET'])
total_limit = len(month_df[month_df['order_type'] == 'LIMIT'])
```

**Example**:
```
Month: 2024-01
Security Type: NMS_STOCK

total_orders = 50,000
total_market = 30,000 (60%)
total_limit = 20,000 (40%)
```

### 5.3: Group by Venue

Within each month/security_type, group by venue:

```python
for venue, venue_df in month_df.groupby('route_venue'):
    # Compute venue statistics
```

### 5.4: Compute Venue Counts

For each venue:

```python
venue_order_count = len(venue_df)
venue_market_count = len(venue_df[venue_df['order_type'] == 'MARKET'])
venue_limit_count = len(venue_df[venue_df['order_type'] == 'LIMIT'])
```

**Example**:
```
Venue: BATS

venue_order_count = 22,500
venue_market_count = 18,000
venue_limit_count = 4,500
```

### 5.5: Calculate Percentages

```python
pct_total = (venue_order_count / total_orders) * 100
pct_market = (venue_market_count / total_market) * 100
pct_limit = (venue_limit_count / total_limit) * 100
```

**Example**:
```
pct_total = (22,500 / 50,000) * 100 = 45.0%
pct_market = (18,000 / 30,000) * 100 = 60.0%
pct_limit = (4,500 / 20,000) * 100 = 22.5%
```

**Interpretation**: 
- BATS received 45% of all orders
- But 60% of market orders (disproportionately high)
- And only 22.5% of limit orders (disproportionately low)

This pattern suggests PFOF bias toward market orders.

## Complete Example

### Input Data

```
Month: 2024-01
Security Type: NMS_STOCK
Total Orders: 100,000 (non-directed)
  - Market: 60,000
  - Limit: 40,000

Venue Distribution:
  XNAS: 25,000 orders (15,000 market, 10,000 limit)
  BATS: 45,000 orders (30,000 market, 15,000 limit)
  EDGX: 30,000 orders (15,000 market, 15,000 limit)
```

### Calculations

**XNAS:**
```
pct_total = (25,000 / 100,000) * 100 = 25.0%
pct_market = (15,000 / 60,000) * 100 = 25.0%
pct_limit = (10,000 / 40,000) * 100 = 25.0%
```

**BATS:**
```
pct_total = (45,000 / 100,000) * 100 = 45.0%
pct_market = (30,000 / 60,000) * 100 = 50.0%
pct_limit = (15,000 / 40,000) * 100 = 37.5%
```

**EDGX:**
```
pct_total = (30,000 / 100,000) * 100 = 30.0%
pct_market = (15,000 / 60,000) * 100 = 25.0%
pct_limit = (15,000 / 40,000) * 100 = 37.5%
```

### Output Table

| Venue | % Total | % Market | % Limit | Interpretation |
|-------|---------|----------|---------|----------------|
| XNAS  | 25.0%   | 25.0%    | 25.0%   | Balanced routing |
| BATS  | 45.0%   | 50.0%    | 37.5%   | Market order bias (PFOF?) |
| EDGX  | 30.0%   | 25.0%    | 37.5%   | Limit order preference |

## Validation Checks

### Check 1: Percentages Sum to 100%

For each month/security_type:

```python
assert abs(sum(pct_total_values) - 100.0) < 0.01
```

If percentages don't sum to ~100%, there's a calculation error.

### Check 2: Counts Match

```python
assert sum(venue_order_counts) == total_orders
assert sum(venue_market_counts) == total_market
assert sum(venue_limit_counts) == total_limit
```

### Check 3: No Negative Values

```python
assert all(pct >= 0 for pct in percentages)
```

## Rounding

**Rule**: Round percentages to 2 decimal places for display

```python
pct_total = round(pct_total, 2)
pct_market = round(pct_market, 2)
pct_limit = round(pct_limit, 2)
```

**Rationale**: 
- Sufficient precision for disclosure
- Avoids false precision
- Matches industry practice

## Edge Cases

### Case 1: No Market Orders

If `total_market == 0`:

```python
pct_market = 0.0  # or "N/A"
```

### Case 2: No Limit Orders

If `total_limit == 0`:

```python
pct_limit = 0.0  # or "N/A"
```

### Case 3: Single Venue

If all orders go to one venue:

```python
pct_total = 100.0
pct_market = 100.0
pct_limit = 100.0
```

## Determinism

To ensure deterministic results:

1. **Sort data**: Always process in consistent order
2. **No randomness**: No random sampling or shuffling
3. **Fixed precision**: Always round to same decimal places
4. **Stable groupby**: Pandas groupby is deterministic if data is sorted

```python
# Ensure deterministic processing
df = df.sort_values(['month', 'security_type', 'route_venue', 'order_id'])
```

## Performance Optimization

For large datasets:

### Option 1: Pandas (Current Implementation)
```python
# Good for < 10M orders
df.groupby(['month', 'security_type', 'route_venue']).size()
```

### Option 2: SQL (Alternative)
```sql
SELECT 
  month,
  security_type,
  route_venue,
  COUNT(*) as venue_order_count,
  SUM(CASE WHEN order_type = 'MARKET' THEN 1 ELSE 0 END) as venue_market_count,
  SUM(CASE WHEN order_type = 'LIMIT' THEN 1 ELSE 0 END) as venue_limit_count
FROM orders
WHERE directed_flag = FALSE
  AND security_type IN ('NMS_STOCK', 'OPTION')
  AND year = 2024
  AND quarter = 1
GROUP BY month, security_type, route_venue
```

### Option 3: Spark (For Very Large Data)
```python
# Good for > 100M orders
spark_df.groupBy('month', 'security_type', 'route_venue').count()
```

## Testing Strategy

### Unit Tests

Test each calculation step:

```python
def test_percentage_calculation():
    assert calculate_percentage(25, 100) == 25.0
    assert calculate_percentage(1, 3) == 33.33
```

### Integration Tests

Test full pipeline with known data:

```python
def test_full_aggregation():
    input_data = create_test_orders()
    result = process_606a(input_data, year=2024, quarter=1)
    assert result['XNAS']['pct_total'] == 25.0
```

### Property-Based Tests

Test invariants:

```python
def test_percentages_sum_to_100(data):
    result = process_606a(data)
    for month in result:
        total = sum(venue['pct_total'] for venue in result[month])
        assert abs(total - 100.0) < 0.01
```

## Next Steps

- Deploy the system: [Deploy to AWS](05-deploy-aws.md)
- Run your first report: [Run Quarterly Report](06-run-quarterly-report.md)
