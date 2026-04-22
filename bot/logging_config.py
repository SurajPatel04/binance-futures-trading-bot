import logging
import json
from datetime import datetime, timezone
from pathlib import Path

LOG_DIR = Path("logs")

class JSONFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
            "module": record.module,
        })

def setup_logging():
    LOG_DIR.mkdir(exist_ok=True)
    logger = logging.getLogger("bot")
    logger.setLevel(logging.DEBUG)
    logger.propagate = False

    if logger.handlers:
        return logger

    fh = logging.FileHandler("logs/trading_bot.log")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(JSONFormatter())

    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(logging.Formatter("[%(levelname)s] %(message)s"))

    logger.addHandler(fh)
    logger.addHandler(ch)
    return logger
