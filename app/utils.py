
from datetime import datetime, date


def parse_datetime(value):
    """Parse timezone-aware ISO datetime strings."""

    parsed = datetime.fromisoformat(value)

    if parsed.tzinfo is None:
        raise ValueError("Datetime must include a timezone.")

    return parsed


def parse_progress_date(value):
    """Handle both supported progress date formats."""

    try:
        return date.fromisoformat(value)
    except ValueError:
        return datetime.strptime(
            value, "%d/%m/%Y"
        ).date()


def get_app_now():
    """Get application time from Alcovia metadata."""

    from app import data_store

    return parse_datetime(data_store.get_current_time())
