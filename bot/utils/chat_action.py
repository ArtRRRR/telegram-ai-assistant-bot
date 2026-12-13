from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager, suppress
from typing import AsyncIterator

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError


@asynccontextmanager
async def typing_indicator(bot: Bot, chat_id: int) -> AsyncIterator[None]:
    """Держит статус «печатает», пока LLM думает над ответом."""
    stop = asyncio.Event()

    async def _loop() -> None:
        while not stop.is_set():
            try:
                await bot.send_chat_action(chat_id, "typing")
            except TelegramAPIError:
                return
            try:
                await asyncio.wait_for(stop.wait(), timeout=4.0)
            except asyncio.TimeoutError:
                continue

    task = asyncio.create_task(_loop())
    try:
        yield
    finally:
        stop.set()
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
