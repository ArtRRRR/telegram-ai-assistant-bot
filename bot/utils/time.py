from __future__ import annotations

from datetime import date, datetime, timezone


def utcnow() -> datetime:
    """Наивное UTC-время: так одинаково хранится в SQLite и PostgreSQL."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def utcday() -> date:
    return utcnow().date()
