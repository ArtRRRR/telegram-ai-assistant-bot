from __future__ import annotations

from bot.utils.text import plural_ru, split_message


def test_short_message_is_not_split():
    assert split_message("привет") == ["привет"]


def test_long_message_is_split_without_losing_text():
    text = "\n".join(f"строка номер {i}" for i in range(500))
    chunks = split_message(text, limit=200)

    assert all(len(chunk) <= 200 for chunk in chunks)
    squash = lambda s: "".join(s.split())  # noqa: E731
    assert squash("".join(chunks)) == squash(text)


def test_empty_message():
    assert split_message("   ") == [""]


def test_plural_forms():
    forms = ("сообщение", "сообщения", "сообщений")
    assert plural_ru(1, *forms) == "сообщение"
    assert plural_ru(2, *forms) == "сообщения"
    assert plural_ru(5, *forms) == "сообщений"
    assert plural_ru(11, *forms) == "сообщений"
    assert plural_ru(21, *forms) == "сообщение"
    assert plural_ru(0, *forms) == "сообщений"
