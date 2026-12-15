-- ============================================================
-- 01. Monthly Net Revenue, MoM Growth & Cumulative YTD
-- SQL Skills: Multi-step CTEs, LAG(), Running Total SUM() OVER()
-- ============================================================

-- 1.1 Monthly gross revenue, refunds, net revenue, MoM growth %, and YTD cumulative revenue
WITH monthly_orders AS (
    SELECT
        STRFTIME('%Y-%m', o.order_date) AS order_month,
        COUNT(DISTINCT o.order_id) AS completed_orders,
        COUNT(DISTINCT o.customer_id) AS active_customers,
        SUM(oi.quantity * oi.unit_price) AS gross_revenue,
        COALESCE(SUM(r.refund_amount), 0) AS total_refunds
    FROM orders o
    INNER JOIN order_items oi ON o.order_id = oi.order_id
    LEFT JOIN returns r ON oi.order_item_id = r.order_item_id
    WHERE o.order_status = 'completed'
    GROUP BY order_month
),
monthly_discounts AS (
    SELECT
        STRFTIME('%Y-%m', order_date) AS order_month,
        SUM(discount_amount) AS total_discounts
    FROM orders
    WHERE order_status = 'completed'
    GROUP BY order_month
),
monthly_net AS (
    SELECT
        mo.order_month,
        mo.completed_orders,
        mo.active_customers,
        ROUND(mo.gross_revenue, 2) AS gross_revenue,
        ROUND(md.total_discounts, 2) AS total_discounts,
        ROUND(mo.total_refunds, 2) AS total_refunds,
        ROUND(mo.gross_revenue - md.total_discounts - mo.total_refunds, 2) AS net_revenue
    FROM monthly_orders mo
    INNER JOIN monthly_discounts md ON mo.order_month = md.order_month
)
SELECT
    order_month,
    completed_orders,
    active_customers,
    gross_revenue,
    total_refunds,
    net_revenue,
    ROUND(
        100.0 * (net_revenue - LAG(net_revenue) OVER (ORDER BY order_month))
        / NULLIF(LAG(net_revenue) OVER (ORDER BY order_month), 0),
        2
    ) AS mom_growth_pct,
    ROUND(
        SUM(net_revenue) OVER (ORDER BY order_month),
        2
    ) AS ytd_cumulative_net_revenue
FROM monthly_net
ORDER BY order_month;
