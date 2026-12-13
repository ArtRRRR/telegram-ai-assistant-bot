from __future__ import annotations

import logging

from aiogram import F, Router
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from bot.config import Settings
from bot.db.models import User
from bot.db.repo import add_message, get_context
from bot.keyboards.inline import demo_menu, subscription_menu
from bot.services import templates
from bot.services.llm import LLMClient, LLMError
from bot.services.quota import get_quota, refund_quota, try_consume
from bot.texts import messages as t
from bot.utils.chat_action import typing_indicator
from bot.utils.text import esc, split_message

logger = logging.getLogger(__name__)
router = Router(name="chat")


@router.message(F.text & ~F.text.startswith("/"))
async def on_text(
    message: Message,
    user: User,
    session: AsyncSession,
    settings: Settings,
    llm: LLMClient,
) -> None:
    text = message.text or ""

    ok, quota = await try_consume(session, user, settings)
    if not ok:
        await message.answer(t.limit_text(quota, settings))
        return

    # Прототип: отвечаем заготовками, без обращения к LLM.
    if settings.bot_mode != "ai":
        await _answer_template(message, user, session, settings, quota, text)
        return

    history = await get_context(session, user.id, settings.context_messages)
    history.append({"role": "user", "content": text})

    try:
        async with typing_indicator(message.bot, message.chat.id):
            reply = await llm.reply(history)
    except LLMError:
        await refund_quota(session, user)
        await message.answer(t.llm_error_text())
        return

    await add_message(session, user.id, "user", text, settings.history_keep)
    await add_message(session, user.id, "assistant", reply.text, settings.history_keep)

    for chunk in split_message(reply.text):
        # Экранируем: LLM не должен ломать HTML-разметку Telegram.
        await message.answer(esc(chunk))

    if not quota.is_pro and quota.remaining <= 3:
        await message.answer(t.quota_footer(quota))


async def _answer_template(
    message: Message,
    user: User,
    session: AsyncSession,
    settings: Settings,
    quota,
    text: str,
) -> None:
    answer = templates.reply(text)

    if answer.with_subscription:
        fresh = await get_quota(session, user, settings)
        await message.answer(
            t.subscribe_text(user, fresh, settings),
            reply_markup=subscription_menu(settings, fresh.is_pro),
        )
        return

    await message.answer(answer.text, reply_markup=demo_menu())


@router.message(~F.text)
async def on_non_text(message: Message) -> None:
    await message.answer("Пока понимаю только текст 🙂")
