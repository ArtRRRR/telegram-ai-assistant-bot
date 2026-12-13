from __future__ import annotations

from bot.config import Settings


def pro_payload(settings: Settings) -> str:
    return f"pro:{settings.pro_days}"


def parse_days(payload: str | None) -> int | None:
    """Достаёт срок подписки из payload счёта. None — если payload не наш."""
    if not payload or not payload.startswith("pro:"):
        return None
    try:
        days = int(payload.split(":", 1)[1])
    except (TypeError, ValueError):
        return None
    return days if 1 <= days <= 3650 else None


def pre_checkout_ok(
    settings: Settings,
    payload: str | None,
    currency: str | None,
    amount: int | None,
) -> bool:
    days = parse_days(payload)
    return (
        days is not None
        and days == settings.pro_days
        and currency == "XTR"
        and amount == settings.pro_price_stars
    )
