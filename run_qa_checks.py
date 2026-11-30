"""
run_qa_checks.py
----------------
Reads all SQL data quality queries from sql/data_quality_checks.sql, runs them
against sales_qa.db, prints clear PASS/FAIL results in the terminal, and
exports every defect found to reports/qa_bug_report.csv.

Uses only Python's built-in libraries (csv, sqlite3, pathlib).
"""

import csv
import sqlite3
from pathlib import Path

# Set file paths relative to this script's folder
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "sales_qa.db"
SQL_FILE = BASE_DIR / "sql" / "data_quality_checks.sql"
REPORT_DIR = BASE_DIR / "reports"
REPORT_CSV = REPORT_DIR / "qa_bug_report.csv"


def load_sql_checks(sql_file_path):
    """
    Read sql/data_quality_checks.sql and split it into individual checks
    using the '-- CHECK: <id> | <title>' header comments.

    Returns a list of dictionaries:
      [{"id": "...", "title": "...", "sql": "..."}, ...]
    """
    checks = []
    current_check = None
    sql_lines = []

    with open(sql_file_path, mode="r", encoding="utf-8") as file:
        for raw_line in file:
            line = raw_line.rstrip("\n")
            stripped = line.strip()

            if stripped.startswith("-- CHECK:"):
                # Save the previous check before starting a new one
                if current_check is not None:
                    current_check["sql"] = "\n".join(sql_lines).strip()
                    checks.append(current_check)

                # Parse "-- CHECK: check_id | Check Title"
                header_text = stripped.replace("-- CHECK:", "", 1).strip()
                check_id, check_title = [part.strip() for part in header_text.split("|", 1)]
                current_check = {"id": check_id, "title": check_title, "sql": ""}
                sql_lines = []
            elif current_check is not None:
                # Skip comment-only lines so only clean SQL stays in the query
                if not stripped.startswith("--"):
                    sql_lines.append(line)

    # Save the final check in the file
    if current_check is not None:
        current_check["sql"] = "\n".join(sql_lines).strip()
        checks.append(current_check)

    return checks


def format_currency_diff(amount):
    """Format signed dollar differences cleanly (e.g., -$180.00, +$25.00, $0.00)."""
    if amount > 0:
        return f"+${amount:.2f}"
    if amount < 0:
        return f"-${abs(amount):.2f}"
    return "$0.00"


def evaluate_check(check_id, rows):
    """
    Inspect the rows returned by a SQL check and decide PASS or FAIL.

    Returns:
      status   -> "PASS" or "FAIL"
      details  -> list of plain-English lines to print in the terminal
      defects  -> list of defect dicts to write into reports/qa_bug_report.csv
    """
    details = []
    defects = []

    if check_id == "row_count_comparison":
        row = rows[0]
        src_total = row["source_total_rows"]
        tgt_total = row["target_total_rows"]
        src_distinct = row["source_distinct_orders"]
        tgt_distinct = row["target_distinct_orders"]

        details.append(f"Total rows      -> Source: {src_total} | Target: {tgt_total}")
        details.append(f"Distinct orders -> Source: {src_distinct} | Target: {tgt_distinct}")

        if src_total == tgt_total and src_distinct == tgt_distinct:
            return "PASS", details, defects

        if src_total != tgt_total:
            defects.append({
                "Issue Type": "Row Count Mismatch",
                "Severity": "High",
                "Expected Result": f"Target total rows should equal source ({src_total})",
                "Actual Result": f"Target has {tgt_total} total rows",
            })

        if src_distinct != tgt_distinct:
            details.append(
                "Note: Total rows matched only because duplicate rows masked missing rows!"
                if src_total == tgt_total
                else "Distinct order counts also do not match."
            )
            defects.append({
                "Issue Type": "Distinct Order Count Mismatch",
                "Severity": "High",
                "Expected Result": f"Target should have {src_distinct} unique order_ids",
                "Actual Result": f"Target has {tgt_distinct} unique order_ids (duplicates masked missing rows)",
            })
        return "FAIL", details, defects

    if check_id == "missing_customer_names":
        if not rows:
            details.append("No NULL customer_name values found in target_sales.")
            return "PASS", details, defects

        for row in rows:
            details.append(
                f"Order {row['order_id']} ({row['region']} - {row['product']}): customer_name is NULL"
            )
            defects.append({
                "Issue Type": "Missing Value (NULL Customer Name)",
                "Severity": "Medium",
                "Expected Result": f"Order {row['order_id']} should have a non-null customer_name",
                "Actual Result": f"Order {row['order_id']} has customer_name = NULL",
            })
        return "FAIL", details, defects

    if check_id == "duplicate_order_ids":
        if not rows:
            details.append("No duplicate order_id values found in target_sales.")
            return "PASS", details, defects

        for row in rows:
            details.append(
                f"Order {row['order_id']} appears {row['duplicate_count']} times in target_sales"
            )
            defects.append({
                "Issue Type": "Duplicate Order ID",
                "Severity": "High",
                "Expected Result": f"Order {row['order_id']} should appear exactly 1 time",
                "Actual Result": f"Order {row['order_id']} appears {row['duplicate_count']} times",
            })
        return "FAIL", details, defects

    if check_id == "invalid_price_or_quantity":
        if not rows:
            details.append("All rows have valid positive unit_price and quantity.")
            return "PASS", details, defects

        for row in rows:
            details.append(
                f"Order {row['order_id']} ({row['product']}): "
                f"quantity={row['quantity']}, unit_price={row['unit_price']:.2f}"
            )
            defects.append({
                "Issue Type": "Invalid Value (Negative/Zero Price or Quantity)",
                "Severity": "High",
                "Expected Result": f"Order {row['order_id']} should have unit_price > 0 and quantity > 0",
                "Actual Result": (
                    f"Order {row['order_id']} has quantity={row['quantity']} "
                    f"and unit_price={row['unit_price']:.2f}"
                ),
            })
        return "FAIL", details, defects

    if check_id == "invalid_date_format":
        if not rows:
            details.append("All order_date values follow the YYYY-MM-DD format.")
            return "PASS", details, defects

        for row in rows:
            details.append(
                f"Order {row['order_id']} ({row['customer_name']}): "
                f"invalid order_date '{row['order_date']}'"
            )
            defects.append({
                "Issue Type": "Invalid Date Format",
                "Severity": "Medium",
                "Expected Result": f"Order {row['order_id']} order_date should follow YYYY-MM-DD format",
                "Actual Result": f"Order {row['order_id']} has order_date = '{row['order_date']}'",
            })
        return "FAIL", details, defects

    if check_id == "missing_target_records":
        if not rows:
            details.append("All source orders are present in target_sales.")
            return "PASS", details, defects

        for row in rows:
            details.append(
                f"Order {row['order_id']} ({row['customer_name']}, {row['region']}, "
                f"${row['total_amount']:.2f}) is missing from target_sales"
            )
            defects.append({
                "Issue Type": "Missing Record in Target",
                "Severity": "Critical",
                "Expected Result": f"Order {row['order_id']} from source_sales should exist in target_sales",
                "Actual Result": f"Order {row['order_id']} is missing from target_sales",
            })
        return "FAIL", details, defects

    if check_id == "total_sales_by_region":
        mismatches = 0
        for row in rows:
            region = row["region"]
            src_total = row["source_total_sales"]
            tgt_total = row["target_total_sales"]
            diff = row["difference"]
            status_tag = "OK" if diff == 0 else "MISMATCH"
            formatted_diff = format_currency_diff(diff)
            details.append(
                f"{region:<6} -> Source: ${src_total:>7.2f} | "
                f"Target: ${tgt_total:>7.2f} | Diff: {formatted_diff:>8} [{status_tag}]"
            )
            if diff != 0:
                mismatches += 1
                defects.append({
                    "Issue Type": "Regional Sales Total Mismatch",
                    "Severity": "Critical",
                    "Expected Result": f"{region} region total sales should equal ${src_total:.2f}",
                    "Actual Result": (
                        f"{region} region total sales is ${tgt_total:.2f} "
                        f"(difference of {formatted_diff})"
                    ),
                })

        return ("PASS" if mismatches == 0 else "FAIL"), details, defects

    return "PASS", ["Check ran successfully."], defects


def export_bug_report(all_defects, output_csv_path):
    """Write all collected defects into reports/qa_bug_report.csv with Bug IDs."""
    output_csv_path.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "Bug ID",
        "Issue Type",
        "Severity",
        "Expected Result",
        "Actual Result",
    ]

    with open(output_csv_path, mode="w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()

        for index, defect in enumerate(all_defects, start=1):
            writer.writerow({
                "Bug ID": f"BUG-{index:03d}",
                "Issue Type": defect["Issue Type"],
                "Severity": defect["Severity"],
                "Expected Result": defect["Expected Result"],
                "Actual Result": defect["Actual Result"],
            })


def main():
    if not DB_PATH.exists():
        print("Error: sales_qa.db not found. Please run 'python load_to_sqlite.py' first.")
        return

    checks = load_sql_checks(SQL_FILE)
    all_defects = []
    passed_count = 0
    failed_count = 0

    print("=" * 72)
    print("DATA QUALITY & SQL TESTING REPORT")
    print("=" * 72)

    with sqlite3.connect(DB_PATH) as conn:
        # sqlite3.Row lets us access columns by name (e.g., row["order_id"])
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        for number, check in enumerate(checks, start=1):
            cursor.execute(check["sql"])
            rows = cursor.fetchall()

            status, details, defects = evaluate_check(check["id"], rows)
            if status == "PASS":
                passed_count += 1
            else:
                failed_count += 1

            all_defects.extend(defects)

            print(f"\n[{status}] Check {number}: {check['title']}")
            for detail_line in details:
                print(f"       {detail_line}")

    export_bug_report(all_defects, REPORT_CSV)

    print("\n" + "=" * 72)
    print("SUMMARY")
    print("=" * 72)
    print(f"Checks Run    : {len(checks)}")
    print(f"Checks Passed : {passed_count}")
    print(f"Checks Failed : {failed_count}")
    print(f"Defects Logged: {len(all_defects)}")
    print(f"Bug Report    : {REPORT_CSV.relative_to(BASE_DIR)}")
    print("=" * 72)


if __name__ == "__main__":
    main()
