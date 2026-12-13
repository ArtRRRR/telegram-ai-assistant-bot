from __future__ import annotations

from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject
from sqlalchemy.ext.asyncio import AsyncSession

from bot.config import Settings
from bot.db.repo import get_or_create_user


class UserMiddleware(BaseMiddleware):
    """Гарантирует, что пользователь есть в БД, и отсекает забаненных."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        session: AsyncSession | None = data.get("session")
        tg_user = getattr(event, "from_user", None)
        if session is None or tg_user is None:
            return await handler(event, data)

        user = await get_or_create_user(
            session, tg_user.id, tg_user.username, tg_user.first_name
        )
        data["user"] = user

        if user.is_banned and tg_user.id not in self.settings.admin_id_list:
            if isinstance(event, CallbackQuery):
                await event.answer("⛔ Доступ к боту заблокирован.", show_alert=True)
            elif isinstance(event, Message):
                await event.answer("⛔ Доступ к боту заблокирован.")
            return None

        return await handler(event, data)
