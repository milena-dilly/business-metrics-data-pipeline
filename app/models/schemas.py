from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator


class SalesTransactionRecord(BaseModel):
    """Validated sales transaction record used in the curated layer."""

    transaction_id: str = Field(min_length=4)
    order_id: str = Field(min_length=4)
    customer_id: str = Field(min_length=4)
    order_date: datetime
    sales_channel: str
    region: str
    product_category: str
    product_sku: str
    quantity: int
    unit_price: Decimal
    discount_pct: Decimal
    payment_method: str
    order_status: str
    shipping_fee: Decimal
    revenue: Decimal

    model_config = ConfigDict(str_strip_whitespace=True)

    @field_validator("quantity")
    @classmethod
    def validate_quantity(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("quantity must be positive")
        return value

    @field_validator("discount_pct")
    @classmethod
    def validate_discount(cls, value: Decimal) -> Decimal:
        if value < 0 or value > 1:
            raise ValueError("discount_pct must be between 0 and 1")
        return value

    @field_validator("unit_price", "shipping_fee", "revenue")
    @classmethod
    def validate_monetary_amount(cls, value: Decimal) -> Decimal:
        if value < 0:
            raise ValueError("monetary values must be non-negative")
        return value


class DailySalesMetric(BaseModel):
    metric_date: date
    region: str
    sales_channel: str
    total_orders: int
    total_units: int
    gross_revenue: Decimal
    average_order_value: Decimal


class CustomerOrderMetric(BaseModel):
    customer_id: str
    total_orders: int
    total_revenue: Decimal
    average_order_value: Decimal
    last_order_date: datetime


def collect_validation_errors(model: type[BaseModel], records: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
    """Validate a list of dictionaries and collect serialized error messages."""

    valid_records: list[dict[str, Any]] = []
    errors: list[str] = []

    for index, record in enumerate(records):
        try:
            valid_records.append(model.model_validate(record).model_dump())
        except ValidationError as exc:
            errors.append(f"row={index} errors={exc.errors()}")

    return valid_records, errors
