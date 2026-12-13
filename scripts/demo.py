"""Демо без Telegram: БД, лимиты, шаблонные ответы.

Запуск: python -m scripts.demo
"""

from __future__ import annotations

import asyncio
import sys
import tempfile
from pathlib import Path

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from bot.config import Settings
from bot.db.base import Base
from bot.db.repo import add_message, get_or_create_user, get_stats
from bot.services import templates
from bot.services.quota import get_quota, try_consume


async def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    settings = Settings(
        bot_token="demo",
        free_daily_messages=3,
        bot_mode="template",
    )

    db_path = Path(tempfile.mkdtemp()) / "demo.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    maker = async_sessionmaker(engine, expire_on_commit=False)

    async with maker() as session:
        user = await get_or_create_user(session, 1, "demo", "Демо")

        print("=== Диалог (шаблонные ответы) ===")
        for question in ("Привет!", "Сколько стоит подписка?", "Что умеешь?"):
            ok, quota = await try_consume(session, user, settings)
            if not ok:
                print(f"— лимит исчерпан: {quota.used}/{quota.limit}")
                continue
            answer = templates.reply(question)
            await add_message(session, user.id, "user", question)
            if answer.with_subscription:
                print(f"Ты: {question}\nБот: [экран подписки]")
            else:
                print(f"Ты: {question}\nБот: {answer.text.splitlines()[0]}")

        print("\n=== После 3 сообщений ===")
        ok, quota = await try_consume(session, user, settings)
        print(f"Ещё одно сообщение: {'ок' if ok else 'лимит'}; осталось {quota.remaining}")

        await session.commit()
        print("\n=== Статистика ===")
        print(await get_stats(session))

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
