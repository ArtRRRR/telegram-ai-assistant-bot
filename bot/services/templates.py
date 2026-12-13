from __future__ import annotations

from dataclasses import dataclass

from bot.config import Settings
from bot.utils.text import esc


@dataclass(frozen=True)
class TemplateAnswer:
    text: str
    with_subscription: bool = False


ABILITIES = (
    "🤖 <b>Что я умею</b>\n\n"
    "• отвечаю на вопросы и объясняю сложное простыми словами\n"
    "• пишу и редактирую тексты\n"
    "• помогаю с кодом и разбираю ошибки\n"
    "• помню контекст последних сообщений\n"
    "• считаю лимиты и выдаю Pro-подписку\n\n"
    "Сейчас включён демо-режим — ответы заготовлены, "
    "чтобы можно было посмотреть сценарии без AI."
)

EXAMPLES = (
    "💡 <b>Примеры запросов</b>\n\n"
    "В полной версии сюда можно написать:\n"
    "• «Объясни, что такое API, простыми словами»\n"
    "• «Напиши текст для поста о запуске бота»\n"
    "• «Почему Python падает с KeyError?»\n"
    "• «Составь план изучения Python на месяц»\n\n"
    "В демо-режиме я отвечу заготовкой, но покажу, как устроен диалог."
)

DEFAULT = (
    "🧪 <b>Демо-режим</b>\n\n"
    "Пока я отвечаю по шаблону — AI подключим следующим шагом.\n"
    "Зато уже работают меню, лимиты и подписка. Выбери, что показать 👇"
)

GREETING = (
    "Привет! 👋\n\n"
    "Я демо-ассистент: показываю, как будет работать бот. "
    "Нажми кнопку ниже или напиши вопрос."
)

CODE = (
    "💻 <b>Про код</b>\n\n"
    "В полной версии я разбираю ошибки, объясняю чужой код "
    "и предлагаю решения с примерами.\n\n"
    "Пока могу показать, как это будет выглядеть — жми «Примеры»."
)

THANKS = (
    "Всегда пожалуйста 🙂\n\n"
    "Если хочешь посмотреть остальное — кнопки ниже."
)


def contact_text(settings: Settings) -> str:
    return (
        "📞 <b>Связаться</b>\n\n"
        f"Автор: {esc(settings.contact_username)}\n\n"
        "Напиши — покажу полную версию с AI, расскажу про стек "
        "и помогу запустить такого бота для твоей задачи."
    )


def reply(text: str) -> TemplateAnswer:
    """Простой роутер по ключевым словам — без AI, но уже по делу."""
    normalized = (text or "").lower().strip()

    if any(
        word in normalized
        for word in (
            "цена",
            "стоим",
            "стоит",
            "почём",
            "почем",
            "подписк",
            "тариф",
            "pro",
            "оплат",
            "price",
        )
    ):
        return TemplateAnswer(text="", with_subscription=True)

    if any(word in normalized for word in ("привет", "здравств", "хай", "добрый")):
        return TemplateAnswer(text=GREETING)

    if any(word in normalized for word in ("код", "python", "питон", "ошибк", "баг", "программ")):
        return TemplateAnswer(text=CODE)

    if any(word in normalized for word in ("умеешь", "можешь", "функци", "возможност")):
        return TemplateAnswer(text=ABILITIES)

    if any(word in normalized for word in ("спасибо", "благодар")):
        return TemplateAnswer(text=THANKS)

    return TemplateAnswer(text=DEFAULT)
