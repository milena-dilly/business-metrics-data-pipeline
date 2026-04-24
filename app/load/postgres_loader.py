from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine

from app.utils.config import Settings
from app.utils.logger import get_logger


logger = get_logger(__name__)


@dataclass(slots=True)
class PostgresLoader:
    """Persist raw and curated dataframes to PostgreSQL."""

    engine: Engine
    settings: Settings

    def load(self, raw_df: pd.DataFrame, transformed: dict[str, pd.DataFrame]) -> None:
        logger.info("Starting database load")
        with self.engine.begin() as connection:
            connection.execute(text(f"CREATE SCHEMA IF NOT EXISTS {self.settings.raw_schema}"))
            connection.execute(text(f"CREATE SCHEMA IF NOT EXISTS {self.settings.analytics_schema}"))

        self._load_dataframe(raw_df, "sales_transactions_raw", self.settings.raw_schema, if_exists="replace")
        self._load_dataframe(
            transformed["transactions"],
            "sales_transactions_curated",
            self.settings.analytics_schema,
            if_exists="replace",
        )
        self._load_dataframe(
            transformed["daily_metrics"],
            "daily_sales_metrics",
            self.settings.analytics_schema,
            if_exists="replace",
        )
        self._load_dataframe(
            transformed["customer_metrics"],
            "customer_order_metrics",
            self.settings.analytics_schema,
            if_exists="replace",
        )
        logger.info("Database load completed successfully")

    def _load_dataframe(
        self,
        dataframe: pd.DataFrame,
        table_name: str,
        schema_name: str,
        if_exists: str,
    ) -> None:
        logger.info(
            "Writing dataframe to PostgreSQL",
            extra={"schema": schema_name, "table": table_name, "rows": len(dataframe)},
        )
        dataframe.to_sql(
            name=table_name,
            con=self.engine,
            schema=schema_name,
            if_exists=if_exists,
            index=False,
            method="multi",
            chunksize=1000,
        )
