/*
# Analytics queries on the Gold layer

- Six read-only reports over `gold.fact_sales`, `gold.dim_customers` and `gold.dim_products`.
- They answer: how sales move month to month, which categories and countries earn the most, who the best customers are, and how well orders ship.
- Run it after `06_ddl_gold.sql`. Each query stands alone, so run them one at a time.
*/

USE datawarehouse;
GO

-- 1. Monthly revenue, change against the previous month, and the running total
WITH monthly AS (
    SELECT
        DATEFROMPARTS(YEAR(order_date), MONTH(order_date), 1) AS month_start,
        SUM(sales_amount)                                     AS revenue,
        COUNT(DISTINCT order_number)                          AS orders
    FROM gold.fact_sales
    WHERE order_date IS NOT NULL
    GROUP BY DATEFROMPARTS(YEAR(order_date), MONTH(order_date), 1)
)
SELECT
    month_start,
    revenue,
    orders,
    revenue - LAG(revenue) OVER (ORDER BY month_start) AS change_vs_prev_month,
    SUM(revenue) OVER (ORDER BY month_start)           AS running_revenue
FROM monthly
ORDER BY month_start;

-- 2. Revenue by category and subcategory, with each one's share of the total
SELECT
    p.category,
    p.subcategory,
    SUM(f.sales_amount) AS revenue,
    CAST(100.0 * SUM(f.sales_amount) / SUM(SUM(f.sales_amount)) OVER () AS DECIMAL(5, 2)) AS pct_of_total
FROM gold.fact_sales f
JOIN gold.dim_products p
    ON f.product_key = p.product_key
GROUP BY p.category, p.subcategory
ORDER BY revenue DESC;

-- 3. Revenue and customers by country
SELECT
    c.country,
    COUNT(DISTINCT c.customer_key) AS customers,
    SUM(f.sales_amount)            AS revenue,
    CAST(1.0 * SUM(f.sales_amount) / COUNT(DISTINCT c.customer_key) AS DECIMAL(12, 2)) AS revenue_per_customer
FROM gold.fact_sales f
JOIN gold.dim_customers c
    ON f.customer_key = c.customer_key
GROUP BY c.country
ORDER BY revenue DESC;

-- 4. The ten customers who spent the most
SELECT TOP 10
    c.customer_key,
    CONCAT(c.first_name, ' ', c.last_name) AS customer_name,
    c.country,
    COUNT(DISTINCT f.order_number)   AS orders,
    SUM(f.sales_amount)              AS total_spent
FROM gold.fact_sales f
JOIN gold.dim_customers c
    ON f.customer_key = c.customer_key
GROUP BY c.customer_key, c.first_name, c.last_name, c.country
ORDER BY total_spent DESC, c.customer_key;

-- 5. Customers split into four spending groups (1 = highest spenders), with the revenue each group brings
WITH customer_spend AS (
    SELECT
        customer_key,
        SUM(sales_amount) AS total_spent
    FROM gold.fact_sales
    WHERE customer_key IS NOT NULL
    GROUP BY customer_key
),
grouped AS (
    SELECT
        customer_key,
        total_spent,
        NTILE(4) OVER (ORDER BY total_spent DESC) AS spend_group
    FROM customer_spend
)
SELECT
    spend_group,
    COUNT(*)         AS customers,
    SUM(total_spent) AS revenue,
    MIN(total_spent) AS smallest_spend,
    MAX(total_spent) AS largest_spend
FROM grouped
GROUP BY spend_group
ORDER BY spend_group;

-- 6. Shipping performance by year: average days from order to shipment, and the share shipped after the due date
SELECT
    YEAR(order_date)                                        AS order_year,
    COUNT(*)                                                AS shipped_orders,
    AVG(CAST(DATEDIFF(DAY, order_date, shipping_date) AS DECIMAL(10, 2))) AS avg_days_to_ship,
    CAST(100.0 * SUM(CASE WHEN shipping_date > due_date THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5, 2)) AS pct_shipped_late
FROM gold.fact_sales
WHERE order_date IS NOT NULL
  AND shipping_date IS NOT NULL
GROUP BY YEAR(order_date)
ORDER BY order_year;
