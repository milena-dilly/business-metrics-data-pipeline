from __future__ import annotations

from pathlib import Path

import pandas as pd

from app.utils.logger import get_logger


logger = get_logger(__name__)


class CSVExtractor:
    """Read source business data from a CSV file."""

    def __init__(self, source_path: Path) -> None:
        self.source_path = source_path

    def extract(self) -> pd.DataFrame:
        logger.info(
            "Reading CSV source file",
            extra={"source_path": str(self.source_path)},
        )
        dataframe = pd.read_csv(self.source_path)
        logger.info(
            "CSV extraction completed",
            extra={"rows": len(dataframe), "columns": list(dataframe.columns)},
        )
        return dataframe
