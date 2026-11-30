# Retail Sales Data Quality & SQL Testing Project

A lightweight, beginner-friendly **Data Quality (QA) & ETL Validation** project built with plain **SQL**, **SQLite**, and **Python** (standard library only — zero external packages required).

## Project Goal

Simulate a real-world data pipeline check where retail sales data is loaded from a **source file** (`raw_sales_source.csv`) into a **target reporting file** (`target_sales_report.csv`), and validate the loaded data using automated SQL checks to catch:

- Hidden row-count discrepancies (distinct key count vs. total row count)
- Missing values (`NULL`s)
- Duplicate primary keys (`order_id`)
- Invalid business values (negative prices or quantities)
- Non-standard date formats
- Dropped / missing records between source and target
- Regional revenue mismatches caused by upstream data defects

## Folder Structure

```text
.
├── data/
│   ├── raw_sales_source.csv        # 50 clean retail sales orders (ORD-1001 to ORD-1050)
│   └── target_sales_report.csv     # Simulated post-load file with 8 planted data bugs
├── sql/
│   └── data_quality_checks.sql     # 7 documented SQL validation queries
├── reports/
│   └── qa_bug_report.csv           # Auto-generated CSV defect log
├── load_to_sqlite.py               # Loads both CSVs into sales_qa.db
├── run_qa_checks.py                # Runs all SQL checks, prints PASS/FAIL, exports CSV report
├── sales_qa.db                     # Local SQLite database (created by load_to_sqlite.py)
└── README.md
```

## How to Run

**Prerequisites:** Python 3.8+ (uses only built-in `csv`, `sqlite3`, and `pathlib` modules).

1. **Load the CSV files into SQLite:**
   ```bash
   python load_to_sqlite.py
   ```
   Creates `sales_qa.db` with two tables: `source_sales` and `target_sales`.

2. **Run the automated SQL QA checks:**
   ```bash
   python run_qa_checks.py
   ```
   Executes every query from `sql/data_quality_checks.sql`, prints a clear `PASS` / `FAIL` summary in the terminal, and generates `reports/qa_bug_report.csv`.

## Summary of Bugs Caught

Running `run_qa_checks.py` flags **7 failed checks** and logs **13 defects** in `reports/qa_bug_report.csv` — the **8 root-cause data bugs** plus **5 downstream count/reconciliation impacts**:

### Root-Cause Data Defects (8 Planted Bugs)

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

### Downstream Count & Revenue Reconciliation Impacts (5 Findings)

| Bug ID | Issue Type | Severity | Expected Result | Actual Result |
| :--- | :--- | :--- | :--- | :--- |
| `BUG-001` | Distinct Order Count Mismatch | High | 50 unique `order_id`s | 48 unique `order_id`s (2 duplicates masked 2 missing rows) |
| `BUG-010` | Regional Sales Total Mismatch (East) | Critical | $794.00 | $614.00 (diff: -$180.00 from negative price on `ORD-1019`) |
| `BUG-011` | Regional Sales Total Mismatch (North) | Critical | $906.00 | $931.00 (diff: +$25.00 from duplicate `ORD-1033` minus missing `ORD-1049`) |
| `BUG-012` | Regional Sales Total Mismatch (South) | Critical | $949.00 | $869.00 (diff: -$80.00 from missing `ORD-1050`) |
| `BUG-013` | Regional Sales Total Mismatch (West) | Critical | $841.00 | $901.00 (diff: +$60.00 from duplicate `ORD-1012`) |

## Key QA Takeaway

Notice that **both tables have 50 total rows**, even though **2 orders are missing** (`ORD-1049`, `ORD-1050`). Because **2 other orders were duplicated** (`ORD-1012`, `ORD-1033`), a basic total-row-count check alone would have looked green. Combining **distinct key counts**, **duplicate detection**, **missing-record `LEFT JOIN`s**, and **regional `SUM` reconciliation** exposes both the root causes and their exact financial impact.
