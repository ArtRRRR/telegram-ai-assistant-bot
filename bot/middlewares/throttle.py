from __future__ import annotations

import time
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject

from bot.config import Settings


class ThrottleMiddleware(BaseMiddleware):
    """Мягкий антифлуд: не чаще одного сообщения в throttle_seconds."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._last: dict[int, float] = {}

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        if self.settings.throttle_seconds <= 0 or not isinstance(event, Message):
            return await handler(event, data)

        user = event.from_user
        if user is None:
            return await handler(event, data)

        now = time.monotonic()
        if now - self._last.get(user.id, 0.0) < self.settings.throttle_seconds:
            await event.answer("⏳ Секунду — я ещё отвечаю на предыдущее сообщение.")
            return None

        self._last[user.id] = now
        if len(self._last) > 50_000:  # защита от роста памяти на большом трафике
            self._last.clear()

        return await handler(event, data)
