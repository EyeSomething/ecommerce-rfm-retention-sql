-- ============================================================
-- 03. Customer Repeat Purchase & Lifetime Value (LTV)
-- SQL Skills: CTEs, Conditional Aggregation, Order Sequencing
-- ============================================================

-- 3.1 One-time vs. Repeat buyer breakdown
WITH customer_orders AS (
    SELECT
        o.customer_id,
        COUNT(DISTINCT o.order_id) AS order_count,
        ROUND(
            SUM(oi.quantity * oi.unit_price) - COALESCE(SUM(r.refund_amount), 0),
            2
        ) AS customer_net_spend
    FROM orders o
    INNER JOIN order_items oi ON o.order_id = oi.order_id
    LEFT JOIN returns r ON oi.order_item_id = r.order_item_id
    WHERE o.order_status = 'completed'
    GROUP BY o.customer_id
)
SELECT
    CASE
        WHEN order_count = 1 THEN '1 Order (One-Time)'
        WHEN order_count BETWEEN 2 AND 3 THEN '2-3 Orders (Repeat)'
        ELSE '4+ Orders (VIP)'
    END AS buyer_tier,
    COUNT(customer_id) AS customers,
    ROUND(100.0 * COUNT(customer_id) / (SELECT COUNT(*) FROM customer_orders), 2) AS customer_share_pct,
    ROUND(SUM(customer_net_spend), 2) AS total_net_revenue,
    ROUND(
        100.0 * SUM(customer_net_spend) / (SELECT SUM(customer_net_spend) FROM customer_orders),
        2
    ) AS revenue_share_pct,
    ROUND(AVG(customer_net_spend), 2) AS avg_ltv
FROM customer_orders
GROUP BY buyer_tier
ORDER BY avg_ltv DESC;

-- 3.2 Average days between 1st and 2nd order using ROW_NUMBER() and LAG()
WITH sequenced_orders AS (
    SELECT
        customer_id,
        order_date,
        ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date, order_id) AS order_seq,
        LAG(order_date) OVER (PARTITION BY customer_id ORDER BY order_date, order_id) AS prev_order_date
    FROM orders
    WHERE order_status = 'completed'
)
SELECT
    COUNT(*) AS second_order_customers,
    ROUND(AVG(JULIANDAY(order_date) - JULIANDAY(prev_order_date)), 1) AS avg_days_to_second_order,
    MIN(CAST(JULIANDAY(order_date) - JULIANDAY(prev_order_date) AS INTEGER)) AS min_days,
    MAX(CAST(JULIANDAY(order_date) - JULIANDAY(prev_order_date) AS INTEGER)) AS max_days
FROM sequenced_orders
WHERE order_seq = 2;
