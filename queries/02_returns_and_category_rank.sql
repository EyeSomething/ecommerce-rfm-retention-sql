-- ============================================================
-- 02. Product Category Rankings & Return Rate Diagnostics
-- SQL Skills: Window function RANK() OVER (PARTITION BY ...), LEFT JOIN
-- ============================================================

-- 2.1 Return rate and refund impact by product category
SELECT
    p.category,
    COUNT(oi.order_item_id) AS items_ordered,
    COUNT(r.return_id) AS items_returned,
    ROUND(100.0 * COUNT(r.return_id) / COUNT(oi.order_item_id), 2) AS return_rate_pct,
    ROUND(SUM(oi.quantity * oi.unit_price), 2) AS gross_revenue,
    ROUND(COALESCE(SUM(r.refund_amount), 0), 2) AS total_refunds,
    ROUND(SUM(oi.quantity * oi.unit_price) - COALESCE(SUM(r.refund_amount), 0), 2) AS net_item_revenue
FROM orders o
INNER JOIN order_items oi ON o.order_id = oi.order_id
INNER JOIN products p ON oi.product_id = p.product_id
LEFT JOIN returns r ON oi.order_item_id = r.order_item_id
WHERE o.order_status = 'completed'
GROUP BY p.category
ORDER BY return_rate_pct DESC;

-- 2.2 Top 2 products per category by net revenue using RANK() window function
WITH product_sales AS (
    SELECT
        p.category,
        p.product_name,
        SUM(oi.quantity) AS units_sold,
        ROUND(
            SUM(oi.quantity * oi.unit_price) - COALESCE(SUM(r.refund_amount), 0),
            2
        ) AS net_revenue
    FROM orders o
    INNER JOIN order_items oi ON o.order_id = oi.order_id
    INNER JOIN products p ON oi.product_id = p.product_id
    LEFT JOIN returns r ON oi.order_item_id = r.order_item_id
    WHERE o.order_status = 'completed'
    GROUP BY p.category, p.product_id, p.product_name
),
ranked_products AS (
    SELECT
        category,
        product_name,
        units_sold,
        net_revenue,
        RANK() OVER (PARTITION BY category ORDER BY net_revenue DESC) AS category_rank
    FROM product_sales
)
SELECT
    category,
    category_rank,
    product_name,
    units_sold,
    net_revenue
FROM ranked_products
WHERE category_rank <= 2
ORDER BY category, category_rank;

-- 2.3 Return reason breakdown
SELECT
    return_reason,
    COUNT(return_id) AS return_count,
    ROUND(100.0 * COUNT(return_id) / (SELECT COUNT(*) FROM returns), 2) AS share_pct,
    ROUND(SUM(refund_amount), 2) AS total_refunded
FROM returns
GROUP BY return_reason
ORDER BY return_count DESC;
