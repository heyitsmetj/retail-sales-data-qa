"""
load_to_sqlite.py
-----------------
Reads the source and target CSV files from the data/ folder and loads them
into a local SQLite database called sales_qa.db.

Tables created:
  1. source_sales  -> loaded from data/raw_sales_source.csv
  2. target_sales  -> loaded from data/target_sales_report.csv

Uses only Python's built-in libraries (csv, sqlite3, pathlib).
"""

import csv
import sqlite3
from pathlib import Path

# Set file paths relative to this script's folder
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = BASE_DIR / "sales_qa.db"

SOURCE_CSV = DATA_DIR / "raw_sales_source.csv"
TARGET_CSV = DATA_DIR / "target_sales_report.csv"


def clean_text(value):
    """
    Convert blank CSV values ("") into Python None so SQLite saves them
    as real SQL NULL values (needed for IS NULL data quality checks).
    """
    if value is None:
        return None
    stripped = value.strip()
    return stripped if stripped != "" else None


def clean_int(value):
    """Convert text to an integer, or return None if the cell is blank."""
    text = clean_text(value)
    return int(text) if text is not None else None


def clean_float(value):
    """Convert text to a decimal number, or return None if the cell is blank."""
    text = clean_text(value)
    return float(text) if text is not None else None


def create_tables(cursor):
    """
    Drop old tables (if they exist) and create fresh tables for a clean run.
    Note: We do NOT put a PRIMARY KEY on target_sales.order_id because we
    want duplicate Order IDs to load so our SQL QA checks can catch them.
    """
    cursor.execute("DROP TABLE IF EXISTS source_sales;")
    cursor.execute("DROP TABLE IF EXISTS target_sales;")

    table_schema = """
        order_id      TEXT,
        order_date    TEXT,
        customer_name TEXT,
        region        TEXT,
        product       TEXT,
        quantity      INTEGER,
        unit_price    REAL,
        total_amount  REAL
    """

    cursor.execute(f"CREATE TABLE source_sales ({table_schema});")
    cursor.execute(f"CREATE TABLE target_sales ({table_schema});")


def load_csv_into_table(cursor, csv_path, table_name):
    """Read every row from a CSV file and insert it into the given SQLite table."""
    insert_sql = f"""
        INSERT INTO {table_name} (
            order_id,
            order_date,
            customer_name,
            region,
            product,
            quantity,
            unit_price,
            total_amount
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?);
    """

    rows_loaded = 0
    with open(csv_path, mode="r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        for row in reader:
            record = (
                clean_text(row["order_id"]),
                clean_text(row["order_date"]),
                clean_text(row["customer_name"]),
                clean_text(row["region"]),
                clean_text(row["product"]),
                clean_int(row["quantity"]),
                clean_float(row["unit_price"]),
                clean_float(row["total_amount"]),
            )
            cursor.execute(insert_sql, record)
            rows_loaded += 1

    return rows_loaded


def main():
    print("Loading retail sales CSV files into SQLite...")

    # Connect to (or create) sales_qa.db
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()

        create_tables(cursor)

        source_count = load_csv_into_table(cursor, SOURCE_CSV, "source_sales")
        target_count = load_csv_into_table(cursor, TARGET_CSV, "target_sales")

        conn.commit()

    print(f"Done! Database created at: {DB_PATH.name}")
    print(f"  - source_sales loaded: {source_count} rows")
    print(f"  - target_sales loaded: {target_count} rows")


if __name__ == "__main__":
    main()
