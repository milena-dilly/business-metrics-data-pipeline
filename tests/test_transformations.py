from __future__ import annotations

from decimal import Decimal

import pandas as pd

from app.transform.metrics_pipeline import MetricsTransformer, calculate_summary_stats


def test_transformer_builds_revenue_and_metrics() -> None:
    raw_df = pd.DataFrame(
        [
            {
                "transaction_id": "TXN-1",
                "order_id": "ORD-1",
                "customer_id": "CUST-1",
                "order_date": "2026-04-01 09:15:00",
                "sales_channel": "Online",
                "region": "North",
                "product_category": "Electronics",
                "product_sku": "ELX-1001",
                "quantity": 2,
                "unit_price": 100.0,
                "discount_pct": 0.10,
                "payment_method": "credit_card",
                "order_status": "completed",
                "shipping_fee": 5.0,
            },
            {
                "transaction_id": "TXN-2",
                "order_id": "ORD-2",
                "customer_id": "CUST-1",
                "order_date": "2026-04-01 10:15:00",
                "sales_channel": "Online",
                "region": "North",
                "product_category": "Office Supplies",
                "product_sku": "OFF-2001",
                "quantity": 1,
                "unit_price": 50.0,
                "discount_pct": 0.0,
                "payment_method": "credit_card",
                "order_status": "completed",
                "shipping_fee": 0.0,
            },
        ]
    )

    transformed = MetricsTransformer().run(raw_df)
    transactions = transformed["transactions"]
    daily_metrics = transformed["daily_metrics"]
    customer_metrics = transformed["customer_metrics"]
    summary = calculate_summary_stats(transformed)

    assert list(transactions["revenue"]) == [Decimal("185.0"), Decimal("50.0")]
    assert int(daily_metrics.loc[0, "total_orders"]) == 2
    assert daily_metrics.loc[0, "gross_revenue"] == Decimal("235.0")
    assert customer_metrics.loc[0, "average_order_value"] == Decimal("117.5")
    assert summary["total_revenue"] == "235.00"


def test_transformer_rejects_invalid_rows() -> None:
    raw_df = pd.DataFrame(
        [
            {
                "transaction_id": "TXN-1",
                "order_id": "ORD-1",
                "customer_id": "CUST-1",
                "order_date": "2026-04-01 09:15:00",
                "sales_channel": "Online",
                "region": "North",
                "product_category": "Electronics",
                "product_sku": "ELX-1001",
                "quantity": 2,
                "unit_price": 100.0,
                "discount_pct": 0.10,
                "payment_method": "credit_card",
                "order_status": "completed",
                "shipping_fee": 5.0,
            },
            {
                "transaction_id": "TXN-2",
                "order_id": "ORD-2",
                "customer_id": "CUST-2",
                "order_date": None,
                "sales_channel": "Online",
                "region": "North",
                "product_category": "Electronics",
                "product_sku": "ELX-1002",
                "quantity": 0,
                "unit_price": 50.0,
                "discount_pct": 0.0,
                "payment_method": "credit_card",
                "order_status": "completed",
                "shipping_fee": 0.0,
            },
        ]
    )

    transformed = MetricsTransformer().run(raw_df)
    assert len(transformed["transactions"]) == 1
