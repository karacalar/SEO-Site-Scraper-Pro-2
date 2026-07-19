from __future__ import annotations

import logging
from pathlib import Path


def configure_logging() -> logging.Logger:
    Path("logs").mkdir(exist_ok=True)
    logger = logging.getLogger("seo_inspector")
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
        file_handler = logging.FileHandler("logs/application.log", encoding="utf-8")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
    return logger
