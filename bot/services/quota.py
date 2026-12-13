from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from bot.config import Settings
from bot.db.models import DailyUsage, User
from bot.utils.time import utcnow


@dataclass(frozen=True)
class Quota:
    is_pro: bool
    limit: int
    used: int

    @property
    def remaining(self) -> int:
        return max(0, self.limit - self.used)

    @property
    def exhausted(self) -> bool:
        return self.used >= self.limit


def _limit_for(user: User, settings: Settings, now: datetime) -> tuple[bool, int]:
    is_pro = bool(user.sub_until and user.sub_until > now)
    limit = settings.pro_daily_messages if is_pro else settings.free_daily_messages
    return is_pro, limit


async def _used(session: AsyncSession, user_id: int, day) -> int:
    value = await session.scalar(
        select(DailyUsage.count).where(
            DailyUsage.user_id == user_id, DailyUsage.day == day
        )
    )
    return int(value or 0)


async def get_quota(
    session: AsyncSession,
    user: User,
    settings: Settings,
    now: datetime | None = None,
) -> Quota:
    now = now or utcnow()
    is_pro, limit = _limit_for(user, settings, now)
    return Quota(is_pro=is_pro, limit=limit, used=await _used(session, user.id, now.date()))


async def try_consume(
    session: AsyncSession,
    user: User,
    settings: Settings,
    now: datetime | None = None,
) -> tuple[bool, Quota]:
    """Атомарно списывает одно сообщение. (ok, актуальная квота)."""
    now = now or utcnow()
    is_pro, limit = _limit_for(user, settings, now)
    day = now.date()

    ok = await _increment(session, user.id, day, limit)
    if ok:
        user.requests_total += 1

    used = await _used(session, user.id, day)
    return ok, Quota(is_pro=is_pro, limit=limit, used=used)


async def refund_quota(
    session: AsyncSession, user: User, now: datetime | None = None
) -> None:
    """Возвращает сообщение, если LLM не ответил (пользователь не виноват)."""
    day = (now or utcnow()).date()
    await session.execute(
        update(DailyUsage)
        .where(
            DailyUsage.user_id == user.id,
            DailyUsage.day == day,
            DailyUsage.count > 0,
        )
        .values(count=DailyUsage.count - 1)
    )
    user.requests_total = max(0, user.requests_total - 1)


async def _increment(
    session: AsyncSession, user_id: int, day, limit: int
) -> bool:
    """INSERT ... ON CONFLICT DO UPDATE с условием count < limit — без гонок."""
    dialect = session.get_bind().dialect.name
    if dialect == "sqlite":
        from sqlalchemy.dialects.sqlite import insert as dialect_insert
    elif dialect == "postgresql":
        from sqlalchemy.dialects.postgresql import insert as dialect_insert
    else:  # pragma: no cover - другие БД не поддерживаем
        raise RuntimeError(f"Неподдерживаемый диалект БД: {dialect}")

    stmt = dialect_insert(DailyUsage).values(user_id=user_id, day=day, count=1)
    stmt = stmt.on_conflict_do_update(
        index_elements=[DailyUsage.user_id, DailyUsage.day],
        set_={"count": DailyUsage.count + 1},
        where=DailyUsage.count < limit,
    )
    result = await session.execute(stmt)
    return bool(result.rowcount)
