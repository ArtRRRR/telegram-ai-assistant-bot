from __future__ import annotations

from bot.services import templates


def test_price_keyword_opens_subscription():
    for text in ("сколько стоит?", "ЦЕНА", "подписка pro", "тариф"):
        assert templates.reply(text).with_subscription is True


def test_greeting():
    assert "привет" in templates.reply("Привет!").text.lower()


def test_code_topic():
    answer = templates.reply("у меня ошибка в python")
    assert "код" in answer.text.lower()


def test_thanks():
    assert "пожалуйста" in templates.reply("спасибо!").text.lower()


def test_default_answer_has_menu_hint():
    answer = templates.reply("расскажи что-нибудь")
    assert answer.with_subscription is False
    assert "демо" in answer.text.lower()


def test_contact_text_uses_username(settings):
    settings.contact_username = "@tester"
    assert "@tester" in templates.contact_text(settings)
