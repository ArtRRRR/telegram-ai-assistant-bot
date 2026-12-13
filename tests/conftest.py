from __future__ import annotations

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from bot.config import Settings
from bot.db import models  # noqa: F401  (регистрирует таблицы в metadata)
from bot.db.base import Base


@pytest_asyncio.fixture
async def session(tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'test.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    maker = async_sessionmaker(engine, expire_on_commit=False)
    async with maker() as s:
        yield s

    await engine.dispose()


@pytest.fixture
def settings() -> Settings:
    return Settings(
        bot_token="123:test",
        free_daily_messages=3,
        pro_daily_messages=5,
        context_messages=4,
        history_keep=10,
        pro_price_stars=100,
        pro_days=30,
        payments_mode="demo",
        demo_pro_days=3,
        throttle_seconds=0,
    )
