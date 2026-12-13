from __future__ import annotations

import html


def esc(value: str | None) -> str:
    """Экранирование пользовательских строк для HTML-разметки Telegram."""
    return html.escape(value or "")


def split_message(text: str, limit: int = 4000) -> list[str]:
    """Режет длинный ответ на части, не разрывая слова и строки."""
    text = text.strip()
    if not text:
        return [""]
    if len(text) <= limit:
        return [text]

    chunks: list[str] = []
    while text:
        if len(text) <= limit:
            chunks.append(text)
            break

        cut = text.rfind("\n", 0, limit)
        if cut < limit // 2:
            cut = text.rfind(" ", 0, limit)
        if cut < limit // 2:
            cut = limit

        chunks.append(text[:cut].rstrip())
        text = text[cut:].lstrip()

    return [chunk for chunk in chunks if chunk]


def plural_ru(number: int, one: str, few: str, many: str) -> str:
    """Русские склонения: 1 сообщение, 2 сообщения, 5 сообщений."""
    mod10, mod100 = number % 10, number % 100
    if mod10 == 1 and mod100 != 11:
        return one
    if 2 <= mod10 <= 4 and not 12 <= mod100 <= 14:
        return few
    return many
