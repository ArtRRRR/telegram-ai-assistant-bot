from __future__ import annotations

import asyncio
import logging

from aiogram import F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.db.models import User
from bot.db.repo import activate_subscription, get_stats, get_user
from bot.filters.admin import IsAdmin
from bot.texts import messages as t

logger = logging.getLogger(__name__)
router = Router(name="admin")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


class Broadcast(StatesGroup):
    waiting_text = State()


@router.message(Command("admin"))
async def cmd_admin(message: Message, session: AsyncSession) -> None:
    stats = await get_stats(session)
    await message.answer(t.admin_stats(stats))


@router.message(Command("grant"))
async def cmd_grant(
    message: Message, command: CommandObject, session: AsyncSession
) -> None:
    args = (command.args or "").split()
    if len(args) != 2:
        await message.answer("Формат: <code>/grant 123456789 30</code>")
        return

    try:
        tg_id, days = int(args[0]), int(args[1])
    except ValueError:
        await message.answer("ID и количество дней должны быть числами.")
        return

    if not 1 <= days <= 3650:
        await message.answer("Дней должно быть от 1 до 3650.")
        return

    target = await get_user(session, tg_id)
    if target is None:
        await message.answer(
            f"Пользователь <code>{tg_id}</code> не найден — "
            "пусть сначала напишет /start."
        )
        return

    until = await activate_subscription(session, target, days)
    await message.answer(
        f"✅ Pro выдан <code>{tg_id}</code> до <b>{until:%d.%m.%Y}</b>."
    )


@router.message(Command("ban"))
async def cmd_ban(
    message: Message, command: CommandObject, session: AsyncSession
) -> None:
    tg_id = _parse_id(command.args)
    if tg_id is None:
        await message.answer("Формат: <code>/ban 123456789</code>")
        return

    target = await get_user(session, tg_id)
    if target is None:
        await message.answer(f"Пользователь <code>{tg_id}</code> не найден.")
        return

    target.is_banned = True
    await message.answer(f"🚫 Пользователь <code>{tg_id}</code> забанен.")


@router.message(Command("unban"))
async def cmd_unban(
    message: Message, command: CommandObject, session: AsyncSession
) -> None:
    tg_id = _parse_id(command.args)
    if tg_id is None:
        await message.answer("Формат: <code>/unban 123456789</code>")
        return

    target = await get_user(session, tg_id)
    if target is None:
        await message.answer(f"Пользователь <code>{tg_id}</code> не найден.")
        return

    target.is_banned = False
    await message.answer(f"✅ Пользователь <code>{tg_id}</code> разбанен.")


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    current = await state.get_state()
    await state.clear()
    await message.answer("Отменено." if current else "Нечего отменять.")


@router.message(Command("broadcast"))
async def cmd_broadcast(message: Message, state: FSMContext) -> None:
    await state.set_state(Broadcast.waiting_text)
    await message.answer(
        "📣 Пришли текст рассылки одним сообщением.\n"
        "Можно с HTML-разметкой. /cancel — отмена."
    )


@router.message(Broadcast.waiting_text)
async def broadcast_send(
    message: Message, state: FSMContext, session: AsyncSession
) -> None:
    await state.clear()
    text = (message.html_text or "").strip()
    if not text:
        await message.answer("Пустой текст — рассылка отменена.")
        return

    ids = (
        (
            await session.execute(
                select(User.id).where(User.is_banned.is_(False))
            )
        )
        .scalars()
        .all()
    )
    await message.answer(f"🚀 Отправляю {len(ids)} пользователям...")

    sent = failed = 0
    for user_id in ids:
        try:
            await message.bot.send_message(user_id, text)
            sent += 1
        except TelegramAPIError:
            failed += 1
        await asyncio.sleep(0.05)

    await message.answer(f"Готово: ✅ {sent} · ⚠️ {failed}")


def _parse_id(raw: str | None) -> int | None:
    parts = (raw or "").split()
    if not parts:
        return None
    try:
        return int(parts[0])
    except ValueError:
        return None
