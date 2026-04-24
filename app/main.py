from __future__ import annotations

import argparse
from pathlib import Path

from app.extract.api_extractor import APIExtractor
from app.extract.csv_extractor import CSVExtractor
from app.load.postgres_loader import PostgresLoader
from app.transform.metrics_pipeline import MetricsTransformer, calculate_summary_stats
from app.utils.config import get_settings
from app.utils.db import get_engine
from app.utils.logger import configure_logging, get_logger


logger = get_logger(__name__)


def run_pipeline(source_override: Path | None = None, use_api: bool | None = None) -> None:
    settings = get_settings()
    configure_logging(settings.log_level)

    source_path = source_override or settings.source_csv_path
    api_enabled = settings.api_enabled if use_api is None else use_api

    try:
        logger.info(
            "Pipeline execution started",
            extra={"source_path": str(source_path), "api_enabled": api_enabled},
        )

        extractor = APIExtractor() if api_enabled else CSVExtractor(source_path)
        raw_df = extractor.extract()

        transformer = MetricsTransformer()
        transformed = transformer.run(raw_df)
        summary = calculate_summary_stats(transformed)
        logger.info("Business metrics summary computed", extra=summary)

        engine = get_engine(settings)
        loader = PostgresLoader(engine=engine, settings=settings)
        loader.load(raw_df=raw_df, transformed=transformed)

        logger.info("Pipeline execution finished")
    except Exception:
        logger.exception("Pipeline execution failed")
        raise


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Business metrics ETL pipeline runner")
    parser.add_argument(
        "--source-path",
        type=Path,
        default=None,
        help="Optional override for the source CSV path",
    )
    parser.add_argument(
        "--use-api",
        action="store_true",
        help="Use simulated API extraction instead of CSV extraction",
    )
    return parser


def main() -> None:
    parser = build_argument_parser()
    args = parser.parse_args()

    # Scheduling note:
    # Run this entrypoint from cron, Airflow, or another scheduler, for example:
    # 0 * * * * /usr/bin/python /app/main.py --source-path /data/sales_transactions.csv
    run_pipeline(source_override=args.source_path, use_api=args.use_api)


if __name__ == "__main__":
    main()
