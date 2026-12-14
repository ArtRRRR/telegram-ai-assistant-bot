from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand, ErrorEvent
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from bot.config import Settings, get_settings
from bot.db.base import create_engine, create_sessionmaker, init_models
from bot.handlers import admin, chat, demo, start, subscription
from bot.middlewares.context import ContextMiddleware
from bot.middlewares.db import DbSessionMiddleware
from bot.middlewares.throttle import ThrottleMiddleware
from bot.middlewares.user import UserMiddleware
from bot.services.llm import LLMClient

logger = logging.getLogger(__name__)

COMMANDS = [
    BotCommand(command="start", description="Главное меню"),
    BotCommand(command="menu", description="Меню возможностей"),
    BotCommand(command="subscribe", description="Pro-подписка"),
    BotCommand(command="reset", description="Очистить контекст"),
    BotCommand(command="help", description="Справка"),
]


async def error_handler(event: ErrorEvent) -> None:
    logger.error("Необработанная ошибка", exc_info=event.exception)


def build_dispatcher(
    settings: Settings,
    sessionmaker: async_sessionmaker[AsyncSession],
    llm: LLMClient,
) -> Dispatcher:
    """Собирает Dispatcher: хранилище FSM, middleware и роутеры."""
    storage = MemoryStorage()
    if settings.redis_url:
        from aiogram.fsm.storage.redis import RedisStorage

        storage = RedisStorage.from_url(settings.redis_url)

    dp = Dispatcher(storage=storage)

    dp.message.outer_middleware(DbSessionMiddleware(sessionmaker))
    dp.callback_query.outer_middleware(DbSessionMiddleware(sessionmaker))
    dp.message.outer_middleware(UserMiddleware(settings))
    dp.callback_query.outer_middleware(UserMiddleware(settings))
    dp.message.outer_middleware(ThrottleMiddleware(settings))
    dp.message.outer_middleware(ContextMiddleware(settings, llm))
    dp.callback_query.outer_middleware(ContextMiddleware(settings, llm))
    dp.pre_checkout_query.outer_middleware(ContextMiddleware(settings, llm))

    dp.include_routers(
        admin.router,
        subscription.router,
        demo.router,
        start.router,
        chat.router,
    )
    dp.errors.register(error_handler)
    return dp


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    )
    settings = get_settings()

    if not settings.bot_token:
        raise SystemExit(
            "BOT_TOKEN не задан. Скопируй .env.example в .env "
            "и вставь токен от @BotFather."
        )

    engine = create_engine(settings.database_url)
    await init_models(engine)
    sessionmaker = create_sessionmaker(engine)

    bot = Bot(
        settings.bot_token,
        session=(
            AiohttpSession(proxy=settings.telegram_proxy)
            if settings.telegram_proxy
            else None
        ),
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    llm = LLMClient(settings)
    dp = build_dispatcher(settings, sessionmaker, llm)

    await bot.set_my_commands(COMMANDS)

    logger.info(
        "Бот запущен | режим: %s | LLM: %s | оплата: %s",
        settings.bot_mode,
        llm.provider,
        settings.payments_mode,
    )
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()
        await engine.dispose()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit) as exc:
        if isinstance(exc, SystemExit) and exc.code:
            print(exc)
