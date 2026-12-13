from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from bot.config import Settings
from bot.db.models import User
from bot.db.repo import clear_context
from bot.keyboards.inline import demo_menu
from bot.texts import messages as t

router = Router(name="start")


@router.message(CommandStart())
async def cmd_start(message: Message, user: User, settings: Settings) -> None:
    await message.answer(t.start_text(user, settings), reply_markup=demo_menu())


@router.message(Command("menu"))
async def cmd_menu(message: Message, user: User, settings: Settings) -> None:
    await message.answer(t.start_text(user, settings), reply_markup=demo_menu())


@router.message(Command("help"))
async def cmd_help(message: Message, settings: Settings) -> None:
    await message.answer(t.help_text(settings))


@router.message(Command("reset"))
async def cmd_reset(message: Message, user: User, session: AsyncSession) -> None:
    removed = await clear_context(session, user.id)
    if removed:
        await message.answer(
            f"🧹 Контекст очищен ({removed} сообщ.). Начинаем с чистого листа."
        )
    else:
        await message.answer("Контекст и так пуст — можно писать.")


@router.callback_query(F.data == "reset")
async def cb_reset(callback: CallbackQuery, user: User, session: AsyncSession) -> None:
    await clear_context(session, user.id)
    await callback.answer("🧹 Контекст очищен")


@router.message(F.text.startswith("/"))
async def unknown_command(message: Message) -> None:
    await message.answer("Не знаю такую команду. Список команд: /help")
