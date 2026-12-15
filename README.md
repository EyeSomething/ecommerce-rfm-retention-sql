# E-Commerce Customer Retention, Returns & RFM Segmentation (SQL Case Study)

**Level:** Intermediate SQL  
**Tools:** SQLite (ANSI SQL), Python (data build & runner)  
**Dataset:** 1,800 customers, 3,500+ orders, 5,724 completed line items, and 564 returns for **Northwind Goods** (2025)

---

## Executive Summary

**Northwind Goods** generated **\$464,626.00 in net item revenue** across **1,762 active purchasing customers** in 2025. While **Apparel** leads gross revenue (**\$176,129.00**), a **19.29% return rate** (driven primarily by **Wrong Size**, accounting for **36.35%** of all returns and **\$22,265.00** in refunds) causes **Electronics** (**\$143,124.00**) to surpass Apparel (**\$142,681.00**) in net revenue.

Using SQL `NTILE(4)` RFM segmentation, **Champions (30.70% of customers)** generate **55.58% of net revenue (\$258,253.00)** with an average spend of **\$477.36**. Meanwhile, repeat buyers place their second order an average of **54.1 days** after their first purchase — providing a precise window for post-purchase retention campaigns.

---

## Database Schema (ERD)

```mermaid
erDiagram
    customers ||--o{ orders : "places"
    orders ||--o{ order_items : "includes"
    products ||--o{ order_items : "sold_in"
    order_items ||--o| returns : "may_have"

    customers {
        int customer_id PK
        date signup_date
        text region
        text acquisition_channel
    }
    products {
        int product_id PK
        text product_name
        text category
        real unit_price
        real unit_cost
    }
    orders {
        int order_id PK
        int customer_id FK
        date order_date
        real discount_amount
        real shipping_cost
        text order_status
    }
    order_items {
        int order_item_id PK
        int order_id FK
        int product_id FK
        int quantity
        real unit_price
    }
    returns {
        int return_id PK
        int order_item_id FK
        date return_date
        text return_reason
        real refund_amount
    }
```

---

## SQL Skills Demonstrated

- **Window functions:**
  - `LAG()` for Month-over-Month (MoM) revenue growth and inter-order gap calculations
  - `SUM(...) OVER (ORDER BY ...)` for cumulative Year-to-Date (YTD) net revenue
  - `RANK() OVER (PARTITION BY category ORDER BY net_revenue DESC)` for top products per category
  - `ROW_NUMBER()` to sequence customer orders (1st vs. 2nd purchase timing)
  - `NTILE(4)` for Recency, Frequency, and Monetary (RFM) quartile scoring
- **Multi-step CTE pipelines** combining gross sales, discounts, and `LEFT JOIN`ed returns into accurate net revenue

---

## Key Findings

### 1. RFM Customer Segmentation
![RFM Revenue by Segment](visuals/rfm_revenue_by_segment.svg)

| RFM Segment | Customers | Share of Customers | Avg Recency (Days) | Avg Orders | Avg Spend | Net Revenue | Revenue Share |
|---|---:|---:|---:|---:|---:|---:|---:|
| Champions | 541 | 30.70% | 36.4 | 3.43 | \$477.36 | **\$258,253.00** | **55.58%** |
| Loyal Customers | 335 | 19.01% | 175.8 | 2.46 | \$289.01 | \$96,817.00 | 20.84% |
| At Risk | 305 | 17.31% | 248.3 | 1.05 | \$188.35 | \$57,446.00 | 12.36% |
| Promising / New | 263 | 14.93% | 82.1 | 1.10 | \$118.63 | \$31,201.00 | 6.72% |
| Hibernating | 318 | 18.05% | 246.7 | 1.05 | \$65.75 | \$20,909.00 | 4.50% |

### 2. Return Rates Erode Apparel Margins
![Return Rate by Category](visuals/return_rate_by_category.svg)

| Category | Items Ordered | Returned | Return Rate | Gross Revenue | Refunds | Net Item Revenue |
|---|---:|---:|---:|---:|---:|---:|
| Apparel | 1,555 | 300 | **19.29%** | \$176,129.00 | \$33,448.00 | \$142,681.00 |
| Electronics | 1,505 | 128 | 8.50% | \$156,514.00 | \$13,390.00 | **\$143,124.00** |
| Home Goods | 1,544 | 82 | 5.31% | \$113,721.00 | \$6,496.00 | \$107,225.00 |
| Accessories | 1,120 | 54 | 4.82% | \$75,068.00 | \$3,472.00 | \$71,596.00 |

### 3. Repeat Buyer Economics
- **VIPs (4+ orders)** represent just **12.20%** of buyers (215 customers) yet contribute **30.16% of net revenue (\$140,144.00)** with an average LTV of **\$651.83** — **5.2x** the LTV of one-time buyers (**\$125.12**).
- Among the **926 repeat buyers**, the average gap between Order #1 and Order #2 is **54.1 days**.

---

## Featured SQL Query

```sql
-- RFM scoring using NTILE(4) window functions
WITH customer_rfm_raw AS (
    SELECT
        o.customer_id,
        CAST(JULIANDAY('2025-12-31') - JULIANDAY(MAX(o.order_date)) AS INTEGER) AS recency_days,
        COUNT(DISTINCT o.order_id) AS frequency_orders,
        ROUND(
            SUM(oi.quantity * oi.unit_price) - COALESCE(SUM(r.refund_amount), 0),
            2
        ) AS monetary_net_spend
    FROM orders o
    INNER JOIN order_items oi ON o.order_id = oi.order_id
    LEFT JOIN returns r ON oi.order_item_id = r.order_item_id
    WHERE o.order_status = 'completed'
    GROUP BY o.customer_id
),
rfm_scores AS (
    SELECT
        *,
        NTILE(4) OVER (ORDER BY recency_days DESC) AS r_score,
        NTILE(4) OVER (ORDER BY frequency_orders ASC) AS f_score,
        NTILE(4) OVER (ORDER BY monetary_net_spend ASC) AS m_score
    FROM customer_rfm_raw
)
SELECT * FROM rfm_scores LIMIT 10;
```

---

## Business Recommendations

1. **Fix Apparel Sizing Guidance:** "Wrong Size" causes **36.35% of all returns (\$22,265.00 refunded)**. Adding interactive fit guides and customer height/weight reviews to Apparel PDPs could recover **\$8,000–\$11,000/year** in net revenue if Apparel returns drop by one-third.
2. **Automate a Day-45 Second-Purchase Email Flow:** Because repeat buyers convert to Order #2 at **54.1 days** on average, sending a targeted cross-sell offer at Day 40–45 to one-time buyers ("Promising / New") maximizes repeat conversion.
3. **Launch a Win-Back Campaign for 305 "At Risk" Customers:** These customers averaged **\$188.35** in past spend but haven't ordered in ~248 days. A time-limited 15% credit can reactivate high-value buyers cheaper than paid acquisition.

---

## Repository Structure

```text
ecommerce-rfm-retention-sql/
├── schema.sql
├── data/
│   ├── ecommerce.db
│   └── csv/
├── queries/
│   ├── 01_monthly_revenue_and_growth.sql
│   ├── 02_returns_and_category_rank.sql
│   ├── 03_repeat_buyers_and_ltv.sql
│   └── 04_rfm_segmentation.sql
├── results/
├── visuals/
└── scripts/
    └── build_and_run.py
```

## How to Run Locally

```bash
python scripts/build_and_run.py
```
