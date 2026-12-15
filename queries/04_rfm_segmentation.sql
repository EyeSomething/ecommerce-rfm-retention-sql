-- ============================================================
-- 04. RFM Customer Segmentation (Recency, Frequency, Monetary)
-- SQL Skills: Multi-step CTEs, NTILE(4) window functions, CASE segmentation
-- ============================================================

-- Reference date: 2025-12-31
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
        customer_id,
        recency_days,
        frequency_orders,
        monetary_net_spend,
        -- Higher R score = more recent purchase (smaller recency_days)
        NTILE(4) OVER (ORDER BY recency_days DESC) AS r_score,
        NTILE(4) OVER (ORDER BY frequency_orders ASC) AS f_score,
        NTILE(4) OVER (ORDER BY monetary_net_spend ASC) AS m_score
    FROM customer_rfm_raw
),
rfm_segmented AS (
    SELECT
        customer_id,
        recency_days,
        frequency_orders,
        monetary_net_spend,
        r_score,
        f_score,
        m_score,
        CASE
            WHEN r_score >= 3 AND f_score >= 3 AND m_score >= 3 THEN 'Champions'
            WHEN f_score >= 3 AND m_score >= 2 THEN 'Loyal Customers'
            WHEN r_score >= 3 AND f_score <= 2 THEN 'Promising / New'
            WHEN r_score <= 2 AND f_score >= 2 AND m_score >= 2 THEN 'At Risk'
            ELSE 'Hibernating'
        END AS rfm_segment
    FROM rfm_scores
)
SELECT
    rfm_segment,
    COUNT(customer_id) AS customers,
    ROUND(100.0 * COUNT(customer_id) / (SELECT COUNT(*) FROM rfm_segmented), 2) AS customer_share_pct,
    ROUND(AVG(recency_days), 1) AS avg_recency_days,
    ROUND(AVG(frequency_orders), 2) AS avg_orders,
    ROUND(AVG(monetary_net_spend), 2) AS avg_spend,
    ROUND(SUM(monetary_net_spend), 2) AS segment_net_revenue,
    ROUND(
        100.0 * SUM(monetary_net_spend) / (SELECT SUM(monetary_net_spend) FROM rfm_segmented),
        2
    ) AS revenue_share_pct
FROM rfm_segmented
GROUP BY rfm_segment
ORDER BY segment_net_revenue DESC;
