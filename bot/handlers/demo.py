from __future__ import annotations

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery

from bot.config import Settings
from bot.db.models import User
from bot.keyboards.inline import demo_menu
from bot.services import templates
from bot.texts import messages as t

router = Router(name="demo")


@router.callback_query(F.data == "demo:abilities")
async def cb_abilities(callback: CallbackQuery) -> None:
    await _replace(callback, templates.ABILITIES, demo_menu())


@router.callback_query(F.data == "demo:examples")
async def cb_examples(callback: CallbackQuery) -> None:
    await _replace(callback, templates.EXAMPLES, demo_menu())


@router.callback_query(F.data == "demo:contact")
async def cb_contact(callback: CallbackQuery, settings: Settings) -> None:
    await _replace(callback, templates.contact_text(settings), demo_menu())


@router.callback_query(F.data == "demo:menu")
async def cb_menu(callback: CallbackQuery, user: User, settings: Settings) -> None:
    await _replace(callback, t.start_text(user, settings), demo_menu())


async def _replace(callback: CallbackQuery, text: str, keyboard) -> None:
    if callback.message is not None:
        try:
            await callback.message.edit_text(text, reply_markup=keyboard)
        except TelegramBadRequest:
            await callback.message.answer(text, reply_markup=keyboard)
    await callback.answer()
