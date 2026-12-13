from __future__ import annotations

import logging

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command
from aiogram.types import (
    CallbackQuery,
    LabeledPrice,
    Message,
    PreCheckoutQuery,
)
from sqlalchemy.ext.asyncio import AsyncSession

from bot.config import Settings
from bot.db.models import User
from bot.db.repo import activate_subscription, register_payment
from bot.keyboards.inline import subscription_menu
from bot.services.payments import parse_days, pre_checkout_ok, pro_payload
from bot.services.quota import get_quota
from bot.texts import messages as t

logger = logging.getLogger(__name__)
router = Router(name="subscription")


@router.message(Command("subscribe"))
async def cmd_subscribe(
    message: Message,
    user: User,
    session: AsyncSession,
    settings: Settings,
) -> None:
    quota = await get_quota(session, user, settings)
    await message.answer(
        t.subscribe_text(user, quota, settings),
        reply_markup=subscription_menu(settings, quota.is_pro),
    )


@router.callback_query(F.data == "sub:show")
async def cb_show(
    callback: CallbackQuery,
    user: User,
    session: AsyncSession,
    settings: Settings,
) -> None:
    quota = await get_quota(session, user, settings)
    text = t.subscribe_text(user, quota, settings)
    keyboard = subscription_menu(settings, quota.is_pro)

    if callback.message is not None:
        try:
            await callback.message.edit_text(text, reply_markup=keyboard)
        except TelegramBadRequest:
            await callback.message.answer(text, reply_markup=keyboard)
    await callback.answer()


@router.callback_query(F.data == "sub:buy")
async def cb_buy(
    callback: CallbackQuery,
    user: User,
    session: AsyncSession,
    settings: Settings,
) -> None:
    quota = await get_quota(session, user, settings)

    if quota.is_pro and user.sub_until:
        await callback.answer(
            f"Pro уже активен до {user.sub_until:%d.%m.%Y}", show_alert=True
        )
        return

    # Демо-режим: платёж — заглушка «это шаблон, плату не беру».
    if not settings.payments_enabled:
        until = await activate_subscription(session, user, settings.demo_pro_days)
        await callback.answer()
        if callback.message is not None:
            await callback.message.answer(t.demo_payment_text(until, settings))
        return

    await callback.bot.send_invoice(
        chat_id=callback.from_user.id,
        title="AI-ассистент Pro",
        description=(
            f"{settings.pro_daily_messages} сообщений в день "
            f"на {settings.pro_days} дней"
        ),
        payload=pro_payload(settings),
        provider_token="",
        currency="XTR",
        prices=[LabeledPrice(label="Pro", amount=settings.pro_price_stars)],
    )
    await callback.answer()


@router.pre_checkout_query()
async def pre_checkout(query: PreCheckoutQuery, settings: Settings) -> None:
    ok = pre_checkout_ok(
        settings, query.invoice_payload, query.currency, query.total_amount
    )
    await query.answer(
        ok=ok,
        error_message=None if ok else "Счёт устарел. Открой /subscribe заново.",
    )


@router.message(F.successful_payment)
async def on_paid(
    message: Message,
    user: User,
    session: AsyncSession,
    settings: Settings,
) -> None:
    payment = message.successful_payment
    days = parse_days(payment.invoice_payload)
    if days is None:
        logger.warning("Неизвестный payload платежа: %r", payment.invoice_payload)
        await message.answer("⚠️ Не удалось распознать платёж. Напиши администратору.")
        return

    created = await register_payment(
        session,
        user,
        charge_id=payment.telegram_payment_charge_id,
        stars=payment.total_amount,
        days=days,
    )
    until = f"{user.sub_until:%d.%m.%Y}" if user.sub_until else "—"

    if created:
        await message.answer(
            f"✅ <b>Оплата получена!</b>\n\n"
            f"Pro активен до <b>{until}</b>.\nСпасибо за поддержку 💛"
        )
    else:
        await message.answer(
            f"Этот платёж уже был учтён. Pro действует до <b>{until}</b>."
        )
