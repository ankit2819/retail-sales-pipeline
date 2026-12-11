"""Load transformed sales records into the SQLite warehouse."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from decimal import Decimal
from pathlib import Path

from retail_sales.models import Sale


SCHEMA_PATH = Path(__file__).parent / "sql" / "schema.sql"


def _refresh_dimensions(connection: sqlite3.Connection, sales: list[Sale]) -> None:
    dates = sorted({sale.sale_date for sale in sales})
    connection.executemany(
        "INSERT INTO dim_date (date_key, year, month, day) VALUES (?, ?, ?, ?)",
        [
            (sale_date.isoformat(), sale_date.year, sale_date.month, sale_date.day)
            for sale_date in dates
        ],
    )

    customer_ids = sorted({sale.customer_id for sale in sales})
    connection.executemany(
        "INSERT INTO dim_customer (customer_id) VALUES (?)",
        [(customer_id,) for customer_id in customer_ids],
    )

    products = {
        sale.product_id: (sale.product_name, sale.category) for sale in sales
    }
    connection.executemany(
        """
        INSERT INTO dim_product (product_id, product_name, category)
        VALUES (?, ?, ?)
        """,
        [
            (product_id, name, category)
            for product_id, (name, category) in sorted(products.items())
        ],
    )


def _insert_fact_sales(connection: sqlite3.Connection, sales: list[Sale]) -> None:
    connection.executemany(
        """
        INSERT INTO fact_sales (
            transaction_id, date_key, customer_id, product_id,
            quantity, unit_price, total_amount, region
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                sale.transaction_id,
                sale.sale_date.isoformat(),
                sale.customer_id,
                sale.product_id,
                sale.quantity,
                float(sale.unit_price),
                float(sale.total_amount),
                sale.region,
            )
            for sale in sales
        ],
    )


def load_sales(sales: list[Sale], database_path: Path) -> tuple[int, Decimal]:
    """Atomically replace warehouse contents with validated sales."""
    database_path.parent.mkdir(parents=True, exist_ok=True)
    total_amount = sum((sale.total_amount for sale in sales), Decimal("0"))
    schema = SCHEMA_PATH.read_text(encoding="utf-8")

    with closing(sqlite3.connect(database_path)) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        with connection:
            connection.executescript(schema)
            connection.execute("DELETE FROM fact_sales")
            connection.execute("DELETE FROM dim_date")
            connection.execute("DELETE FROM dim_customer")
            connection.execute("DELETE FROM dim_product")
            _refresh_dimensions(connection, sales)
            _insert_fact_sales(connection, sales)

    return len(sales), total_amount
