"""Unit tests verifying SQL QA checks on both defective and clean datasets."""

import sqlite3
import unittest

import load_to_sqlite
import run_qa_checks


class TestRetailSalesQAChecks(unittest.TestCase):
    def _run_suite_against_csvs(self, source_csv, target_csv):
        conn = sqlite3.connect(":memory:")
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            load_to_sqlite.create_tables(cursor)
            load_to_sqlite.load_csv_into_table(cursor, source_csv, "source_sales")
            load_to_sqlite.load_csv_into_table(cursor, target_csv, "target_sales")
            conn.commit()

            checks = run_qa_checks.load_sql_checks(run_qa_checks.SQL_FILE)
            results = {}
            all_defects = []
            for check in checks:
                cursor.execute(check["sql"])
                status, _, defects = run_qa_checks.evaluate_check(check["id"], cursor.fetchall())
                results[check["id"]] = (status, defects)
                all_defects.extend(defects)

            return results, all_defects
        finally:
            conn.close()

    def test_catches_all_simulated_pipeline_defects(self):
        results, all_defects = self._run_suite_against_csvs(
            load_to_sqlite.SOURCE_CSV,
            load_to_sqlite.TARGET_CSV,
        )

        self.assertEqual(len(results), 7)
        for check_id, (status, _) in results.items():
            self.assertEqual(status, "FAIL", f"Expected {check_id} to FAIL on defective target")

        self.assertEqual(len(all_defects), 13)
        self.assertEqual(len(results["missing_customer_names"][1]), 2)
        self.assertEqual(len(results["duplicate_order_ids"][1]), 2)
        self.assertEqual(len(results["invalid_price_or_quantity"][1]), 1)
        self.assertEqual(len(results["invalid_date_format"][1]), 1)
        self.assertEqual(len(results["missing_target_records"][1]), 2)
        self.assertEqual(len(results["total_sales_by_region"][1]), 4)

        east_defect = results["total_sales_by_region"][1][0]
        self.assertIn("-$180.00", east_defect["Actual Result"])
        self.assertNotIn("$-", east_defect["Actual Result"])

    def test_zero_false_positives_on_clean_data(self):
        results, all_defects = self._run_suite_against_csvs(
            load_to_sqlite.SOURCE_CSV,
            load_to_sqlite.SOURCE_CSV,
        )

        self.assertEqual(len(results), 7)
        for check_id, (status, defects) in results.items():
            self.assertEqual(status, "PASS", f"Expected {check_id} to PASS on clean data")
            self.assertEqual(defects, [])

        self.assertEqual(all_defects, [])


if __name__ == "__main__":
    unittest.main()
