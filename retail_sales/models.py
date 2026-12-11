"""Data models shared by the retail sales pipeline."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class Sale:
    transaction_id: str
    sale_date: date
    customer_id: str
    product_id: str
    product_name: str
    category: str
    quantity: int
    unit_price: Decimal
    region: str

    @property
    def total_amount(self) -> Decimal:
        return self.unit_price * self.quantity
