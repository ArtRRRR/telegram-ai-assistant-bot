from __future__ import annotations

import tempfile
from datetime import datetime
from pathlib import Path

from aiogram import Bot
from aiogram.methods import EditMessageText, SendMessage
from aiogram.types import CallbackQuery, Chat, Message, Update
from aiogram.types import User as TgUser
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from bot.db.base import Base, init_models
from bot.main import build_dispatcher
from bot.services.llm import LLMClient

USER = TgUser(id=42, is_bot=False, first_name="Тест")
CHAT = Chat(id=42, type="private")

# aiogram запрещает подключать один и тот же Router к двум Dispatcher'ам,
# поэтому для всех тестов сценариев собираем приложение один раз.
_APP = None


class FakeBot(Bot):
    """Перехватывает вызовы API, чтобы прогнать апдейты без сети."""

    def __init__(self) -> None:
        super().__init__(token="42:TEST")
        self.calls: list = []

    async def __call__(self, method, request_timeout=None):  # type: ignore[override]
        self.calls.append(method)
        name = type(method).__name__

        if name in {"SendMessage", "EditMessageText"}:
            return Message(
                message_id=len(self.calls),
                date=datetime.now(),
                chat=CHAT,
                text=method.text,
            )
        return True

    def sent_texts(self) -> list[str]:
        return [call.text for call in self.calls if isinstance(call, SendMessage)]

    def edited_texts(self) -> list[str]:
        return [call.text for call in self.calls if isinstance(call, EditMessageText)]


def message_update(text: str) -> Update:
    return Update(
        update_id=1,
        message=Message(
            message_id=1,
            date=datetime.now(),
            chat=CHAT,
            from_user=USER,
            text=text,
        ),
    )


def callback_update(data: str) -> Update:
    return Update(
        update_id=2,
        callback_query=CallbackQuery(
            id="cb-1",
            from_user=USER,
            chat_instance="ci-1",
            data=data,
            message=Message(
                message_id=5,
                date=datetime.now(),
                chat=CHAT,
                text="меню",
            ),
        ),
    )


async def _get_app(settings):
    global _APP
    if _APP is None:
        db_dir = Path(tempfile.mkdtemp())
        engine = create_async_engine(
            f"sqlite+aiosqlite:///{db_dir / 'flow.db'}",
            poolclass=NullPool,
        )
        await init_models(engine)
        maker = async_sessionmaker(engine, expire_on_commit=False)
        dp = build_dispatcher(settings, maker, LLMClient(settings))
        _APP = (engine, dp)

    engine, dp = _APP
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    return dp


async def test_start_shows_menu(settings):
    dp = await _get_app(settings)
    bot = FakeBot()

    await dp.feed_update(bot, message_update("/start"))

    texts = bot.sent_texts()
    assert texts and "Привет" in texts[-1]

    await bot.session.close()


async def test_price_question_opens_subscription(settings):
    dp = await _get_app(settings)
    bot = FakeBot()

    await dp.feed_update(bot, message_update("сколько стоит подписка?"))

    texts = bot.sent_texts()
    assert texts and "Pro" in texts[-1]

    await bot.session.close()


async def test_template_answer_mentions_demo(settings):
    dp = await _get_app(settings)
    bot = FakeBot()

    await dp.feed_update(bot, message_update("расскажи анекдот"))

    assert "Демо-режим" in bot.sent_texts()[-1]

    await bot.session.close()


async def test_callback_edits_message(settings):
    dp = await _get_app(settings)
    bot = FakeBot()

    await dp.feed_update(bot, callback_update("demo:abilities"))

    assert "Что я умею" in bot.edited_texts()[-1]

    await bot.session.close()


async def test_limit_reached_message(settings):
    dp = await _get_app(settings)
    bot = FakeBot()

    for i in range(settings.free_daily_messages + 1):
        await dp.feed_update(bot, message_update(f"вопрос {i}"))

    assert "Лимит" in bot.sent_texts()[-1]

    await bot.session.close()
