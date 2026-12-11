"""Extract raw sales records from CSV files."""

from __future__ import annotations

import csv
from pathlib import Path


REQUIRED_COLUMNS = (
    "transaction_id",
    "sale_date",
    "customer_id",
    "product_id",
    "product_name",
    "category",
    "quantity",
    "unit_price",
    "region",
)


def extract_sales(input_path: Path) -> list[dict[str, str | None]]:
    """Read source rows and verify the CSV has the required columns."""
    with input_path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        columns = set(reader.fieldnames or [])
        missing_columns = set(REQUIRED_COLUMNS) - columns
        if missing_columns:
            missing = ", ".join(sorted(missing_columns))
            raise ValueError(f"CSV is missing required columns: {missing}")

        rows = list(reader)

    if not rows:
        raise ValueError("CSV contains no sales rows")
    return rows
