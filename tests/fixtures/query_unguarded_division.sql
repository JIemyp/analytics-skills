SELECT month, (revenue - prev_revenue) / prev_revenue * 100 AS growth_pct FROM growth;
