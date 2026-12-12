SELECT month, (revenue - prev_revenue) / NULLIF(prev_revenue, 0) * 100 AS growth_pct FROM growth ORDER BY month LIMIT 100;
