import csv
import sqlite3
import tempfile
import unittest
from pathlib import Path

from retail_sales.extract import extract_sales
from retail_sales.load import load_sales
from retail_sales.transform import transform_sales


FIELDS = [
    "transaction_id",
    "sale_date",
    "customer_id",
    "product_id",
    "product_name",
    "category",
    "quantity",
    "unit_price",
    "region",
]


class RetailSalesEtlTests(unittest.TestCase):
    def write_csv(self, path: Path, rows: list[dict[str, str]]) -> None:
        with path.open("w", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)

    def sample_row(self, **overrides: str) -> dict[str, str]:
        row = {
            "transaction_id": "T1",
            "sale_date": "2026-01-03",
            "customer_id": "C1",
            "product_id": "P1",
            "product_name": "Mouse",
            "category": "Electronics",
            "quantity": "2",
            "unit_price": "10.25",
            "region": "West",
        }
        row.update(overrides)
        return row

    def test_loads_star_schema_and_replaces_previous_data(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            input_path = root / "sales.csv"
            database_path = root / "warehouse.db"
            self.write_csv(input_path, [self.sample_row()])

            sales = transform_sales(extract_sales(input_path))
            self.assertEqual(load_sales(sales, database_path), (1, 20.50))

            with sqlite3.connect(database_path) as connection:
                fact = connection.execute(
                    "SELECT transaction_id, quantity, total_amount FROM fact_sales"
                ).fetchone()
                self.assertEqual(fact, ("T1", 2, 20.5))
                self.assertEqual(
                    connection.execute("SELECT COUNT(*) FROM dim_product").fetchone()[0],
                    1,
                )

            self.write_csv(
                input_path,
                [self.sample_row(transaction_id="T2", product_id="P2")],
            )
            load_sales(transform_sales(extract_sales(input_path)), database_path)
            with sqlite3.connect(database_path) as connection:
                self.assertEqual(
                    connection.execute(
                        "SELECT transaction_id FROM fact_sales"
                    ).fetchall(),
                    [("T2",)],
                )

    def test_invalid_csv_is_rejected_with_line_number(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "sales.csv"
            self.write_csv(input_path, [self.sample_row(quantity="0")])

            with self.assertRaisesRegex(ValueError, "CSV line 2: quantity"):
                transform_sales(extract_sales(input_path))

    def test_duplicate_sales_line_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "sales.csv"
            self.write_csv(
                input_path,
                [self.sample_row(), self.sample_row(unit_price="12.00")],
            )

            with self.assertRaisesRegex(ValueError, "duplicate transaction_id"):
                transform_sales(extract_sales(input_path))


if __name__ == "__main__":
    unittest.main()
