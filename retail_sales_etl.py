"""Command-line entry point for the retail sales ETL pipeline."""

from __future__ import annotations

import argparse
import logging
import sqlite3
from pathlib import Path

from retail_sales.extract import extract_sales
from retail_sales.load import load_sales
from retail_sales.transform import transform_sales


LOGGER = logging.getLogger(__name__)


def main() -> int:
    """Run the extract, transform, and load stages."""
    parser = argparse.ArgumentParser(
        description="Validate retail sales data and load a SQLite warehouse."
    )
    parser.add_argument("--input", type=Path, required=True, help="Path to source CSV")
    parser.add_argument(
        "--database",
        type=Path,
        default=Path("data/retail_sales.db"),
        help="Path to SQLite warehouse (default: data/retail_sales.db)",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    try:
        rows = extract_sales(args.input)
        sales = transform_sales(rows)
        row_count, total_amount = load_sales(sales, args.database)
    except (OSError, ValueError, sqlite3.Error) as error:
        LOGGER.error("ETL failed: %s", error)
        return 1

    LOGGER.info(
        "Loaded %d sales lines into %s (total sales: %.2f)",
        row_count,
        args.database,
        total_amount,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
