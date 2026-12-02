"""UTC timestamp helpers. Everything is stored and sent as UTC."""
from datetime import datetime, timezone


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def to_iso(value: datetime) -> str:
    """ISO 8601 with an explicit offset. SQLite returns naive datetimes, which are UTC here."""
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.isoformat()
