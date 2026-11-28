-- India QSR financial benchmark: SQL layer (DuckDB / PostgreSQL compatible syntax)
-- Table fact_financials(company, ticker, period, metric, value_cr) is loaded by python/build.py
-- Each query below is saved to outputs/sql/<name>.csv by the build script.

-- name: q1_revenue_cagr
-- Four-year revenue CAGR FY22 -> FY26 and FY26 growth, ranked
WITH s AS (
    SELECT company,
           MAX(CASE WHEN period = 'FY22' THEN value_cr END) AS sales_fy22,
           MAX(CASE WHEN period = 'FY25' THEN value_cr END) AS sales_fy25,
           MAX(CASE WHEN period = 'FY26' THEN value_cr END) AS sales_fy26
    FROM fact_financials
    WHERE metric = 'Sales'
    GROUP BY company
)
SELECT company,
       sales_fy22,
       sales_fy26,
       ROUND(POWER(sales_fy26 / sales_fy22, 1.0 / 4) - 1, 4) AS cagr_fy22_fy26,
       ROUND(sales_fy26 / sales_fy25 - 1, 4)               AS growth_fy26,
       RANK() OVER (ORDER BY POWER(sales_fy26 / sales_fy22, 1.0 / 4) DESC) AS cagr_rank
FROM s
ORDER BY cagr_rank;

-- name: q2_margin_bridge_fy26
-- Where each rupee of FY26 sales went: EBITDA, then depreciation and interest (lease-heavy QSR model)
WITH p AS (
    SELECT company, metric, value_cr
    FROM fact_financials
    WHERE period = 'FY26'
)
SELECT company,
       ROUND(SUM(CASE WHEN metric = 'Operating Profit' THEN value_cr END) / SUM(CASE WHEN metric = 'Sales' THEN value_cr END), 4) AS ebitda_margin,
       ROUND(SUM(CASE WHEN metric = 'Depreciation' THEN value_cr END) / SUM(CASE WHEN metric = 'Sales' THEN value_cr END), 4)     AS depreciation_pct_sales,
       ROUND(SUM(CASE WHEN metric = 'Interest' THEN value_cr END) / SUM(CASE WHEN metric = 'Sales' THEN value_cr END), 4)         AS interest_pct_sales,
       ROUND(SUM(CASE WHEN metric = 'Net Profit' THEN value_cr END) / SUM(CASE WHEN metric = 'Sales' THEN value_cr END), 4)       AS net_margin
FROM p
GROUP BY company
ORDER BY ebitda_margin DESC;

-- name: q3_margin_trend
-- EBITDA margin by year, with change in basis points FY22 -> FY26
WITH m AS (
    SELECT o.company, o.period, o.value_cr / s.value_cr AS ebitda_margin
    FROM fact_financials o
    JOIN fact_financials s
      ON s.company = o.company AND s.period = o.period AND s.metric = 'Sales'
    WHERE o.metric = 'Operating Profit' AND o.period LIKE 'FY%'
)
SELECT company,
       ROUND(MAX(CASE WHEN period = 'FY22' THEN ebitda_margin END), 4) AS fy22,
       ROUND(MAX(CASE WHEN period = 'FY24' THEN ebitda_margin END), 4) AS fy24,
       ROUND(MAX(CASE WHEN period = 'FY26' THEN ebitda_margin END), 4) AS fy26,
       ROUND((MAX(CASE WHEN period = 'FY26' THEN ebitda_margin END)
            - MAX(CASE WHEN period = 'FY22' THEN ebitda_margin END)) * 10000, 0) AS change_bps
FROM m
GROUP BY company
ORDER BY change_bps DESC;

-- name: q4_balance_sheet_health
-- Leverage, interest cover and cash conversion in FY26
WITH p AS (
    SELECT company, metric, value_cr FROM fact_financials WHERE period = 'FY26'
), w AS (
    SELECT company,
           SUM(CASE WHEN metric = 'Borrowings' THEN value_cr END)            AS borrowings,
           SUM(CASE WHEN metric = 'Total Assets' THEN value_cr END)          AS total_assets,
           SUM(CASE WHEN metric = 'Operating Profit' THEN value_cr END)      AS ebitda,
           SUM(CASE WHEN metric = 'Interest' THEN value_cr END)              AS interest,
           SUM(CASE WHEN metric = 'Profit before tax' THEN value_cr END)     AS pbt,
           SUM(CASE WHEN metric = 'Cash from Operations' THEN value_cr END)  AS cfo
    FROM p GROUP BY company
)
SELECT company,
       ROUND(borrowings / total_assets, 4)     AS debt_to_assets,
       ROUND((pbt + interest) / interest, 2)   AS interest_cover_x,
       ROUND(cfo / ebitda, 4)                  AS cash_conversion,
       CASE WHEN (pbt + interest) / interest < 1.5 THEN 'Watch' ELSE 'OK' END AS interest_cover_flag
FROM w
ORDER BY interest_cover_x DESC;

-- name: q5_data_quality
-- Controls: every company must have all 11 metrics for FY22-FY26, and EBITDA must equal Sales - Expenses
SELECT company,
       COUNT(*) FILTER (WHERE period LIKE 'FY%')                                    AS fy_rows,
       COUNT(*) FILTER (WHERE period LIKE 'FY%') = 55                               AS complete_fy22_fy26,
       SUM(CASE WHEN metric = 'Sales' THEN value_cr
                WHEN metric = 'Expenses' THEN -value_cr
                WHEN metric = 'Operating Profit' THEN -value_cr ELSE 0 END)         AS ebitda_tie_out_diff_cr
FROM fact_financials
WHERE period LIKE 'FY%'
GROUP BY company
ORDER BY company;
