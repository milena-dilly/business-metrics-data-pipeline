from __future__ import annotations

from decimal import Decimal
from typing import Any

import pandas as pd

from app.models.schemas import (
    CustomerOrderMetric,
    DailySalesMetric,
    SalesTransactionRecord,
    collect_validation_errors,
)
from app.utils.logger import get_logger


logger = get_logger(__name__)


class MetricsTransformer:
    """Transform raw transaction data into curated business metrics."""

    required_columns = {
        "transaction_id",
        "order_id",
        "customer_id",
        "order_date",
        "sales_channel",
        "region",
        "product_category",
        "product_sku",
        "quantity",
        "unit_price",
        "discount_pct",
        "payment_method",
        "order_status",
        "shipping_fee",
    }

    def run(self, raw_df: pd.DataFrame) -> dict[str, pd.DataFrame]:
        logger.info("Starting transformation pipeline", extra={"input_rows": len(raw_df)})
        self._ensure_required_columns(raw_df)

        clean_df = self._clean_and_normalize(raw_df)
        validated_transactions = self._validate_transactions(clean_df)
        daily_metrics = self._build_daily_metrics(validated_transactions)
        customer_metrics = self._build_customer_metrics(validated_transactions)

        logger.info(
            "Transformation pipeline completed",
            extra={
                "transactions_rows": len(validated_transactions),
                "daily_metrics_rows": len(daily_metrics),
                "customer_metrics_rows": len(customer_metrics),
            },
        )
        return {
            "transactions": validated_transactions,
            "daily_metrics": daily_metrics,
            "customer_metrics": customer_metrics,
        }

    def _ensure_required_columns(self, dataframe: pd.DataFrame) -> None:
        missing_columns = sorted(self.required_columns - set(dataframe.columns))
        if missing_columns:
            raise ValueError(f"Missing required columns: {missing_columns}")

    def _clean_and_normalize(self, dataframe: pd.DataFrame) -> pd.DataFrame:
        working_df = dataframe.copy()

        working_df.columns = [column.strip().lower() for column in working_df.columns]
        string_columns = [
            "transaction_id",
            "order_id",
            "customer_id",
            "sales_channel",
            "region",
            "product_category",
            "product_sku",
            "payment_method",
            "order_status",
        ]
        for column in string_columns:
            working_df[column] = (
                working_df[column]
                .fillna("unknown")
                .astype(str)
                .str.strip()
                .str.lower()
                .str.replace(" ", "_", regex=False)
            )

        working_df["order_date"] = pd.to_datetime(working_df["order_date"], errors="coerce")
        working_df["quantity"] = pd.to_numeric(working_df["quantity"], errors="coerce").fillna(0).astype(int)
        working_df["unit_price"] = pd.to_numeric(working_df["unit_price"], errors="coerce").fillna(0.0)
        working_df["discount_pct"] = pd.to_numeric(working_df["discount_pct"], errors="coerce").fillna(0.0)
        working_df["shipping_fee"] = pd.to_numeric(working_df["shipping_fee"], errors="coerce").fillna(0.0)

        working_df["discount_pct"] = working_df["discount_pct"].clip(lower=0.0, upper=1.0)
        working_df["gross_sales"] = working_df["quantity"] * working_df["unit_price"]
        working_df["discount_amount"] = working_df["gross_sales"] * working_df["discount_pct"]
        working_df["revenue"] = (
            working_df["gross_sales"] - working_df["discount_amount"] + working_df["shipping_fee"]
        ).round(2)

        before_dedup = len(working_df)
        working_df = working_df.drop_duplicates(subset=["transaction_id"])
        logger.info(
            "Normalization completed",
            extra={
                "rows_before_dedup": before_dedup,
                "rows_after_dedup": len(working_df),
                "null_order_dates": int(working_df["order_date"].isna().sum()),
            },
        )
        return working_df

    def _validate_transactions(self, dataframe: pd.DataFrame) -> pd.DataFrame:
        valid_records, validation_errors = collect_validation_errors(
            SalesTransactionRecord,
            dataframe[
                [
                    "transaction_id",
                    "order_id",
                    "customer_id",
                    "order_date",
                    "sales_channel",
                    "region",
                    "product_category",
                    "product_sku",
                    "quantity",
                    "unit_price",
                    "discount_pct",
                    "payment_method",
                    "order_status",
                    "shipping_fee",
                    "revenue",
                ]
            ].to_dict(orient="records"),
        )

        for error in validation_errors:
            logger.error("Transaction validation failed", extra={"validation_error": error})

        validated_df = pd.DataFrame(valid_records)
        if validated_df.empty:
            raise ValueError("No valid transaction records available after validation")

        rejected_rows = len(dataframe) - len(validated_df)
        logger.info(
            "Transaction validation completed",
            extra={"valid_rows": len(validated_df), "rejected_rows": rejected_rows},
        )
        return validated_df

    def _build_daily_metrics(self, dataframe: pd.DataFrame) -> pd.DataFrame:
        metrics_df = dataframe.copy()
        metrics_df["metric_date"] = pd.to_datetime(metrics_df["order_date"]).dt.date

        grouped = (
            metrics_df.groupby(["metric_date", "region", "sales_channel"], as_index=False)
            .agg(
                total_orders=("order_id", "nunique"),
                total_units=("quantity", "sum"),
                gross_revenue=("revenue", "sum"),
            )
        )
        grouped["average_order_value"] = (grouped["gross_revenue"] / grouped["total_orders"]).round(2)

        valid_records, validation_errors = collect_validation_errors(
            DailySalesMetric,
            grouped.to_dict(orient="records"),
        )
        for error in validation_errors:
            logger.error("Daily metric validation failed", extra={"validation_error": error})
        return pd.DataFrame(valid_records)

    def _build_customer_metrics(self, dataframe: pd.DataFrame) -> pd.DataFrame:
        grouped = (
            dataframe.groupby("customer_id", as_index=False)
            .agg(
                total_orders=("order_id", "nunique"),
                total_revenue=("revenue", "sum"),
                last_order_date=("order_date", "max"),
            )
        )
        grouped["average_order_value"] = (grouped["total_revenue"] / grouped["total_orders"]).round(2)
        grouped = grouped[
            ["customer_id", "total_orders", "total_revenue", "average_order_value", "last_order_date"]
        ]

        valid_records, validation_errors = collect_validation_errors(
            CustomerOrderMetric,
            grouped.to_dict(orient="records"),
        )
        for error in validation_errors:
            logger.error("Customer metric validation failed", extra={"validation_error": error})
        return pd.DataFrame(valid_records)


def calculate_summary_stats(transformed: dict[str, pd.DataFrame]) -> dict[str, Any]:
    """Produce small summary stats that can be logged or printed by the runner."""

    transactions = transformed["transactions"]
    total_revenue = Decimal(str(transactions["revenue"].sum())).quantize(Decimal("0.01"))
    total_orders = int(transactions["order_id"].nunique())
    average_order_value = (total_revenue / Decimal(total_orders)).quantize(Decimal("0.01"))

    return {
        "total_transactions": int(len(transactions)),
        "total_orders": total_orders,
        "total_revenue": str(total_revenue),
        "average_order_value": str(average_order_value),
    }
