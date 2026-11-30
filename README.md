# Retail Sales Data Quality & SQL Testing

Automated **SQL data quality and ETL reconciliation** checks for retail sales data built with **SQL**, **SQLite**, and **Python** (standard library only — zero external dependencies).

---

## Project Goal

Simulate a post-load ETL validation workflow comparing a clean source feed (`raw_sales_source.csv`) against a target reporting extract (`target_sales_report.csv`). Seven SQL checks automatically detect:

- Hidden row-count discrepancies (`COUNT(DISTINCT order_id)` vs. `COUNT(*)`)
- Missing required values (`NULL` customer names)
- Duplicate primary keys (`order_id`)
- Invalid numeric values (negative or zero price/quantity)
- Non-standard date formats (anything outside `YYYY-MM-DD`)
- Dropped records present in source but missing in target (`LEFT JOIN`)
- Regional revenue mismatches caused by upstream data defects

---

## Repository Structure

```text
.
├── data/
│   ├── raw_sales_source.csv          # 50 clean retail orders (ORD-1001 to ORD-1050)
│   └── target_sales_report.csv       # Simulated target extract with 8 ETL defects
├── sql/
│   └── data_quality_checks.sql       # 7 SQL validation and reconciliation queries
├── reports/
│   └── qa_bug_report.csv             # Auto-generated CSV defect log
├── tests/
│   └── test_qa_checks.py             # Unit tests covering dirty-data detection & zero false positives
├── load_to_sqlite.py                 # Loads source and target CSVs into local sales_qa.db
├── run_qa_checks.py                  # Executes SQL checks, prints PASS/FAIL, exports CSV report
├── LICENSE
└── README.md
```

---

## How to Run

**Prerequisites:** Python 3.8+ (uses only built-in `csv`, `sqlite3`, `pathlib`, and `unittest` modules).

1. **Load the CSV files into SQLite:**
   ```bash
   python load_to_sqlite.py
   ```
   Creates a local `sales_qa.db` file with `source_sales` and `target_sales` tables.

2. **Run the automated SQL QA checks:**
   ```bash
   python run_qa_checks.py
   ```
   Runs every query in `sql/data_quality_checks.sql`, prints a `PASS`/`FAIL` report to the terminal, and regenerates `reports/qa_bug_report.csv`.

3. **Run the unit test suite:**
   ```bash
   python -m unittest discover -s tests -v
   ```
   Verifies both **defect detection** (catches all 13 findings on the defective target) and **zero false positives** (passes 7/7 checks when source and target match).

---

## Summary of Defects Caught

Running `run_qa_checks.py` flags **7 failed checks** and logs **13 defects** in [`reports/qa_bug_report.csv`](./reports/qa_bug_report.csv) — **8 root-cause data defects** plus **5 downstream count and revenue impacts**:

### Root-Cause Data Defects (8 Findings)

| Bug ID | Issue Type | Severity | Order ID | Expected Result | Actual Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `BUG-002` | Missing Value (`NULL` Customer Name) | Medium | `ORD-1005` | Non-null `customer_name` | `customer_name` is `NULL` |
| `BUG-003` | Missing Value (`NULL` Customer Name) | Medium | `ORD-1028` | Non-null `customer_name` | `customer_name` is `NULL` |
| `BUG-004` | Duplicate Order ID | High | `ORD-1012` | Appears 1 time | Appears 2 times |
| `BUG-005` | Duplicate Order ID | High | `ORD-1033` | Appears 1 time | Appears 2 times |
| `BUG-006` | Invalid Value (Negative Price) | High | `ORD-1019` | `unit_price > 0` and `quantity > 0` | `unit_price = -45.00` |
| `BUG-007` | Invalid Date Format | Medium | `ORD-1037` | `YYYY-MM-DD` format | `'10/02/2025'` |
| `BUG-008` | Missing Record in Target | Critical | `ORD-1049` | Present in `target_sales` | Missing from `target_sales` |
| `BUG-009` | Missing Record in Target | Critical | `ORD-1050` | Present in `target_sales` | Missing from `target_sales` |

### Downstream Count & Revenue Impacts (5 Findings)

| Bug ID | Issue Type | Severity | Expected Result | Actual Result |
| :--- | :--- | :--- | :--- | :--- |
| `BUG-001` | Distinct Order Count Mismatch | High | 50 unique `order_id`s | 48 unique `order_id`s (2 duplicates masked 2 missing rows) |
| `BUG-010` | Regional Sales Total Mismatch (East) | Critical | $794.00 | $614.00 (diff: -$180.00 from negative price on `ORD-1019`) |
| `BUG-011` | Regional Sales Total Mismatch (North) | Critical | $906.00 | $931.00 (diff: +$25.00 from duplicate `ORD-1033` minus missing `ORD-1049`) |
| `BUG-012` | Regional Sales Total Mismatch (South) | Critical | $949.00 | $869.00 (diff: -$80.00 from missing `ORD-1050`) |
| `BUG-013` | Regional Sales Total Mismatch (West) | Critical | $841.00 | $901.00 (diff: +$60.00 from duplicate `ORD-1012`) |

---

## Key QA Insight

Both `source_sales` and `target_sales` contain **50 total rows**, even though **2 orders were dropped** (`ORD-1049`, `ORD-1050`). Because **2 other orders were duplicated** (`ORD-1012`, `ORD-1033`), a naive `COUNT(*)` comparison passes silently. Pairing **distinct key counts**, **duplicate detection**, **`LEFT JOIN` completeness checks**, and **regional `SUM` reconciliation** exposes both the root causes and their exact revenue impact.
