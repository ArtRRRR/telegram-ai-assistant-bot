from __future__ import annotations

from datetime import timedelta

from bot.db.repo import get_or_create_user
from bot.services.quota import get_quota, refund_quota, try_consume
from bot.utils.time import utcnow


async def test_free_limit_is_enforced(session, settings):
    user = await get_or_create_user(session, 1, "tester", "Тест")

    for i in range(1, settings.free_daily_messages + 1):
        ok, quota = await try_consume(session, user, settings)
        assert ok is True
        assert quota.used == i
        assert quota.limit == settings.free_daily_messages
        assert quota.is_pro is False

    ok, quota = await try_consume(session, user, settings)
    assert ok is False
    assert quota.exhausted is True
    assert quota.remaining == 0


async def test_pro_gets_higher_limit(session, settings):
    user = await get_or_create_user(session, 2, None, "Pro")
    user.sub_until = utcnow() + timedelta(days=2)
    await session.flush()

    for _ in range(settings.pro_daily_messages):
        ok, quota = await try_consume(session, user, settings)
        assert ok is True

    assert quota.is_pro is True
    assert quota.limit == settings.pro_daily_messages

    ok, _ = await try_consume(session, user, settings)
    assert ok is False


async def test_expired_pro_falls_back_to_free(session, settings):
    user = await get_or_create_user(session, 3, None, "Old")
    user.sub_until = utcnow() - timedelta(days=1)
    await session.flush()

    quota = await get_quota(session, user, settings)
    assert quota.is_pro is False
    assert quota.limit == settings.free_daily_messages


async def test_quota_resets_on_new_day(session, settings):
    user = await get_or_create_user(session, 4, None, "Day")
    yesterday = utcnow() - timedelta(days=1)

    for _ in range(settings.free_daily_messages):
        ok, _ = await try_consume(session, user, settings, now=yesterday)
        assert ok is True

    ok, _ = await try_consume(session, user, settings, now=yesterday)
    assert ok is False

    quota = await get_quota(session, user, settings)
    assert quota.used == 0


async def test_refund_returns_message(session, settings):
    user = await get_or_create_user(session, 5, None, "Refund")

    await try_consume(session, user, settings)
    assert user.requests_total == 1

    await refund_quota(session, user)
    quota = await get_quota(session, user, settings)

    assert quota.used == 0
    assert user.requests_total == 0
