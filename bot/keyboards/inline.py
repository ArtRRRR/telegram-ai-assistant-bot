from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from bot.config import Settings


def demo_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🤖 Что умеет", callback_data="demo:abilities"),
                InlineKeyboardButton(text="💡 Примеры", callback_data="demo:examples"),
            ],
            [InlineKeyboardButton(text="⭐ Pro-подписка", callback_data="sub:show")],
            [InlineKeyboardButton(text="📞 Связаться", callback_data="demo:contact")],
            [InlineKeyboardButton(text="🧹 Сбросить контекст", callback_data="reset")],
        ]
    )


def subscription_menu(settings: Settings, is_pro: bool) -> InlineKeyboardMarkup:
    if not settings.payments_enabled:
        buy_label = "😉 Включить Pro (демо)"
    elif is_pro:
        buy_label = "⭐ Продлить Pro"
    else:
        buy_label = f"⭐ Купить Pro — {settings.pro_price_stars} Stars"

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=buy_label, callback_data="sub:buy")],
            [InlineKeyboardButton(text="⬅️ В меню", callback_data="demo:menu")],
        ]
    )
