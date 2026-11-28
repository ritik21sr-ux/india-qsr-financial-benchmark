# India QSR Financial Benchmark: Domino's vs KFC vs McDonald's vs Burger King

**Question:** India's listed fast-food operators keep adding stores and growing sales. Why do so few of them make a profit, and which one turns sales into cash and earnings best?

**Answer in one line:** Jubilant FoodWorks (Domino's) is the only operator whose 20% EBITDA margin comfortably covers the cost of its store network. For the KFC, Pizza Hut and Burger King franchisees, depreciation plus interest eat 16-21% of sales, so strong growth still ends in a loss.

Built with **Excel (live formula model + scenario switch), SQL (DuckDB), Python (pandas, matplotlib) and Power BI (star schema + DAX)** on public, consolidated financials for FY22-FY26 and TTM to Sep 2026.

| Company | Brands in India | Sales FY26 (Rs cr) | Sales CAGR FY22-26 | EBITDA margin FY26 | Net margin FY26 | Interest cover FY26 |
| --- | --- | --- | --- | --- | --- | --- |
| Jubilant FoodWorks | Domino's, Popeyes | 9,513 | 21.3% | 20.0% | +4.7% | 2.37x |
| Devyani International | KFC, Pizza Hut | 5,611 | 28.1% | 15.3% | -0.8% | 0.79x |
| Sapphire Foods India | KFC, Pizza Hut | 3,125 | 16.1% | 15.2% | -1.0% | 0.70x |
| Restaurant Brands Asia | Burger King | 2,823 | 17.3% | 11.6% | -7.2% | -0.08x |
| Westlife Foodworld | McDonald's (West & South) | 2,626 | 13.6% | 13.1% | +1.2% | 1.28x |

## Key findings

1. **Growth is not the problem.** All five grew sales at 13-28% a year since FY22. Part of the jump at Jubilant (FY25 +43%) and Devyani (FY24-FY25) comes with overseas acquisitions, so organic growth is lower than the headline CAGR.
2. **Margins have compressed at the leaders.** EBITDA margin fell 751 bps at Devyani and 517 bps at Jubilant from FY22 to FY26. Burger King India (RBA) is the only one that improved, up 511 bps, from a low base.
3. **EBITDA does not reach the bottom line.** Under Ind AS 116, store rent sits in depreciation and interest. These two cost 14.1% of sales at Westlife and 20.5% at RBA, against EBITDA margins of 11.6-20.0%.
4. **Four of five have interest cover below 1.5x.** Only Jubilant earns more than twice its interest bill.
5. **Cash quality is good.** Cash from operations is 92-108% of EBITDA for every company. The issue is capital intensity, not collections. Store-level return on capital is the number to watch, not sales growth.

![Revenue index](charts/01_revenue_index.png)
![EBITDA margin trend](charts/02_ebitda_margin_trend.png)
![FY26 margin bridge](charts/03_fy26_margin_bridge.png)
![Leverage vs cash conversion](charts/04_leverage_vs_cash_conversion.png)

## What is inside

| Folder | What it does |
| --- | --- |
| `data/raw/` | Source data, one row per company and metric, Rs crore |
| `excel/India_QSR_Benchmark.xlsx` | Formula-driven model: Data, Ratios, Scorecard with ranks, FY27 Scenario with Bear / Base / Bull switch |
| `sql/benchmark.sql` | Five queries: revenue CAGR ranking, FY26 margin bridge, margin trend in bps, balance sheet health, data-quality controls |
| `python/build.py` | One script rebuilds every CSV, chart, the Excel model and the Power BI tables |
| `outputs/` | Ratio tables and the result of every SQL query |
| `powerbi/` | Star schema (`dim_company`, `dim_period`, `fact_financials`) and `measures.dax` |
| `INTERVIEW_NOTES.md` | How to walk an interviewer through the project in 60 seconds |

## Controls

- Every company has all 11 metrics for all five fiscal years (55 rows each).
- Sales minus expenses equals operating profit for every company. The largest difference is Rs 1 crore, from source rounding.
- The Excel model, the SQL queries and the Python ratios produce the same numbers.

## Reproduce

```bash
pip install pandas openpyxl matplotlib duckdb
python python/build.py
```

## Definitions

- **EBITDA margin** = operating profit / sales (after Ind AS 116, so lease rent is excluded)
- **Interest cover** = (profit before tax + interest) / interest
- **Cash conversion** = cash from operating activities / EBITDA
- **Borrowings / total assets** includes lease liabilities, which is why QSR leverage looks high

## Source and disclaimer

Consolidated figures as shown on [screener.in](https://www.screener.in) for [JUBLFOOD](https://www.screener.in/company/JUBLFOOD/consolidated/), [DEVYANI](https://www.screener.in/company/DEVYANI/consolidated/), [SAPPHIRE](https://www.screener.in/company/SAPPHIRE/consolidated/), [WESTLIFE](https://www.screener.in/company/WESTLIFE/consolidated/) and [RBA](https://www.screener.in/company/RBA/consolidated/), read on 29 Nov 2026. FY = year ending 31 March. TTM = Oct 2025 to Sep 2026.

Independent analysis of public data by [Ritik Srivastava](https://github.com/ritik21sr-ux) for learning and portfolio purposes. It is not investment advice and is not affiliated with or endorsed by any company or brand named.
