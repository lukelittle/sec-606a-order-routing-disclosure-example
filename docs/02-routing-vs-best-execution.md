# Routing vs Best Execution

## Two Different Concepts

It's critical to understand that **order routing disclosure** (Rule 606a) and **best execution** (FINRA 5310) serve different purposes:

| Aspect | Rule 606(a) | FINRA Rule 5310 |
|--------|-------------|-----------------|
| **Purpose** | Transparency & Disclosure | Performance Standard |
| **Question** | Where were orders routed? | Were orders executed well? |
| **Metric** | Routing percentages | Execution quality |
| **Frequency** | Quarterly disclosure | Continuous obligation |
| **Architecture** | Batch reporting | Real-time + periodic review |
| **Data** | Aggregated statistics | Order-by-order analysis |

## Rule 606(a): Routing Disclosure

### What It Measures
- **Where** orders were sent
- **How many** orders went to each venue
- **What types** of orders (market vs limit)
- **Whether** PFOF exists

### What It Does NOT Measure
- Execution price quality
- Speed of execution
- Fill rates
- Price improvement

### Example
"In January 2024, we routed 45% of market orders to BATS, which pays us for order flow."

This tells you **where** orders went, but not **how well** they were executed.

## FINRA Rule 5310: Best Execution

### What It Requires
Brokers must use "reasonable diligence" to seek the best execution for customer orders, considering:
- Price
- Speed
- Likelihood of execution
- Size of order
- Nature of the market

### What It Measures
- **Price improvement**: Did the customer get a better price than the NBBO?
- **Effective spread**: How much did execution cost relative to midpoint?
- **Fill rates**: What percentage of orders were filled?
- **Speed**: How quickly were orders executed?

### Example
"Orders routed to BATS achieved an average price improvement of $0.002 per share and filled 99.5% of the time within 100ms."

This tells you **how well** orders were executed.

## Why Both Matter

### Transparency Without Performance = Incomplete
If you only know **where** orders went, you can't assess if routing decisions were good for customers.

### Performance Without Transparency = Hidden Conflicts
If you only know execution quality, you can't identify potential conflicts of interest (like PFOF).

### Together They Provide Accountability
- 606(a): "We route 60% of orders to Venue X, which pays us"
- 5310: "Orders to Venue X achieved 0.5 cents price improvement"
- Combined: Customers can assess if PFOF arrangement benefits them

## Architectural Implications

### Rule 606(a) System (This Project)
```
Batch Processing Pipeline
┌─────────────────────────────────────┐
│  Quarterly Data                     │
│  ↓                                  │
│  Filter & Aggregate                 │
│  ↓                                  │
│  Generate Disclosure Report         │
│  ↓                                  │
│  Publish (S3, Website)              │
└─────────────────────────────────────┘

Characteristics:
• Scheduled (quarterly)
• Aggregated statistics
• Historical data
• Deterministic batch job
```

### Best Execution System (Different Architecture)
```
Real-Time + Periodic Analysis
┌─────────────────────────────────────┐
│  Order Flow (Real-Time)             │
│  ↓                                  │
│  Pre-Trade Analysis                 │
│  • Venue selection                  │
│  • Expected execution quality       │
│  ↓                                  │
│  Route Order                        │
│  ↓                                  │
│  Post-Trade Analysis                │
│  • Measure price improvement        │
│  • Compare to NBBO                  │
│  • Calculate effective spread       │
│  ↓                                  │
│  Periodic Review                    │
│  • Venue performance comparison     │
│  • Routing logic adjustment         │
└─────────────────────────────────────┘

Characteristics:
• Real-time streaming
• Order-level analysis
• Continuous monitoring
• Complex event processing
```

## Why 606(a) Uses Batch Processing

1. **Regulatory Timing**: Reports are due quarterly, not real-time
2. **Aggregated Data**: We're computing percentages over millions of orders
3. **Historical Analysis**: We're looking back at completed quarters
4. **Deterministic Results**: Batch processing ensures consistent calculations
5. **Cost Efficiency**: No need for expensive streaming infrastructure

## Why Best Execution Needs Streaming

1. **Real-Time Decisions**: Routing decisions happen in microseconds
2. **Order-Level Analysis**: Each order must be evaluated individually
3. **Continuous Monitoring**: Execution quality must be tracked constantly
4. **Adaptive Routing**: System must respond to changing market conditions
5. **Regulatory Obligation**: Best execution is a continuous duty, not quarterly

## Common Misconception

❌ **Wrong**: "If we disclose our routing (606a), we've met our best execution obligation (5310)"

✅ **Correct**: "606(a) disclosure and 5310 best execution are separate obligations. Disclosure doesn't prove quality."

## Payment for Order Flow (PFOF)

### What Is It?
Market makers pay brokers for the right to execute customer orders.

### Why It Matters for 606(a)
- Creates potential conflict of interest
- Broker may route to highest-paying venue, not best-executing venue
- 606(a) requires disclosure of PFOF arrangements

### Why It Matters for 5310
- Broker must still achieve best execution despite PFOF
- PFOF is allowed IF execution quality is maintained
- Regular review required to ensure PFOF doesn't harm customers

### Example Scenario
```
Venue A: Pays $0.001 per share PFOF, achieves $0.002 price improvement
Venue B: Pays $0.000 per share PFOF, achieves $0.003 price improvement

606(a) Disclosure: "We route 70% to Venue A, which pays PFOF"
5310 Analysis: "Venue B provides better execution; routing to Venue A 
                may violate best execution unless other factors justify it"
```

## Data Flow Comparison

### 606(a) Data Flow (This Project)
```
Orders → Filter (non-directed) → Group by (month, venue, type) 
      → Calculate percentages → Generate report → Publish quarterly
```

### 5310 Data Flow (Different System)
```
Order → Pre-trade analysis → Route to venue → Execution 
      → Post-trade analysis → Store metrics → Periodic review 
      → Adjust routing logic
```

## References

1. **SEC Rule 606**: [17 CFR 242.606](https://www.law.cornell.edu/cfr/text/17/242.606)
2. **FINRA Rule 5310**: [Best Execution and Interpositioning](https://www.finra.org/rules-guidance/rulebooks/finra-rules/5310)
3. **SEC Best Execution Guidance**: [Release No. 34-51808](https://www.sec.gov/rules/interp/34-51808.htm)

## Key Takeaways

1. **606(a) = Transparency**: Shows where orders went
2. **5310 = Performance**: Shows how well orders executed
3. **Different architectures**: Batch vs streaming
4. **Complementary**: Both needed for full accountability
5. **This project**: Focuses on 606(a) batch disclosure only

## Next Steps

- Learn the technical architecture: [Batch Architecture Design](03-batch-architecture-design.md)
- Understand the math: [Aggregation Math](04-aggregation-math.md)
