from __future__ import annotations

import logging
from dataclasses import dataclass

from bot.config import Settings

logger = logging.getLogger(__name__)


class LLMError(RuntimeError):
    """Ошибка провайдера LLM: пользователю показываем мягкое сообщение."""


@dataclass
class LLMReply:
    text: str
    prompt_tokens: int = 0
    completion_tokens: int = 0


class LLMClient:
    """Один клиент под любой OpenAI-совместимый API + mock-режим."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.provider = (settings.llm_provider or "mock").strip().lower()
        self._client = None

        if self.provider == "mock":
            logger.info("LLM: mock-режим (без обращения к API)")
            return

        if not settings.llm_api_key:
            logger.warning(
                "LLM_API_KEY не задан — включаю mock-режим. "
                "Добавь ключ в .env, чтобы получать настоящие ответы."
            )
            self.provider = "mock"
            return

        from openai import AsyncOpenAI

        self._client = AsyncOpenAI(
            api_key=settings.llm_api_key,
            base_url=settings.llm_base_url,
            timeout=60.0,
            max_retries=1,
        )

    async def reply(
        self,
        history: list[dict[str, str]],
        system_prompt: str | None = None,
    ) -> LLMReply:
        if self.provider == "mock":
            return LLMReply(text=self._mock_reply())

        messages: list[dict[str, str]] = [
            {
                "role": "system",
                "content": system_prompt or self.settings.llm_system_prompt,
            }
        ]
        messages.extend(history)

        try:
            response = await self._client.chat.completions.create(
                model=self.settings.llm_model,
                messages=messages,
                temperature=self.settings.llm_temperature,
                max_tokens=self.settings.llm_max_tokens,
            )
        except Exception as exc:  # noqa: BLE001 - любую ошибку API отдаём наверх
            logger.exception("Запрос к LLM упал")
            raise LLMError("LLM request failed") from exc

        content = (response.choices[0].message.content or "").strip()
        if not content:
            raise LLMError("LLM вернул пустой ответ")

        usage = getattr(response, "usage", None)
        return LLMReply(
            text=content,
            prompt_tokens=getattr(usage, "prompt_tokens", 0) or 0,
            completion_tokens=getattr(usage, "completion_tokens", 0) or 0,
        )

    def _mock_reply(self) -> str:
        return (
            "🧪 Это демо-режим: LLM-ключ не подключён.\n\n"
            "Бот, база, лимиты и оплата работают по-настоящему — "
            "не хватает только ключа. Добавь LLM_API_KEY в .env, "
            "перезапусти бота, и я начну отвечать как обычный AI-ассистент."
        )
