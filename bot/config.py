from __future__ import annotations

from functools import cached_property, lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- Telegram ---
    bot_token: str = ""
    admin_ids: str = ""
    # template — прототип на кнопках и заготовках, ai — настоящий LLM
    bot_mode: str = "template"
    contact_username: str = "@your_username"
    # Прокси для Telegram API, если прямой доступ заблокирован.
    # Примеры: http://127.0.0.1:10809 или socks5://127.0.0.1:10808
    telegram_proxy: str = ""

    # --- Хранилище ---
    database_url: str = "sqlite+aiosqlite:///./data/bot.db"
    redis_url: str = ""

    # --- LLM ---
    llm_provider: str = "deepseek"  # deepseek | openai | openrouter | mock
    llm_api_key: str = ""
    llm_base_url: str = "https://api.deepseek.com/v1"
    llm_model: str = "deepseek-chat"
    llm_temperature: float = 0.7
    llm_max_tokens: int = 900
    llm_system_prompt: str = (
        "Ты — дружелюбный AI-ассистент в Telegram. Отвечай по делу и без воды, "
        "на русском языке, если пользователь не попросил другой. "
        "Если не знаешь ответа — честно скажи об этом."
    )

    # --- Лимиты ---
    free_daily_messages: int = 10
    pro_daily_messages: int = 200
    context_messages: int = 10
    history_keep: int = 200

    # --- Монетизация ---
    # demo — заглушка («шаблон, плату не беру»), stars — реальные Telegram Stars
    payments_mode: str = "demo"
    demo_pro_days: int = 3
    pro_price_stars: int = 150
    pro_days: int = 30

    # --- Антифлуд ---
    throttle_seconds: float = 0.8

    @cached_property
    def admin_id_list(self) -> list[int]:
        raw = self.admin_ids.replace(";", ",")
        return [int(part) for part in (p.strip() for p in raw.split(",")) if part.isdigit()]

    @property
    def payments_enabled(self) -> bool:
        return self.payments_mode.strip().lower() == "stars"


@lru_cache
def get_settings() -> Settings:
    return Settings()
