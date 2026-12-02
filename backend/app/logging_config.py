"""Console and file logging. The file is the server-side connection/error log for the assignment."""
import logging
from logging.handlers import RotatingFileHandler

from app.config import settings


def setup_logging() -> None:
    settings.log_dir.mkdir(parents=True, exist_ok=True)
    formatter = logging.Formatter("%(asctime)s %(levelname)-7s %(name)s: %(message)s")

    console = logging.StreamHandler()
    console.setFormatter(formatter)
    file = RotatingFileHandler(settings.log_dir / "server.log", maxBytes=1_000_000, backupCount=3)
    file.setFormatter(formatter)

    root = logging.getLogger("relay")
    root.setLevel(settings.log_level.upper())
    if not root.handlers:  # avoid duplicate lines if called twice (tests, reload)
        root.addHandler(console)
        root.addHandler(file)
