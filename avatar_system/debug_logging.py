import logging
from logging.handlers import RotatingFileHandler
from contextvars import ContextVar
from pathlib import Path

request_id = ContextVar("avatar_request_id", default="startup")


class RequestFilter(logging.Filter):
    def filter(self, record):
        record.request_id = request_id.get()
        return True


def configure_debug_logging():
    logger = logging.getLogger("avatar_system")
    if logger.handlers:
        return
    Path("data").mkdir(exist_ok=True)
    formatter = logging.Formatter("%(asctime)s %(levelname)s [%(request_id)s] %(message)s")
    for handler in (logging.StreamHandler(), RotatingFileHandler(
            "data/image-debug.log", maxBytes=5_000_000, backupCount=2, encoding="utf-8")):
        handler.setFormatter(formatter)
        handler.addFilter(RequestFilter())
        logger.addHandler(handler)
    logger.setLevel(logging.DEBUG)
    logger.propagate = False
