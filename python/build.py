"""Build every output of the India QSR financial benchmark from data/raw/qsr_financials.csv.

Run from the repository root:  python python/build.py
Outputs: outputs/*.csv, outputs/sql/*.csv, charts/*.png, excel/India_QSR_Benchmark.xlsx, powerbi/*.csv
"""
from pathlib import Path
import re

import duckdb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "qsr_financials.csv"
OUT, SQL_OUT, CHARTS, XL, PBI = (ROOT / p for p in ("outputs", "outputs/sql", "charts", "excel", "powerbi"))
for d in (OUT, SQL_OUT, CHARTS, XL, PBI):
    d.mkdir(parents=True, exist_ok=True)

PERIODS = ["FY22", "FY23", "FY24", "FY25", "FY26", "TTM_Sep26"]
FY = PERIODS[:5]
SHORT = {
    "Jubilant FoodWorks": "Jubilant (Domino's)",
    "Devyani International": "Devyani (KFC, PH)",
    "Sapphire Foods India": "Sapphire (KFC, PH)",
    "Westlife Foodworld": "Westlife (McDonald's)",
    "Restaurant Brands Asia": "RBA (Burger King)",
}
COLORS = ["#1f4e79", "#c0504d", "#e39b2d", "#4f8a3c", "#7a5195"]

# ---------------------------------------------------------------- load + validate
wide = pd.read_csv(RAW)
long = wide.melt(id_vars=["company", "ticker", "brands", "metric"], value_vars=PERIODS,
                 var_name="period", value_name="value_cr").dropna(subset=["value_cr"])
long["value_cr"] = long["value_cr"].astype(float)
companies = list(dict.fromkeys(wide["company"]))


def v(company, metric, period):
    s = long[(long.company == company) & (long.metric == metric) & (long.period == period)]["value_cr"]
    return float(s.iloc[0]) if len(s) else float("nan")


# ---------------------------------------------------------------- ratios (pandas)
rows = []
for c in companies:
    for i, p in enumerate(PERIODS):
        sales = v(c, "Sales", p)
        rec = {"company": c, "period": p,
               "sales_cr": sales,
               "ebitda_margin": v(c, "Operating Profit", p) / sales,
               "net_margin": v(c, "Net Profit", p) / sales,
               "dep_interest_pct_sales": (v(c, "Depreciation", p) + v(c, "Interest", p)) / sales,
               "interest_cover_x": (v(c, "Profit before tax", p) + v(c, "Interest", p)) / v(c, "Interest", p),
               "debt_to_assets": v(c, "Borrowings", p) / v(c, "Total Assets", p),
               "cash_conversion": v(c, "Cash from Operations", p) / v(c, "Operating Profit", p)}
        rec["sales_growth"] = sales / v(c, "Sales", FY[i - 1]) - 1 if 0 < i < 5 else float("nan")
        rows.append(rec)
ratios = pd.DataFrame(rows)
ratios.to_csv(OUT / "ratios_by_company_period.csv", index=False, float_format="%.4f")

score = pd.DataFrame({
    "company": companies,
    "sales_fy26_cr": [v(c, "Sales", "FY26") for c in companies],
    "cagr_fy22_fy26": [(v(c, "Sales", "FY26") / v(c, "Sales", "FY22")) ** 0.25 - 1 for c in companies],
    "ebitda_margin_fy26": [v(c, "Operating Profit", "FY26") / v(c, "Sales", "FY26") for c in companies],
    "net_margin_fy26": [v(c, "Net Profit", "FY26") / v(c, "Sales", "FY26") for c in companies],
    "interest_cover_fy26_x": [(v(c, "Profit before tax", "FY26") + v(c, "Interest", "FY26")) / v(c, "Interest", "FY26") for c in companies],
    "debt_to_assets_fy26": [v(c, "Borrowings", "FY26") / v(c, "Total Assets", "FY26") for c in companies],
    "cash_conversion_fy26": [v(c, "Cash from Operations", "FY26") / v(c, "Operating Profit", "FY26") for c in companies],
})
score.to_csv(OUT / "scorecard_fy26.csv", index=False, float_format="%.4f")

# ---------------------------------------------------------------- SQL layer (DuckDB)
con = duckdb.connect()
con.register("fact_df", long)
con.execute("CREATE TABLE fact_financials AS SELECT company, ticker, period, metric, value_cr FROM fact_df")
sql_text = (ROOT / "sql" / "benchmark.sql").read_text(encoding="utf-8")
for block in re.split(r"(?m)^-- name: ", sql_text)[1:]:
    name, body = block.split("\n", 1)
    query = "\n".join(l for l in body.splitlines() if not l.strip().startswith("--")).strip().rstrip(";")
    con.execute(query).df().to_csv(SQL_OUT / f"{name.strip()}.csv", index=False)

# ---------------------------------------------------------------- charts
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titleweight": "bold", "axes.titlesize": 13, "figure.dpi": 150})
xlab = ["FY22", "FY23", "FY24", "FY25", "FY26"]

fig, ax = plt.subplots(figsize=(8, 4.5))
for c, col in zip(companies, COLORS):
    base = v(c, "Sales", "FY22")
    ax.plot(xlab, [v(c, "Sales", p) / base * 100 for p in FY], marker="o", color=col, lw=2, label=SHORT[c])
ax.axhline(100, color="#999", lw=0.8)
ax.set_title("Revenue growth, indexed (FY22 = 100)")
ax.set_ylabel("Index")
ax.legend(frameon=False, fontsize=8)
fig.tight_layout(); fig.savefig(CHARTS / "01_revenue_index.png"); plt.close(fig)

fig, ax = plt.subplots(figsize=(8, 4.5))
for c, col in zip(companies, COLORS):
    ax.plot(xlab, [v(c, "Operating Profit", p) / v(c, "Sales", p) * 100 for p in FY], marker="o", color=col, lw=2, label=SHORT[c])
ax.set_title("EBITDA margin % (operating profit / sales)")
ax.set_ylabel("%")
ax.legend(frameon=False, fontsize=8)
fig.tight_layout(); fig.savefig(CHARTS / "02_ebitda_margin_trend.png"); plt.close(fig)

# FY26 margin bridge: EBITDA -> depreciation -> interest -> other/tax -> net
fig, ax = plt.subplots(figsize=(8, 4.5))
order = sorted(companies, key=lambda c: -v(c, "Operating Profit", "FY26") / v(c, "Sales", "FY26"))
labels = [SHORT[c] for c in order]
eb = [v(c, "Operating Profit", "FY26") / v(c, "Sales", "FY26") * 100 for c in order]
dep = [v(c, "Depreciation", "FY26") / v(c, "Sales", "FY26") * 100 for c in order]
intr = [v(c, "Interest", "FY26") / v(c, "Sales", "FY26") * 100 for c in order]
net = [v(c, "Net Profit", "FY26") / v(c, "Sales", "FY26") * 100 for c in order]
y = range(len(order))
ax.barh([i + 0.2 for i in y], eb, height=0.38, color="#1f4e79", label="EBITDA margin")
ax.barh([i - 0.2 for i in y], dep, height=0.38, color="#e39b2d", label="Depreciation % sales")
ax.barh([i - 0.2 for i in y], intr, left=dep, height=0.38, color="#c0504d", label="Interest % sales")
for i, n in zip(y, net):
    ax.text(max(eb[i], dep[i] + intr[i]) + 0.6, i, f"Net {n:+.1f}%", va="center", fontsize=8)
ax.set_yticks(list(y)); ax.set_yticklabels(labels, fontsize=9); ax.invert_yaxis()
ax.set_title("FY26: EBITDA vs depreciation + interest (% of sales)")
ax.set_xlabel("% of sales"); ax.set_xlim(0, max(eb) + 9)
ax.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.45, -0.14), ncol=3)
fig.tight_layout(); fig.savefig(CHARTS / "03_fy26_margin_bridge.png"); plt.close(fig)

fig, ax = plt.subplots(figsize=(8, 4.5))
for c, col in zip(companies, COLORS):
    ax.scatter(v(c, "Borrowings", "FY26") / v(c, "Total Assets", "FY26") * 100,
               v(c, "Cash from Operations", "FY26") / v(c, "Operating Profit", "FY26") * 100, s=160, color=col)
    ax.annotate(SHORT[c], (v(c, "Borrowings", "FY26") / v(c, "Total Assets", "FY26") * 100,
                           v(c, "Cash from Operations", "FY26") / v(c, "Operating Profit", "FY26") * 100),
                textcoords="offset points", xytext=(8, 4), fontsize=8)
ax.set_title("FY26 balance sheet: leverage vs cash conversion")
ax.set_xlabel("Borrowings / total assets (%)  [includes lease liabilities]")
ax.set_ylabel("Cash from operations / EBITDA (%)")
fig.tight_layout(); fig.savefig(CHARTS / "04_leverage_vs_cash_conversion.png"); plt.close(fig)

# ---------------------------------------------------------------- Excel model (live formulas)
NAVY, BLUE_IN = "1F4E79", "0000FF"
hdr_font = Font(bold=True, color="FFFFFF"); hdr_fill = PatternFill("solid", fgColor=NAVY)
inp_fill = PatternFill("solid", fgColor="FFF2CC"); thin = Side(style="thin", color="BFBFBF")
box = Border(top=thin, bottom=thin, left=thin, right=thin)
PCT, NUM, X = "0.0%", "#,##0", '0.00"x"'


def header(ws, row, values):
    for j, val in enumerate(values, 1):
        cell = ws.cell(row=row, column=j, value=val)
        cell.font, cell.fill, cell.alignment, cell.border = hdr_font, hdr_fill, Alignment(horizontal="center", wrap_text=True), box


wb = Workbook()
ws = wb.active; ws.title = "README"
notes = [
    ("India QSR Financial Benchmark", True),
    ("Domino's (Jubilant FoodWorks), KFC + Pizza Hut (Devyani International, Sapphire Foods), McDonald's West & South (Westlife Foodworld), Burger King India (Restaurant Brands Asia)", False),
    ("Source: consolidated statements as shown on screener.in, Rs crore, read 29 Nov 2026. FY = year ending March. TTM = Oct 2025 - Sep 2026.", False),
    ("Sheets: Data (raw, hard-coded) -> Ratios (formulas) -> Scorecard (formulas + ranks) -> FY27 Scenario (yellow cells are inputs).", False),
    ("Colour code: blue font = hard-coded input, black = formula. Change any yellow cell and every output updates.", False),
    ("Operating profit = EBITDA after Ind AS 116, so lease rent sits in depreciation and interest, not in expenses.", False),
    ("Independent analysis of public data by Ritik Srivastava for learning and portfolio use. Not investment advice. Not affiliated with any company named.", False),
]
for i, (t, b) in enumerate(notes, 1):
    ws.cell(row=i, column=1, value=t).font = Font(bold=b, size=14 if b else 11)
ws.column_dimensions["A"].width = 150

# Data
ds = wb.create_sheet("Data")
header(ds, 1, ["Company", "Ticker", "Brands", "Metric"] + PERIODS)
ref = {}
for r, rec in enumerate(wide.itertuples(index=False), 2):
    vals = [rec.company, rec.ticker, rec.brands, rec.metric] + [getattr(rec, p) for p in PERIODS]
    for j, val in enumerate(vals, 1):
        cell = ds.cell(row=r, column=j, value=None if (isinstance(val, float) and pd.isna(val)) else val)
        cell.border = box
        if j > 4:
            cell.number_format, cell.font = NUM, Font(color=BLUE_IN)
    ref[(rec.company, rec.metric)] = r
for j, w in enumerate([24, 11, 30, 22] + [11] * 6, 1):
    ds.column_dimensions[get_column_letter(j)].width = w
ds.freeze_panes = "E2"
PCOL = {p: get_column_letter(5 + i) for i, p in enumerate(PERIODS)}


def d(c, m, p):
    return f"Data!{PCOL[p]}{ref[(c, m)]}"


# Ratios
rs = wb.create_sheet("Ratios")
header(rs, 1, ["Company", "Ratio"] + PERIODS)
ratio_defs = [
    ("Sales growth %", PCT, lambda c, p, i: f"={d(c,'Sales',p)}/{d(c,'Sales',FY[i-1])}-1" if 0 < i < 5 else None),
    ("EBITDA margin %", PCT, lambda c, p, i: f"={d(c,'Operating Profit',p)}/{d(c,'Sales',p)}"),
    ("Depreciation + interest % sales", PCT, lambda c, p, i: f"=({d(c,'Depreciation',p)}+{d(c,'Interest',p)})/{d(c,'Sales',p)}"),
    ("Net margin %", PCT, lambda c, p, i: f"={d(c,'Net Profit',p)}/{d(c,'Sales',p)}"),
    ("Interest cover (EBIT / interest)", X, lambda c, p, i: f"=({d(c,'Profit before tax',p)}+{d(c,'Interest',p)})/{d(c,'Interest',p)}"),
    ("Borrowings / total assets", PCT, lambda c, p, i: f"={d(c,'Borrowings',p)}/{d(c,'Total Assets',p)}" if i < 5 else None),
    ("Cash from ops / EBITDA", PCT, lambda c, p, i: f"={d(c,'Cash from Operations',p)}/{d(c,'Operating Profit',p)}" if i < 5 else None),
]
r = 2
for c in companies:
    for name, fmt, fn in ratio_defs:
        rs.cell(row=r, column=1, value=c).border = box
        rs.cell(row=r, column=2, value=name).border = box
        for i, p in enumerate(PERIODS):
            cell = rs.cell(row=r, column=3 + i, value=fn(c, p, i))
            cell.number_format, cell.border = fmt, box
        r += 1
    r += 1
for j, w in enumerate([24, 32] + [11] * 6, 1):
    rs.column_dimensions[get_column_letter(j)].width = w
rs.freeze_panes = "C2"

# Scorecard
sc = wb.create_sheet("Scorecard")
cols = ["Company", "Sales FY26 (Rs cr)", "Sales CAGR FY22-26", "EBITDA margin FY26", "Net margin FY26",
        "Interest cover FY26", "Borrowings / assets FY26", "Cash conversion FY26", "Growth rank", "Margin rank", "Cover rank"]
header(sc, 1, cols)
n = len(companies)
for i, c in enumerate(companies, 2):
    f = [c, f"={d(c,'Sales','FY26')}", f"=({d(c,'Sales','FY26')}/{d(c,'Sales','FY22')})^(1/4)-1",
         f"={d(c,'Operating Profit','FY26')}/{d(c,'Sales','FY26')}", f"={d(c,'Net Profit','FY26')}/{d(c,'Sales','FY26')}",
         f"=({d(c,'Profit before tax','FY26')}+{d(c,'Interest','FY26')})/{d(c,'Interest','FY26')}",
         f"={d(c,'Borrowings','FY26')}/{d(c,'Total Assets','FY26')}", f"={d(c,'Cash from Operations','FY26')}/{d(c,'Operating Profit','FY26')}",
         f"=RANK(C{i},$C$2:$C${n+1})", f"=RANK(D{i},$D$2:$D${n+1})", f"=RANK(F{i},$F$2:$F${n+1})"]
    for j, (val, fmt) in enumerate(zip(f, [None, NUM, PCT, PCT, PCT, X, PCT, PCT, "0", "0", "0"]), 1):
        cell = sc.cell(row=i, column=j, value=val)
        cell.border = box
        if fmt:
            cell.number_format = fmt
for j in range(1, len(cols) + 1):
    sc.column_dimensions[get_column_letter(j)].width = 24 if j == 1 else 15
sc.row_dimensions[1].height = 32

# FY27 scenario
fs = wb.create_sheet("FY27 Scenario")
fs["A1"] = "FY27 scenario: pick a case, edit the yellow drivers, every output updates"; fs["A1"].font = Font(bold=True, size=13)
fs["A3"] = "Scenario (1 = Bear, 2 = Base, 3 = Bull)"; fs["D3"] = 2
fs["D3"].fill, fs["D3"].font, fs["D3"].border = inp_fill, Font(color=BLUE_IN, bold=True), box
dv = DataValidation(type="list", formula1='"1,2,3"', allow_blank=False); fs.add_data_validation(dv); dv.add("D3")
fs["A4"] = "Bear / Bull shift to growth (pp)"; fs["D4"] = 0.03
fs["A5"] = "Bear / Bull shift to EBITDA margin (pp)"; fs["D5"] = 0.01
for a in ("D4", "D5"):
    fs[a].fill, fs[a].font, fs[a].number_format, fs[a].border = inp_fill, Font(color=BLUE_IN), PCT, box
heads = ["Company", "Base growth (FY26 actual)", "Base EBITDA margin (FY26)", "D&A % sales (FY26)", "Interest FY27 (Rs cr)",
         "Growth used", "Margin used", "Sales FY27", "EBITDA FY27", "D&A FY27", "PBT FY27 (ex other income)", "PBT margin FY27"]
header(fs, 7, heads)
for i, c in enumerate(companies, 8):
    vals = [c,
            f"={d(c,'Sales','FY26')}/{d(c,'Sales','FY25')}-1",
            f"={d(c,'Operating Profit','FY26')}/{d(c,'Sales','FY26')}",
            f"={d(c,'Depreciation','FY26')}/{d(c,'Sales','FY26')}",
            f"={d(c,'Interest','FY26')}",
            f"=B{i}+CHOOSE($D$3,-$D$4,0,$D$4)",
            f"=C{i}+CHOOSE($D$3,-$D$5,0,$D$5)",
            f"={d(c,'Sales','FY26')}*(1+F{i})",
            f"=H{i}*G{i}",
            f"=H{i}*D{i}",
            f"=I{i}-J{i}-E{i}",
            f"=K{i}/H{i}"]
    fmts = [None, PCT, PCT, PCT, NUM, PCT, PCT, NUM, NUM, NUM, NUM, PCT]
    for j, (val, fmt) in enumerate(zip(vals, fmts), 1):
        cell = fs.cell(row=i, column=j, value=val)
        cell.border = box
        if fmt:
            cell.number_format = fmt
        if j in (2, 3, 4, 5):
            cell.fill = inp_fill
fs.cell(row=8 + n + 1, column=1, value="Yellow drivers start at FY26 actuals (formulas). Overwrite any of them with your own view, e.g. management guidance.").font = Font(italic=True)
for j in range(1, len(heads) + 1):
    fs.column_dimensions[get_column_letter(j)].width = 24 if j == 1 else 14
fs.row_dimensions[7].height = 45
wb.move_sheet("FY27 Scenario", offset=-1)
wb.save(XL / "India_QSR_Benchmark.xlsx")

# ---------------------------------------------------------------- Power BI star schema
dim = wide[["company", "ticker", "brands"]].drop_duplicates().reset_index(drop=True)
dim.insert(0, "company_key", range(1, len(dim) + 1))
dim["short_name"] = dim["company"].map(SHORT)
dim.to_csv(PBI / "dim_company.csv", index=False)
per = pd.DataFrame({"period": PERIODS, "period_sort": range(1, 7),
                    "period_type": ["Fiscal year"] * 5 + ["Trailing 12 months"],
                    "period_end": ["2022-03-31", "2023-03-31", "2024-03-31", "2025-03-31", "2026-03-31", "2026-09-30"]})
per.to_csv(PBI / "dim_period.csv", index=False)
fact = long.merge(dim[["company", "company_key"]], on="company")[["company_key", "period", "metric", "value_cr"]]
fact.to_csv(PBI / "fact_financials.csv", index=False)

print("Built:", len(long), "fact rows,", len(list(SQL_OUT.glob('*.csv'))), "SQL outputs,", len(list(CHARTS.glob('*.png'))), "charts, Excel model")
print(score.round(3).to_string(index=False))
