from __future__ import annotations

from datetime import timedelta

from bot.db.repo import (
    activate_subscription,
    add_message,
    clear_context,
    get_context,
    get_or_create_user,
    get_stats,
    register_payment,
)
from bot.utils.time import utcnow


async def test_user_created_once_and_profile_updated(session):
    first = await get_or_create_user(session, 10, "u", "Имя")
    second = await get_or_create_user(session, 10, "u2", "Имя2")

    assert first.id == second.id == 10
    assert second.username == "u2"
    assert second.first_name == "Имя2"


async def test_context_returns_last_messages_in_order(session):
    user = await get_or_create_user(session, 11, None, "Ctx")
    for i in range(6):
        await add_message(session, user.id, "user", f"m{i}")

    ctx = await get_context(session, user.id, 4)

    assert [m["content"] for m in ctx] == ["m2", "m3", "m4", "m5"]
    assert all(m["role"] == "user" for m in ctx)


async def test_history_is_trimmed_to_keep(session):
    user = await get_or_create_user(session, 12, None, "Trim")
    for i in range(15):
        await add_message(session, user.id, "user", f"m{i}", keep=10)

    ctx = await get_context(session, user.id, 100)

    assert len(ctx) == 10
    assert ctx[-1]["content"] == "m14"


async def test_clear_context(session):
    user = await get_or_create_user(session, 13, None, "Clear")
    await add_message(session, user.id, "user", "hi")

    assert await clear_context(session, user.id) == 1
    assert await get_context(session, user.id, 10) == []


async def test_payment_is_idempotent(session):
    user = await get_or_create_user(session, 14, None, "Pay")

    assert await register_payment(session, user, "charge-1", 100, 30) is True
    first_until = user.sub_until
    assert first_until is not None

    assert await register_payment(session, user, "charge-1", 100, 30) is False
    assert user.sub_until == first_until


async def test_subscription_extends_from_current_end(session):
    user = await get_or_create_user(session, 15, None, "Ext")
    now = utcnow()
    user.sub_until = now + timedelta(days=10)
    await session.flush()

    until = await activate_subscription(session, user, 5, now=now)

    assert until == now + timedelta(days=15)


async def test_stats_counts_users(session):
    await get_or_create_user(session, 16, None, "Stat")
    stats = await get_stats(session)

    assert stats["total_users"] == 1
    assert stats["pro_users"] == 0
    assert stats["messages_today"] == 0
    assert stats["stars_total"] == 0
