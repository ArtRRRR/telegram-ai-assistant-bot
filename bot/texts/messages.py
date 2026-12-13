from __future__ import annotations

from datetime import datetime

from bot.config import Settings
from bot.db.models import User
from bot.services.quota import Quota
from bot.utils.text import esc, plural_ru


def start_text(user: User, settings: Settings) -> str:
    name = esc(user.first_name or "друг")
    return (
        f"👋 <b>Привет, {name}!</b>\n\n"
        "Я — AI-ассистент: отвечаю на вопросы, помогаю с текстами, кодом и идеями.\n\n"
        f"🎁 Бесплатно: <b>{settings.free_daily_messages}</b> сообщений в день\n"
        f"⭐ Pro: <b>{settings.pro_daily_messages}</b> сообщений в день — "
        f"{settings.pro_price_stars} Stars / {settings.pro_days} дней\n\n"
        "Выбери, что интересует 👇 Или просто напиши сообщение."
    )


def help_text(settings: Settings) -> str:
    return (
        "<b>Что я умею</b>\n"
        "• отвечаю на вопросы и объясняю сложное простыми словами\n"
        "• пишу и редактирую тексты\n"
        "• помогаю с кодом и ошибками\n"
        f"• помню контекст последних {settings.context_messages} сообщений\n\n"
        "<b>Команды</b>\n"
        "/start — главное меню\n"
        "/menu — меню возможностей\n"
        "/subscribe — подписка Pro\n"
        "/reset — очистить контекст\n"
        "/help — эта справка"
    )


def subscribe_text(user: User, quota: Quota, settings: Settings) -> str:
    if quota.is_pro and user.sub_until:
        status = f"<b>Pro до {user.sub_until:%d.%m.%Y}</b>"
    else:
        status = "<b>Бесплатный тариф</b>"

    lines = [
        "⭐ <b>Pro-подписка</b>",
        "",
        f"Статус: {status}",
        f"Сегодня: <b>{quota.used}</b> из <b>{quota.limit}</b> сообщений",
        "",
        "<b>Что даёт Pro</b>",
        f"• <b>{settings.pro_daily_messages}</b> сообщений в день "
        f"вместо {settings.free_daily_messages}",
        "• расширенный контекст диалога",
        "• поддержка проекта",
        "",
        f"<b>Цена:</b> {settings.pro_price_stars} ⭐ Stars за {settings.pro_days} дней.",
        "Оплата проходит прямо в Telegram — карта не нужна.",
    ]

    if not settings.payments_enabled:
        lines += [
            "",
            "😉 Сейчас включён <b>демо-режим</b>: это шаблон, плату не беру. "
            "Кнопка ниже просто включит Pro для демонстрации.",
        ]

    return "\n".join(lines)


def demo_payment_text(until: datetime, settings: Settings) -> str:
    return (
        "😉 <b>Это шаблонный вариант — плату за него не беру</b>\n\n"
        f"Pro включён на <b>{settings.demo_pro_days} дн.</b> "
        f"до <b>{until:%d.%m.%Y}</b>, чтобы можно было посмотреть, как всё работает.\n\n"
        "В боевой версии здесь открылся бы счёт в Telegram Stars."
    )


def limit_text(quota: Quota, settings: Settings) -> str:
    if quota.is_pro:
        return (
            "⏳ <b>На сегодня всё</b>\n\n"
            f"Лимит Pro — {settings.pro_daily_messages} сообщений в день. "
            "Возвращайся завтра 🙂"
        )

    return (
        "⏳ <b>Лимит на сегодня исчерпан</b>\n\n"
        f"На бесплатном тарифе — {settings.free_daily_messages} сообщений в день.\n"
        f"В Pro — {settings.pro_daily_messages} сообщений в день.\n\n"
        "Открыть подписку: /subscribe"
    )


def quota_footer(quota: Quota) -> str:
    word = plural_ru(quota.remaining, "сообщение", "сообщения", "сообщений")
    return (
        f"Осталось <b>{quota.remaining}</b> {word} сегодня · /subscribe"
    )


def llm_error_text() -> str:
    return (
        "⚠️ <b>Не смог получить ответ</b>\n\n"
        "Сервис временно недоступен. Сообщение не списано — "
        "попробуй ещё раз через минуту."
    )


def admin_stats(stats: dict[str, int]) -> str:
    return (
        "📊 <b>Статистика</b>\n\n"
        f"👥 Пользователей: <b>{stats['total_users']}</b> "
        f"(Pro: {stats['pro_users']}, бан: {stats['banned']})\n"
        f"🆕 Новых сегодня: {stats['new_today']}\n"
        f"💬 Сообщений сегодня: {stats['messages_today']}\n"
        f"⭐ Stars за всё время: {stats['stars_total']}\n\n"
        "<b>Команды</b>\n"
        "/grant id дни — выдать Pro\n"
        "/ban id — забанить\n"
        "/unban id — разбанить\n"
        "/broadcast — рассылка"
    )
