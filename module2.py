"""CodeWithJahid - Data Analyst Module 2: Excel & Google Sheets
Cells run in order (needs shop_raw.xlsx and ledger_raw.xlsx next to this file).
The Google Sheets formulas (c27) are printed as text: NOT RUN in Sheets."""

# ===== c21 =====
from openpyxl import Workbook

wb = Workbook()
ws = wb.active
ws.title = "Demo"
ws["A1"], ws["B1"], ws["C1"], ws["D1"] = "amount", 0.015, "fee (correct)", "fee (mistake)"
amounts = [1200, 450, 3000, 780]                     # rows 2..5
for r, amt in enumerate(amounts, start=2):
    ws[f"A{r}"] = amt
    ws[f"C{r}"] = f"=A{r}*$B$1"       # $B$1 is locked: every row uses the same fee rate
    ws[f"D{r}"] = f"=A{r}*B{r-1}"     # what dragging "=A2*B1" down does: the reference slides!

ws["F1"], ws["G1"], ws["H1"] = "formula result", "expected", "formula text"
checks = [
    ("=SUM(A2:A5)",                   sum(amounts)),
    ("=AVERAGE(A2:A5)",               sum(amounts) / len(amounts)),
    ("=MAX(A2:A5)",                   max(amounts)),
    ("=COUNT(A2:A5)",                 len(amounts)),
    ('=IF(A3>=1000,"big","small")',   "small"),
    ("=ROUND(SUM(A2:A5)*B1,0)",       round(sum(amounts) * 0.015)),
]
for r, (formula, expected) in enumerate(checks, start=2):
    ws[f"F{r}"] = formula
    ws[f"G{r}"] = expected
    ws[f"H{r}"] = formula
    ws[f"H{r}"].data_type = "s"
wb.save("demo_references.xlsx")

print("Correct fee column (C):", [round(a * 0.015, 2) for a in amounts])
print("Mistake column (D)    :", [round(amounts[0] * 0.015, 2)] + [0.0] * 3,
      " <- only row 2 is right")
print()
for formula, expected in checks:
    print(f"{formula:<30} -> {expected}")

# ===== c22 =====
from openpyxl import load_workbook

wb = load_workbook("shop_inventory.xlsx")
ws = wb["Sales"]
last = ws.max_row

headers = ["product_clean", "date_clean", "qty_clean", "payment_clean", "dup_flag", "valid"]
for col, h in zip("FGHIJK", headers):
    ws[f"{col}1"] = h

for r in range(2, last + 1):
    ws[f"F{r}"] = f"=TRIM(C{r})"
    ws[f"G{r}"] = f"=IF(ISNUMBER(B{r}),B{r},DATEVALUE(TRIM(B{r})))"
    ws[f"H{r}"] = f'=IF(D{r}="","",IF(ISNUMBER(D{r}),D{r},VALUE(TRIM(D{r}))))'
    ws[f"I{r}"] = f"=LOWER(TRIM(E{r}))"
    ws[f"J{r}"] = f"=IF(COUNTIF($A$2:A{r},A{r})>1,1,0)"
    ws[f"K{r}"] = f'=IF(AND(J{r}=0,H{r}<>""),1,0)'
    ws[f"G{r}"].number_format = "yyyy-mm-dd"
wb.save("shop_inventory.xlsx")

raw = pd.DataFrame(rows, columns=["order_id", "date", "product", "quantity", "payment"])
clean = raw.copy()
clean["product_clean"] = clean["product"].str.strip()
clean["date_clean"] = pd.to_datetime(clean["date"].map(
    lambda d: d if isinstance(d, datetime) else datetime.strptime(d, "%Y-%m-%d")))
clean["qty_clean"] = pd.to_numeric(clean["quantity"], errors="coerce")
clean["payment_clean"] = clean["payment"].str.strip().str.lower()
clean["dup_flag"] = clean["order_id"].duplicated().astype(int)
clean["valid"] = ((clean["dup_flag"] == 0) & clean["qty_clean"].notna()).astype(int)

print("Rows total          :", len(clean))
print("Duplicates flagged  :", clean["dup_flag"].sum())
print("Missing quantities  :", clean["qty_clean"].isna().sum())
print("Valid rows          :", clean["valid"].sum())
n_products = clean["product_clean"].str.lower().nunique()
print("Distinct products   :", n_products, "(after trimming and ignoring case)")
print("Payment types       :", sorted(clean["payment_clean"].unique()))

# ===== c23 =====
from openpyxl import load_workbook

wb = load_workbook("shop_inventory.xlsx")
ws = wb["Sales"]
last = ws.max_row

for col, h in zip("LMNOPQ", ["unit_price", "unit_cost", "category", "revenue", "profit", "month"]):
    ws[f"{col}1"] = h

for r in range(2, last + 1):
    # VLOOKUP(what to find, table, column number, FALSE = exact match)
    ws[f"L{r}"] = f'=IFERROR(VLOOKUP(F{r},Products!$B$2:$G$7,4,FALSE),"NOT FOUND")'
    ws[f"M{r}"] = f'=IFERROR(VLOOKUP(F{r},Products!$B$2:$G$7,5,FALSE),"NOT FOUND")'
    # INDEX/MATCH does the same job and survives column insertions
    ws[f"N{r}"] = (f'=IFERROR(INDEX(Products!$C$2:$C$7,'
                   f'MATCH(F{r},Products!$B$2:$B$7,0)),"NOT FOUND")')
    ws[f"O{r}"] = f"=IF(K{r}=1,H{r}*L{r},0)"
    ws[f"P{r}"] = f"=IF(K{r}=1,H{r}*(L{r}-M{r}),0)"
    ws[f"Q{r}"] = f'=TEXT(G{r},"yyyy-mm")'
wb.save("shop_inventory.xlsx")

price = (products.assign(key=products["product"].str.lower())
                 .rename(columns={"product": "product_std"})
                 [["key", "product_std", "unit_price", "unit_cost", "category"]])
clean["key"] = clean["product_clean"].str.lower()
clean = clean.drop(columns=["unit_price", "unit_cost", "category"], errors="ignore")
clean = clean.merge(price, on="key", how="left")
ok = clean["valid"] == 1
clean["revenue"] = (clean["qty_clean"] * clean["unit_price"]).where(ok, 0)
margin = clean["unit_price"] - clean["unit_cost"]
clean["profit"] = (clean["qty_clean"] * margin).where(ok, 0)
clean["month"] = clean["date_clean"].dt.strftime("%Y-%m")

print("Products not found :", clean["unit_price"].isna().sum())
print("Total revenue (BDT):", int(clean["revenue"].sum()))
print("Total profit  (BDT):", int(clean["profit"].sum()))
cols = ["order_id", "product_clean", "qty_clean", "unit_price", "category", "revenue"]
print(clean.loc[ok, cols].head(4).to_string(index=False))

# ===== c24 =====
from openpyxl import load_workbook

wb = load_workbook("shop_inventory.xlsx")
if "Summary" in wb.sheetnames:
    del wb["Summary"]
ss = wb.create_sheet("Summary")
v = clean[clean["valid"] == 1]                      # valid rows only

checks = [
    ("Valid orders",        "=SUM(Sales!K2:K63)",                                  len(v)),
    ("Units sold",          "=SUMIFS(Sales!H2:H63,Sales!K2:K63,1)",                int(v["qty_clean"].sum())),
    ("Total revenue (BDT)", "=SUM(Sales!O2:O63)",                                  int(v["revenue"].sum())),
    ("Total profit (BDT)",  "=SUM(Sales!P2:P63)",                                  int(v["profit"].sum())),
    ("Profit margin %",     "=ROUND(B5/B4*100,1)",                                 round(v["profit"].sum() / v["revenue"].sum() * 100, 1)),
    ("Rice 5kg revenue",    '=SUMIFS(Sales!O2:O63,Sales!F2:F63,"Rice 5kg")',       int(v.loc[v["key"] == "rice 5kg", "revenue"].sum())),
    ("Credit orders",       '=COUNTIFS(Sales!I2:I63,"credit",Sales!K2:K63,1)',     int((v["payment_clean"] == "credit").sum())),
    ("Avg qty, bKash orders", '=ROUND(AVERAGEIFS(Sales!H2:H63,Sales!I2:I63,"bkash",Sales!K2:K63,1),2)', round(v.loc[v["payment_clean"] == "bkash", "qty_clean"].mean(), 2)),
    ("October revenue",     '=SUMIFS(Sales!O2:O63,Sales!Q2:Q63,"2026-10")',        int(v.loc[v["month"] == "2026-10", "revenue"].sum())),
    ("November revenue",    '=SUMIFS(Sales!O2:O63,Sales!Q2:Q63,"2026-11")',        int(v.loc[v["month"] == "2026-11", "revenue"].sum())),
    ("Big orders (qty >= 5)", '=COUNTIFS(Sales!H2:H63,">=5",Sales!K2:K63,1)',       int((v["qty_clean"] >= 5).sum())),
    ("Grains revenue",      '=SUMIFS(Sales!O2:O63,Sales!N2:N63,"Grains")',         int(v.loc[v["category"] == "Grains", "revenue"].sum())),
]
ss.append(["measure", "formula result", "expected (pandas)", "formula text"])
for label, formula, expected in checks:
    ss.append([label, formula, expected, formula])
    ss[f"D{ss.max_row}"].data_type = "s"            # column D shows the formula as plain text

# revenue-per-product table (the chart in 2.6 uses it) and the top product
ss["F1"], ss["G1"] = "product", "revenue"
for r in range(2, 8):
    ss[f"F{r}"] = f"=Products!B{r}"
    ss[f"G{r}"] = f"=SUMIFS(Sales!$O$2:$O$63,Sales!$F$2:$F$63,F{r})"
ss["A15"], ss["B15"] = "Top product by revenue", "=INDEX(F2:F7,MATCH(MAX(G2:G7),G2:G7,0))"
by_prod = v.groupby("product_std")["revenue"].sum()   # official names, so case variants merge
top = by_prod.idxmax()
wb.save("shop_inventory.xlsx")

print(f"{'measure':<24}{'expected':>10}")
for label, _, expected in checks:
    print(f"{label:<24}{expected:>10}")
print(f"{'Top product':<24}{top:>10}")
print()
print(by_prod.astype(int).sort_values(ascending=False).to_string())

# ===== c25 =====
pivot = pd.pivot_table(
    v,
    index="category",                  # ROWS area of the pivot
    columns="month",                   # COLUMNS area
    values="revenue",                  # VALUES area: "Sum of revenue"
    aggfunc="sum",
    fill_value=0,                      # empty cells become 0 instead of NaN
    margins=True, margins_name="Grand Total",
)
print(pivot.astype(int))

# "Show values as % of grand total" - a favourite stakeholder request
share = (pivot["Grand Total"] / pivot.loc["Grand Total", "Grand Total"] * 100).round(1)
print()
print(share.drop("Grand Total").sort_values(ascending=False).to_string())

# ===== c26 =====
from openpyxl import load_workbook
from openpyxl.chart import BarChart, Reference

wb = load_workbook("shop_inventory.xlsx")
ss = wb["Summary"]

chart = BarChart()
chart.type = "col"                              # vertical columns: best for comparing categories
chart.title = "Revenue by product, Oct-Nov 2026 (BDT)"
chart.y_axis.title = "Revenue (BDT)"
chart.legend = None                             # one series -> a legend adds nothing
data = Reference(ss, min_col=7, min_row=1, max_row=7)      # G1:G7 (header + 6 values)
cats = Reference(ss, min_col=6, min_row=2, max_row=7)      # F2:F7 (product names)
chart.add_data(data, titles_from_data=True)
chart.set_categories(cats)
chart.height, chart.width = 8, 16
ss.add_chart(chart, "I2")
wb.save("shop_inventory.xlsx")

check = load_workbook("shop_inventory.xlsx")
print("Charts on Summary sheet:", len(check["Summary"]._charts))
print("Open shop_inventory.xlsx in Excel or Sheets: the chart sits at cell I2.")

# ===== c27 =====
sheets_formulas = {
    "Unique products":
        "=UNIQUE(Sales!F2:F63)",
    "Revenue per row (auto-fills)":
        "=ARRAYFORMULA(IF(Sales!K2:K63=1, Sales!H2:H63*Sales!L2:L63, 0))",
    "Revenue by product":
        "=QUERY({Sales!F2:F63, Sales!O2:O63, Sales!K2:K63},\n"
        "       \"select Col1, sum(Col2) where Col3 = 1 group by Col1\n"
        "        order by sum(Col2) desc label sum(Col2) 'revenue'\", 0)",
    "Credit orders only":
        '=FILTER(Sales!A2:A63, Sales!I2:I63="credit", Sales!K2:K63=1)',
    "Price lookup":
        '=XLOOKUP("Tea 200g", Products!B2:B7, Products!E2:E7)',
}
for name, f in sheets_formulas.items():
    print(f"{name}:\n    {f}")

print("\nExpected results (pandas):")
print("Revenue by product:")
print(by_prod.astype(int).sort_values(ascending=False).to_string())
credit_ids = sorted(v.loc[v["payment_clean"] == "credit", "order_id"].tolist())
print("Credit orders    :", len(credit_ids), "| first ids:", credit_ids[:6])
print("Tea 200g price   :", int(products.loc[products["product"] == "Tea 200g", "unit_price"].iloc[0]))

# ===== case =====
import numpy as np
from openpyxl import load_workbook

wb = load_workbook("shop_inventory.xlsx")
for sheet_name in ("Suppliers", "Inventory"):
    if sheet_name in wb.sheetnames:
        del wb[sheet_name]

sup = wb.create_sheet("Suppliers")          # ASSUMPTION: days from placing an order to delivery
sup.append(["supplier", "lead_time_days"])
lead = {"Karim Traders": 7, "Sylhet Agro": 10, "Rahman & Sons": 5, "Dairy Fresh Ltd": 14}
for supplier, days in lead.items():
    sup.append([supplier, days])

inv = wb.create_sheet("Inventory")
inv.append(["product", "stock", "units_sold", "daily_demand", "days_cover",
            "lead_time", "status", "reorder_qty", "excess_at_cost"])
inv["K1"], inv["L1"] = "window_days", 61                   # Oct 1 - Nov 30
inv["K2"], inv["L2"] = "safety_days", 3
inv["K3"], inv["L3"] = "overstock_above_days", 60
inv["K4"], inv["L4"] = "order_covers_extra_days", 14
for r in range(2, 8):
    inv[f"A{r}"] = f"=Products!B{r}"
    inv[f"B{r}"] = f"=Products!G{r}"
    inv[f"C{r}"] = (f"=SUMIFS(Sales!$H$2:$H$63,Sales!$F$2:$F$63,A{r},"
                    f"Sales!$K$2:$K$63,1)")
    inv[f"D{r}"] = f"=C{r}/$L$1"
    inv[f"E{r}"] = f'=IF(D{r}=0,"n/a",B{r}/D{r})'
    inv[f"F{r}"] = f"=VLOOKUP(Products!D{r},Suppliers!$A$2:$B$5,2,FALSE)"
    inv[f"G{r}"] = f'=IF(E{r}<F{r}+$L$2,"REORDER NOW",IF(E{r}>$L$3,"OVERSTOCK","OK"))'
    inv[f"H{r}"] = f'=IF(G{r}="REORDER NOW",ROUNDUP(D{r}*(F{r}+$L$4)-B{r},0),0)'
    inv[f"I{r}"] = f'=IF(G{r}="OVERSTOCK",(B{r}-$L$3*D{r})*Products!F{r},0)'
wb.save("shop_inventory.xlsx")

# ---- pandas answer key ----
inv_df = products.set_index("product")[["stock_on_hand", "supplier", "unit_cost"]].copy()
inv_df["units_sold"] = v.groupby("product_std")["qty_clean"].sum()
inv_df["daily"] = inv_df["units_sold"] / 61
inv_df["cover"] = inv_df["stock_on_hand"] / inv_df["daily"]
inv_df["lead"] = inv_df["supplier"].map(lead)
inv_df["status"] = np.where(inv_df["cover"] < inv_df["lead"] + 3, "REORDER NOW",
                   np.where(inv_df["cover"] > 60, "OVERSTOCK", "OK"))
need = inv_df["daily"] * (inv_df["lead"] + 14) - inv_df["stock_on_hand"]
inv_df["reorder_qty"] = np.where(inv_df["status"] == "REORDER NOW", np.ceil(need), 0).astype(int)
excess = (inv_df["stock_on_hand"] - 60 * inv_df["daily"]) * inv_df["unit_cost"]
inv_df["excess_at_cost"] = np.where(inv_df["status"] == "OVERSTOCK", excess, 0)

cols = ["stock_on_hand", "units_sold", "daily", "cover", "lead",
        "status", "reorder_qty", "excess_at_cost"]
show = inv_df[cols].round({"daily": 2, "cover": 1, "excess_at_cost": 0})
show.columns = ["stock", "sold", "daily", "cover", "lead", "status", "reorder", "excess_cost"]
print(show.to_string())
print("\nCash tied up in excess stock (BDT, at cost):", round(inv_df["excess_at_cost"].sum()))

# ===== pgen =====
import numpy as np
import pandas as pd
from datetime import datetime
from openpyxl import Workbook

rng = np.random.default_rng(5)
customers = pd.DataFrame({
    "customer_id": [f"C{i:02d}" for i in range(1, 9)],
    "name": ["Rahim Uddin", "Karima Begum", "Abul Hossain",
             "Nasima Akter", "Jahangir Alam", "Sufia Khatun", "Mizanur Rahman", "Rina Das"],
    "phone": ["01711-000001", "01811-000002", "01911-000003", "01611-000004",
              "01711-000005", "01511-000006", "01911-000007", "01811-000008"],
    "credit_limit": [8000, 8000, 10000, 6000, 12000, 8000, 9000, 7000],
})

m = 40
ledger = pd.DataFrame({
    "entry_id": np.arange(3001, 3001 + m),
    "customer": rng.choice(customers["name"], m),
    "invoice_date": pd.to_datetime("2026-08-01") + pd.to_timedelta(rng.integers(0, 121, m), unit="D"),
    "amount": rng.integers(6, 90, m) * 50,                       # 300 .. 4,450 BDT
})
half = (ledger["amount"] * 0.5).round(-1)                        # a half payment
ledger["paid"] = np.where(rng.random(m) < 0.4, ledger["amount"],           # fully paid
                 np.where(rng.random(m) < 0.4, half, np.nan))              # half paid, or nothing

lrows = []
for i, r in ledger.iterrows():
    name, date, paid = r["customer"], r["invoice_date"].to_pydatetime(), r["paid"]
    if i in (2, 9, 21): name = name.lower() + " "           # lower case + trailing space
    if i in (5, 17):    name = name.upper()                 # ALL CAPS
    if i in (13, 30):   date = date.strftime("%Y-%m-%d")    # date stored as text
    paid = None if pd.isna(paid) else float(paid)           # blank = nothing paid
    lrows.append([int(r["entry_id"]), name, date, int(r["amount"]), paid])
lrows += [lrows[4], lrows[20]]                              # two duplicated entries

wb = Workbook()
ws = wb.active
ws.title = "Ledger"
ws.append(["entry_id", "customer", "invoice_date", "amount", "paid"])
for row in lrows:
    ws.append(row)
for cell in ws["C"][1:]:
    if not isinstance(cell.value, str):
        cell.number_format = "yyyy-mm-dd"
wc = wb.create_sheet("Customers")
wc.append(list(customers.columns))
for row in customers.values.tolist():
    wc.append(row)
wi = wb.create_sheet("Inputs")
wi["A1"], wi["B1"] = "as_of_date", datetime(2026, 11, 30)
wi["B1"].number_format = "yyyy-mm-dd"
wk = wb.create_sheet("Buckets")                  # sorted ascending: needed for TRUE lookups
wk.append(["min_days", "bucket"])
for row in [[0, "0-30"], [31, "31-60"], [61, "61-90"], [91, "90+"]]:
    wk.append(row)
wb.save("credit_ledger.xlsx")
print("Ledger rows:", len(lrows), "| text dates:", sum(isinstance(r[2], str) for r in lrows),
      "| blank paid:", sum(r[4] is None for r in lrows), "| customers:", len(customers))

# ===== psol =====
from openpyxl import load_workbook

wb = load_workbook("credit_ledger.xlsx")
ws = wb["Ledger"]
last = ws.max_row                                   # 43 = header + 42 rows
names = ["name_clean", "date_clean", "paid_clean", "dup_flag",
         "outstanding", "days_old", "bucket", "phone"]
for col, h in zip("FGHIJKLM", names):
    ws[f"{col}1"] = h
for r in range(2, last + 1):
    ws[f"F{r}"] = f"=PROPER(TRIM(B{r}))"
    ws[f"G{r}"] = f"=IF(ISNUMBER(C{r}),C{r},DATEVALUE(TRIM(C{r})))"
    ws[f"H{r}"] = f'=IF(E{r}="",0,E{r})'
    ws[f"I{r}"] = f"=IF(COUNTIF($A$2:A{r},A{r})>1,1,0)"
    ws[f"J{r}"] = f"=IF(I{r}=1,0,D{r}-H{r})"
    ws[f"K{r}"] = f"=Inputs!$B$1-G{r}"
    ws[f"L{r}"] = (f'=IF(J{r}>0,VLOOKUP(K{r},Buckets!$A$2:$B$5,2,TRUE),"Paid")')   # TRUE = approx
    ws[f"M{r}"] = f'=IFERROR(VLOOKUP(F{r},Customers!$B$2:$D$9,2,FALSE),"NOT FOUND")'
    ws[f"G{r}"].number_format = "yyyy-mm-dd"

cs = wb.create_sheet("Customer_Summary")
cs.append(["customer", "outstanding", "credit_limit", "status"])
for r in range(2, 10):
    cs[f"A{r}"] = f"=Customers!B{r}"
    cs[f"B{r}"] = f"=SUMIFS(Ledger!$J$2:$J${last},Ledger!$F$2:$F${last},A{r})"
    cs[f"C{r}"] = f"=Customers!D{r}"
    cs[f"D{r}"] = f'=IF(B{r}>C{r},"OVER LIMIT","OK")'
cs["F1"], cs["G1"] = "bucket", "outstanding"
for r, b in enumerate(["0-30", "31-60", "61-90", "90+"], start=2):
    cs[f"F{r}"] = b
    cs[f"G{r}"] = f"=SUMIFS(Ledger!$J$2:$J${last},Ledger!$L$2:$L${last},F{r})"
cs["F7"], cs["G7"] = "Total outstanding", "=SUM(B2:B9)"
cs["F8"], cs["G8"] = "Largest debtor", "=INDEX(A2:A9,MATCH(MAX(B2:B9),B2:B9,0))"
wb.save("credit_ledger.xlsx")

# ---- pandas answer key ----
L = pd.DataFrame(lrows, columns=["entry_id", "customer", "invoice_date", "amount", "paid"])
L["name"] = L["customer"].str.strip().str.title()
L["date"] = pd.to_datetime(L["invoice_date"].map(
    lambda d: d if isinstance(d, datetime) else datetime.strptime(d, "%Y-%m-%d")))
L["paid"] = L["paid"].fillna(0)
L["dup"] = L["entry_id"].duplicated()
L["outstanding"] = np.where(L["dup"], 0, L["amount"] - L["paid"])
L["days_old"] = (pd.Timestamp("2026-11-30") - L["date"]).dt.days
labels = ["0-30", "31-60", "61-90", "90+"]
age = pd.cut(L["days_old"], [-1, 30, 60, 90, 10_000], labels=labels).astype(str)
L["bucket"] = np.where(L["outstanding"] > 0, age, "Paid")

owing = L[L["outstanding"] > 0]
by_cust = L.groupby("name")["outstanding"].sum().reindex(customers["name"])
by_bucket = owing.groupby("bucket")["outstanding"].sum().reindex(labels).fillna(0)
status = np.where(by_cust.values > customers["credit_limit"].values, "OVER LIMIT", "OK")

print("Total outstanding (BDT):", int(L["outstanding"].sum()))
print("\nOutstanding by age bucket:")
print(by_bucket.astype(int).to_string())
print("\nBy customer:")
table = pd.DataFrame({"outstanding": by_cust.astype(int),
                      "limit": customers.set_index("name")["credit_limit"],
                      "status": status})
print(table.to_string())
print("\nLargest debtor:", by_cust.idxmax())

# ===== recalc =====
import subprocess
from openpyxl import load_workbook

# let a real spreadsheet engine (LibreOffice) calculate every formula we wrote
subprocess.run(["soffice", "--headless", "--convert-to", "xlsx", "--outdir", "recalc",
                "shop_inventory.xlsx", "credit_ledger.xlsx"], capture_output=True)

s = load_workbook("recalc/shop_inventory.xlsx", data_only=True)["Summary"]
bad = 0
for r in range(2, 14):
    label, got, want = s[f"A{r}"].value, s[f"B{r}"].value, s[f"C{r}"].value
    same = abs(got - want) < 0.005
    bad += not same
    print(f"{label:<22} sheet={got:>9}  pandas={want:>9}  {'OK' if same else 'DIFFERENT'}")
print("Top product (sheet):", s["B15"].value)

inv = load_workbook("recalc/shop_inventory.xlsx", data_only=True)["Inventory"]
print("Inventory status  :", [inv[f"G{r}"].value for r in range(2, 8)])
cs = load_workbook("recalc/credit_ledger.xlsx", data_only=True)["Customer_Summary"]
print("Ledger total owed :", cs["G7"].value, "| largest debtor:", cs["G8"].value)
print("Formulas that disagree with pandas:", bad)

# ===== trap =====
import subprocess
from openpyxl import Workbook, load_workbook

wb = Workbook(); ws = wb.active
for row in [("product", "price"), ("Sugar 1kg", 125), ("Rice 5kg", 420), ("Tea 200g", 210),
            ("Lentils 1kg", 140), ("Milk powder 400g", 560)]:      # NOT sorted
    ws.append(row)
tests = [
    ("Lentils, exact (FALSE)",     '=VLOOKUP("Lentils 1kg",A2:B6,2,FALSE)'),
    ("Lentils, approx (TRUE)",     '=VLOOKUP("Lentils 1kg",A2:B6,2,TRUE)'),
    ("Milk powder, approx (TRUE)", '=VLOOKUP("Milk powder 400g",A2:B6,2,TRUE)'),
    ("upper case RICE 5KG",        '=VLOOKUP("RICE 5KG",A2:B6,2,FALSE)'),
    ("trailing space",             '=VLOOKUP("Rice 5kg ",A2:B6,2,FALSE)'),
    ("TRIM fixes the space",       '=VLOOKUP(TRIM("Rice 5kg "),A2:B6,2,FALSE)'),
]
for i, (label, f) in enumerate(tests, start=1):
    ws[f"D{i}"], ws[f"E{i}"] = label, f
wb.save("trap.xlsx")
subprocess.run(["soffice", "--headless", "--convert-to", "xlsx", "--outdir", "recalc", "trap.xlsx"], capture_output=True)
res = load_workbook("recalc/trap.xlsx", data_only=True).active
for i, (label, f) in enumerate(tests, start=1):
    print(f"{label:<28} -> {res[f'E{i}'].value}")

# ===== whatif =====
def plan(stock, daily, lead_days, safety=3, extra=14):
    cover = stock / daily
    if cover < lead_days + safety:
        return "REORDER NOW", int(np.ceil(daily * (lead_days + extra) - stock))
    return "OK", 0

milk = inv_df.loc["Milk powder 400g"]
for lead_days in (14, 7, 3):
    status, qty = plan(milk["stock_on_hand"], milk["daily"], lead_days)
    print(f"supplier lead time {lead_days:>2} days -> {status:<12} order {qty}")
status, qty = plan(milk["stock_on_hand"], milk["daily"] * 1.23, 14)
print(f"if demand is 23% higher   -> {status:<12} order {qty}")

# ===== paypivot =====
pay = pd.pivot_table(v, index="payment_clean", columns="month", values="revenue",
                     aggfunc="sum", fill_value=0, margins=True, margins_name="Total")
print(pay.astype(int))
print()
print((pay["Total"] / pay.loc["Total", "Total"] * 100).round(1).drop("Total").to_string())

# ===== reconcile =====
parts = v.groupby("product_std")["revenue"].sum().sum()
whole = v["revenue"].sum()
print("sum of products :", int(parts))
print("total revenue   :", int(whole))
print("check passes    :", parts == whole)
print("revenue by month adds up:", v.groupby("month")["revenue"].sum().sum() == whole)

# ===== valid =====
from openpyxl import Workbook, load_workbook
from openpyxl.worksheet.datavalidation import DataValidation

wb = Workbook(); ws = wb.active
ws.append(["order_id", "payment"])
dv = DataValidation(type="list", formula1='"cash,bkash,credit"', allow_blank=False,
                    showErrorMessage=True, errorTitle="Not allowed",
                    error="Pick cash, bkash or credit from the list.")
ws.add_data_validation(dv)
dv.add("B2:B100")                       # the drop-down appears on these cells
wb.save("validation.xlsx")

back = load_workbook("validation.xlsx").active.data_validations.dataValidation[0]
print("saved a drop-down rule for:", back.sqref)
print("allowed values            :", back.formula1)
print("error message             :", back.error)
