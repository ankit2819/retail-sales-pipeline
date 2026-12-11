"""Validate and transform raw CSV rows into typed sales records."""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation

from retail_sales.extract import REQUIRED_COLUMNS
from retail_sales.models import Sale


def _parse_sale(row: dict[str, str | None], line_number: int) -> Sale:
    values = {
        column: (row.get(column) or "").strip()
        for column in REQUIRED_COLUMNS
    }

    try:
        for column, value in values.items():
            if not value:
                raise ValueError(f"{column} is required")

        sale_date = date.fromisoformat(values["sale_date"])
        quantity = int(values["quantity"])
        if quantity <= 0:
            raise ValueError("quantity must be a positive whole number")

        try:
            unit_price = Decimal(values["unit_price"])
        except InvalidOperation as error:
            raise ValueError("unit_price must be a valid number") from error
        if not unit_price.is_finite() or unit_price < 0:
            raise ValueError("unit_price must be a finite non-negative number")

        return Sale(
            transaction_id=values["transaction_id"],
            sale_date=sale_date,
            customer_id=values["customer_id"],
            product_id=values["product_id"],
            product_name=values["product_name"],
            category=values["category"],
            quantity=quantity,
            unit_price=unit_price,
            region=values["region"],
        )
    except ValueError as error:
        raise ValueError(f"CSV line {line_number}: {error}") from error


def transform_sales(rows: list[dict[str, str | None]]) -> list[Sale]:
    """Convert source values into typed records and enforce business rules."""
    sales: list[Sale] = []
    seen_lines: set[tuple[str, str]] = set()
    products: dict[str, tuple[str, str]] = {}

    for line_number, row in enumerate(rows, start=2):
        sale = _parse_sale(row, line_number)
        line_key = (sale.transaction_id, sale.product_id)
        if line_key in seen_lines:
            raise ValueError(
                f"CSV line {line_number}: duplicate transaction_id and "
                "product_id combination"
            )

        product = (sale.product_name, sale.category)
        previous_product = products.get(sale.product_id)
        if previous_product is not None and previous_product != product:
            raise ValueError(
                f"CSV line {line_number}: product_id maps to conflicting "
                "product_name or category"
            )

        seen_lines.add(line_key)
        products[sale.product_id] = product
        sales.append(sale)

    return sales
