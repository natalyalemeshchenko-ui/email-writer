"""Логи в консоль и, если задан токен, в Better Stack."""

import logging
import os

from logtail import LogtailHandler

from app.config import load_env

LOGGER_NAME = "email_writer"


def setup_logging() -> logging.Logger:
    load_env()
    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    logger.propagate = False

    console = logging.StreamHandler()
    console.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(console)

    token = os.getenv("LOGTAIL_SOURCE_TOKEN", "").strip()
    host = os.getenv("LOGTAIL_HOST", "").strip()
    if not token:
        logger.info("Токен Better Stack не задан, пишем только в консоль")
        return logger

    handler = LogtailHandler(source_token=token, host=host) if host else LogtailHandler(source_token=token)
    logger.addHandler(handler)
    logger.info("Логи Better Stack подключены")
    return logger


def get_logger() -> logging.Logger:
    return logging.getLogger(LOGGER_NAME)
