from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from bot.db.models import ChatMessage, DailyUsage, Payment, User
from bot.utils.time import utcnow


# ---------------------------------------------------------------- пользователи


async def get_user(session: AsyncSession, user_id: int) -> User | None:
    return await session.get(User, user_id)


async def get_or_create_user(
    session: AsyncSession,
    tg_id: int,
    username: str | None,
    first_name: str | None,
) -> User:
    user = await session.get(User, tg_id)
    if user is not None:
        if user.username != username:
            user.username = username
        if user.first_name != first_name:
            user.first_name = first_name
        return user

    user = User(id=tg_id, username=username, first_name=first_name)
    session.add(user)
    try:
        await session.flush()
    except IntegrityError:
        # Параллельный апдейт успел создать пользователя — забираем существующего.
        await session.rollback()
        user = await session.get(User, tg_id)
        if user is None:  # pragma: no cover - защита от невозможного состояния
            raise
    return user


# ------------------------------------------------------------------ контекст


async def add_message(
    session: AsyncSession,
    user_id: int,
    role: str,
    content: str,
    keep: int = 200,
) -> None:
    session.add(ChatMessage(user_id=user_id, role=role, content=content))
    await session.flush()

    # Держим историю ограниченной: удаляем всё, что старше последних `keep`.
    last_ids = (
        select(ChatMessage.id)
        .where(ChatMessage.user_id == user_id)
        .order_by(ChatMessage.id.desc())
        .limit(keep)
    )
    await session.execute(
        delete(ChatMessage).where(
            ChatMessage.user_id == user_id,
            ChatMessage.id.not_in(last_ids),
        )
    )


async def get_context(
    session: AsyncSession, user_id: int, limit: int
) -> list[dict[str, str]]:
    rows = (
        (
            await session.execute(
                select(ChatMessage)
                .where(ChatMessage.user_id == user_id)
                .order_by(ChatMessage.id.desc())
                .limit(limit)
            )
        )
        .scalars()
        .all()
    )
    return [{"role": row.role, "content": row.content} for row in reversed(rows)]


async def clear_context(session: AsyncSession, user_id: int) -> int:
    result = await session.execute(
        delete(ChatMessage).where(ChatMessage.user_id == user_id)
    )
    return result.rowcount or 0


# --------------------------------------------------------------- подписка Pro


async def activate_subscription(
    session: AsyncSession,
    user: User,
    days: int,
    now: datetime | None = None,
) -> datetime:
    """Продлевает Pro от текущей даты окончания (или от сейчас, если истёк)."""
    now = now or utcnow()
    base = user.sub_until if user.sub_until and user.sub_until > now else now
    user.sub_until = base + timedelta(days=days)
    await session.flush()
    return user.sub_until


async def register_payment(
    session: AsyncSession,
    user: User,
    charge_id: str,
    stars: int,
    days: int,
    now: datetime | None = None,
) -> bool:
    """Идемпотентно учитывает платёж. False — если такой charge_id уже был."""
    exists = await session.scalar(
        select(Payment.id).where(Payment.charge_id == charge_id)
    )
    if exists is not None:
        return False

    session.add(Payment(user_id=user.id, charge_id=charge_id, stars=stars, days=days))
    await activate_subscription(session, user, days, now)
    return True


# ------------------------------------------------------------------ статистика


async def get_stats(session: AsyncSession, now: datetime | None = None) -> dict[str, int]:
    now = now or utcnow()
    day = now.date()
    day_start = datetime.combine(day, datetime.min.time())

    total_users = await session.scalar(select(func.count(User.id))) or 0
    pro_users = (
        await session.scalar(select(func.count(User.id)).where(User.sub_until > now)) or 0
    )
    banned = (
        await session.scalar(
            select(func.count(User.id)).where(User.is_banned.is_(True))
        )
        or 0
    )
    new_today = (
        await session.scalar(
            select(func.count(User.id)).where(User.created_at >= day_start)
        )
        or 0
    )
    messages_today = (
        await session.scalar(
            select(func.coalesce(func.sum(DailyUsage.count), 0)).where(
                DailyUsage.day == day
            )
        )
        or 0
    )
    stars_total = (
        await session.scalar(select(func.coalesce(func.sum(Payment.stars), 0))) or 0
    )

    return {
        "total_users": int(total_users),
        "pro_users": int(pro_users),
        "banned": int(banned),
        "new_today": int(new_today),
        "messages_today": int(messages_today),
        "stars_total": int(stars_total),
    }
