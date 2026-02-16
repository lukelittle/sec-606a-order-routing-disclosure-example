# What is SEC Rule 606(a)?

## Regulatory Background

SEC Rule 606(a) is part of Regulation NMS (National Market System) and requires broker-dealers to make publicly available quarterly reports that describe their order routing practices for non-directed customer orders.

## Legal Citation

**17 CFR § 242.606** - Disclosure of order routing information

Full text: [Cornell Legal Information Institute](https://www.law.cornell.edu/cfr/text/17/242.606)

## What Must Be Disclosed?

Broker-dealers must disclose, for each calendar month within the quarter:

### 1. Venue Information
- The identity of each venue to which customer orders were routed
- Separate disclosure for:
  - NMS stocks (exchange-listed equities)
  - Listed options

### 2. Order Statistics
For each venue, the broker must disclose:
- **Percentage of total non-directed orders** routed to that venue
- **Percentage of market orders** routed to that venue
- **Percentage of limit orders** routed to that venue

### 3. Material Relationships
- Whether the broker receives payment for order flow (PFOF)
- Other material routing incentives or arrangements
- Nature of any relationship with the venue

## Key Definitions

### Non-Directed Orders
Orders where the customer has **not** specified a particular venue for execution. These are orders where the broker has discretion over routing decisions.

### Directed Orders
Orders where the customer **has** specified a venue. These are excluded from 606(a) reporting because the broker had no routing discretion.

### NMS Stock
Securities listed on a national securities exchange (e.g., NYSE, NASDAQ). Includes most common stocks.

### Listed Options
Standardized options contracts traded on registered options exchanges.

## Why Does This Rule Exist?

### Transparency
Rule 606(a) provides transparency into how brokers route customer orders, allowing:
- Customers to understand where their orders are sent
- Regulators to monitor routing practices
- Market participants to assess potential conflicts of interest

### Conflict of Interest Disclosure
Payment for order flow (PFOF) creates potential conflicts:
- Brokers may be incentivized to route to venues that pay them
- This may not always align with best execution for customers
- 606(a) disclosure helps customers evaluate these conflicts

### Market Structure Oversight
Regulators use 606(a) data to:
- Monitor market fragmentation
- Assess competition among venues
- Identify potential market structure issues

## Relationship to Best Execution

Rule 606(a) is **disclosure-focused**, not a performance standard.

- **Rule 606(a)**: Discloses **where** orders were routed
- **FINRA Rule 5310 (Best Execution)**: Requires brokers to seek the **best** execution for customer orders

These rules are complementary:
- 606(a) provides transparency
- 5310 sets performance standards
- Together, they help ensure fair treatment of customer orders

See [Routing vs Best Execution](02-routing-vs-best-execution.md) for detailed comparison.

## Reporting Timeline

- **Frequency**: Quarterly
- **Deadline**: Reports must be made publicly available no later than one month after the end of the quarter
- **Retention**: Reports must be retained for three years

Example timeline:
- Q1 (Jan-Mar): Report due by April 30
- Q2 (Apr-Jun): Report due by July 31
- Q3 (Jul-Sep): Report due by October 31
- Q4 (Oct-Dec): Report due by January 31

## Public Availability

Reports must be:
- Made publicly available (typically on broker's website)
- Easily accessible to customers
- Retained for regulatory examination

## Example Disclosure

Here's a simplified example of what 606(a) disclosure looks like:

**Month: January 2024**  
**Security Type: NMS Stocks**

| Venue | % of Total Orders | % of Market Orders | % of Limit Orders | PFOF? |
|-------|-------------------|--------------------|--------------------|-------|
| XNAS  | 25.0%            | 20.0%              | 28.0%             | No    |
| BATS  | 45.0%            | 55.0%              | 38.0%             | Yes   |
| EDGX  | 30.0%            | 25.0%              | 34.0%             | Yes   |

This shows that BATS receives a disproportionate share of market orders (55% vs 45% overall), which may indicate PFOF influence.

## Simplified Implementation

This educational project implements a **simplified** version of 606(a):

**Included:**
- Monthly breakdown within quarter
- Venue routing percentages
- Security type separation (stocks vs options)
- Order type breakdown (market vs limit)

**Simplified/Excluded:**
- Detailed PFOF disclosure (we just note it exists)
- Venue-specific execution quality metrics
- Detailed relationship descriptions
- Customer-specific routing options

## References

1. **SEC Rule 606**: [17 CFR 242.606](https://www.law.cornell.edu/cfr/text/17/242.606)
2. **SEC Adopting Release**: [Release No. 34-43590](https://www.sec.gov/rules/final/34-43590.htm)
3. **FINRA Best Execution**: [FINRA Rule 5310](https://www.finra.org/rules-guidance/rulebooks/finra-rules/5310)
4. **SEC Order Routing Disclosure**: [SEC.gov Overview](https://www.sec.gov/rules/final/34-43590.htm)

## Next Steps

- Understand the difference between routing disclosure and execution quality: [Routing vs Best Execution](02-routing-vs-best-execution.md)
- Learn how we implement the aggregation logic: [Aggregation Math](04-aggregation-math.md)
