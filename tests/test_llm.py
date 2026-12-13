from __future__ import annotations

from bot.config import Settings
from bot.services.llm import LLMClient, LLMReply


async def test_no_key_falls_back_to_mock():
    settings = Settings(bot_token="1:x", llm_provider="deepseek", llm_api_key="")
    client = LLMClient(settings)

    assert client.provider == "mock"
    reply = await client.reply([{"role": "user", "content": "привет"}])

    assert isinstance(reply, LLMReply)
    assert "демо" in reply.text.lower()


async def test_explicit_mock_provider_ignores_key():
    settings = Settings(bot_token="1:x", llm_provider="mock", llm_api_key="sk-test")
    client = LLMClient(settings)

    assert client.provider == "mock"
    reply = await client.reply([])
    assert reply.text
