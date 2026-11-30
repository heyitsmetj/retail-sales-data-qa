-- ============================================================================
-- data_quality_checks.sql
-- ============================================================================
-- Plain-English SQL validation queries to compare source_sales vs target_sales
-- and catch common ETL / data-loading defects.
--
-- Note: The "-- CHECK:" lines below act as labels so run_qa_checks.py can read
-- and execute each query directly from this file.
-- ============================================================================


-- CHECK: row_count_comparison | Row Count & Distinct Order ID Comparison
-- Goal: Compare total rows AND unique Order IDs between source and target.
-- Why both? If 2 rows are dropped and 2 rows are duplicated, total row counts
-- still match (50 vs 50), so checking DISTINCT order_id exposes the hidden gap.
SELECT
    (SELECT COUNT(*) FROM source_sales) AS source_total_rows,
    (SELECT COUNT(*) FROM target_sales) AS target_total_rows,
    (SELECT COUNT(DISTINCT order_id) FROM source_sales) AS source_distinct_orders,
    (SELECT COUNT(DISTINCT order_id) FROM target_sales) AS target_distinct_orders;


-- CHECK: missing_customer_names | Missing Value Check (NULL Customer Name)
-- Goal: Find any target rows where customer_name is missing (NULL).
SELECT
    order_id,
    order_date,
    region,
    product,
    customer_name
FROM target_sales
WHERE customer_name IS NULL;


-- CHECK: duplicate_order_ids | Duplicate Order ID Check
-- Goal: Every order_id should appear only once. Group by order_id and flag
-- any ID whose count is greater than 1.
SELECT
    order_id,
    COUNT(*) AS duplicate_count
FROM target_sales
GROUP BY order_id
HAVING COUNT(*) > 1
ORDER BY order_id;


-- CHECK: invalid_price_or_quantity | Invalid Value Check (Negative or Zero Price / Quantity)
-- Goal: Retail sales should never have a negative or zero unit_price or quantity.
SELECT
    order_id,
    product,
    quantity,
    unit_price,
    total_amount
FROM target_sales
WHERE unit_price <= 0
   OR quantity <= 0;


-- CHECK: invalid_date_format | Invalid Date Format Check (Expected YYYY-MM-DD)
-- Goal: Catch dates that do not follow the standard YYYY-MM-DD format
-- or are not real calendar dates.
SELECT
    order_id,
    order_date,
    customer_name
FROM target_sales
WHERE order_date IS NULL
   OR order_date NOT GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'
   OR date(order_date) IS NULL;


-- CHECK: missing_target_records | Missing Records Check (Present in Source, Missing in Target)
-- Goal: Use a LEFT JOIN from source_sales to target_sales. Any source order
-- that has no matching row in target_sales will have target.order_id IS NULL.
SELECT
    s.order_id,
    s.order_date,
    s.customer_name,
    s.region,
    s.total_amount
FROM source_sales AS s
LEFT JOIN target_sales AS t
    ON s.order_id = t.order_id
WHERE t.order_id IS NULL
ORDER BY s.order_id;


-- CHECK: total_sales_by_region | Total Sales by Region Comparison (Source vs Target)
-- Goal: Compare total revenue (SUM of total_amount) for each region between
-- source and target to see how data bugs affect business reporting numbers.
SELECT
    s.region,
    ROUND(s.source_total_sales, 2) AS source_total_sales,
    ROUND(COALESCE(t.target_total_sales, 0), 2) AS target_total_sales,
    ROUND(COALESCE(t.target_total_sales, 0) - s.source_total_sales, 2) AS difference
FROM (
    SELECT
        region,
        SUM(total_amount) AS source_total_sales
    FROM source_sales
    GROUP BY region
) AS s
LEFT JOIN (
    SELECT
        region,
        SUM(total_amount) AS target_total_sales
    FROM target_sales
    GROUP BY region
) AS t
    ON s.region = t.region
ORDER BY s.region;
