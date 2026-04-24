from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from app.utils.logger import get_logger


logger = get_logger(__name__)


@dataclass(slots=True)
class APIExtractor:
    """Simulated API extractor to demonstrate future extensibility."""

    endpoint_name: str = "orders_snapshot"

    def extract(self) -> pd.DataFrame:
        logger.info(
            "Simulating API extraction",
            extra={"endpoint_name": self.endpoint_name},
        )
        records = [
            {
                "transaction_id": "TXN-2001",
                "order_id": "ORD-9001",
                "customer_id": "CUST-120",
                "order_date": "2026-04-20T14:30:00",
                "sales_channel": "marketplace",
                "region": "West",
                "product_category": "Office Supplies",
                "product_sku": "OFF-4102",
                "quantity": 5,
                "unit_price": 28.50,
                "discount_pct": 0.10,
                "payment_method": "credit_card",
                "order_status": "completed",
                "shipping_fee": 6.99,
            }
        ]
        return pd.DataFrame.from_records(records)
