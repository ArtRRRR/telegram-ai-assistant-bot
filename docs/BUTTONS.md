# Кнопки и переходы

Визуальная версия: [buttons.svg](buttons.svg) · [buttons.png](buttons.png).

## Схема

```mermaid
flowchart TD
    START["/start, /menu"] --> MENU["Главное меню<br/>demo_menu"]
    MENU -->|"demo:abilities"| AB["Экран «Что умеет»"]
    MENU -->|"demo:examples"| EX["Экран «Примеры»"]
    MENU -->|"demo:contact"| CT["Экран «Связаться»"]
    MENU -->|"sub:show"| PRO["Экран Pro"]
    MENU -->|"reset"| RST["Сброс контекста"]

    AB -.->|"demo_menu"| MENU
    EX -.->|"demo_menu"| MENU
    CT -.->|"demo_menu"| MENU

    PRO -->|"sub:buy"| PAY{"PAYMENTS_MODE"}
    PRO -->|"demo:menu"| MENU
    PAY -->|"demo"| PD["Pro + DEMO_PRO_DAYS<br/>заглушка «плату не беру»"]
    PAY -->|"stars"| PS["sendInvoice XTR<br/>pre_checkout → successful_payment<br/>Pro + PRO_DAYS"]

    TEXT["Текст (не команда)"] --> Q{"Лимит?"}
    Q -->|"да"| LIM["Экран лимита"]
    Q -->|"нет"| MODE{"BOT_MODE"}
    MODE -->|"template"| TPL["Шаблонный ответ + demo_menu"]
    MODE -->|"ai"| AI["LLM + контекст → ответ"]
    TEXT -->|"цена / подписка / тариф"| PRO
```

## Кнопки и callback_data

| Кнопка | callback_data | Где обрабатывается | Что делает |
|---|---|---|---|
| Что умеет | `demo:abilities` | `handlers/demo.py` | редактирует сообщение на список возможностей + `demo_menu` |
| Примеры | `demo:examples` | `handlers/demo.py` | редактирует на примеры запросов + `demo_menu` |
| Связаться | `demo:contact` | `handlers/demo.py` | редактирует на контакт + `demo_menu` |
| Pro-подписка | `sub:show` | `handlers/subscription.py` | редактирует на экран тарифа + `subscription_menu` |
| Купить / Включить Pro | `sub:buy` | `handlers/subscription.py` | `demo` — включает Pro на `DEMO_PRO_DAYS`; `stars` — отправляет счёт |
| В меню | `demo:menu` | `handlers/demo.py` | возвращает экран главного меню + `demo_menu` |
| Сбросить контекст | `reset` | `handlers/start.py` | удаляет `chat_messages`, отвечает alert; экран не меняется |

## Команды

| Команда | Что делает |
|---|---|
| `/start`, `/menu` | главное меню |
| `/help` | справка |
| `/reset` | очищает контекст и присылает подтверждение |
| `/subscribe` | экран Pro |
| `/admin` | статистика (только `ADMIN_IDS`) |
| `/grant`, `/ban`, `/unban`, `/broadcast`, `/cancel` | админские действия |

## Поведение текста

1. Сообщение проходит middleware: сессия БД → пользователь → антифлуд → настройки.
2. `quota.try_consume()` списывает сообщение; при исчерпании лимита бот
   отвечает экраном лимита.
3. `BOT_MODE=template` — ответ из `templates.py` + `demo_menu`.
4. `BOT_MODE=ai` — запрос в LLM с историей, ответ сохраняется в БД.
5. Если в тексте есть «цена», «стоимость», «подписка», «тариф», «pro»,
   «оплата» — показывается экран Pro.
6. В режиме AI при остатке ≤ 3 сообщений добавляется подсказка про лимит.

## Оплата

- `PAYMENTS_MODE=demo`: кнопка `sub:buy` не создаёт счёт, а показывает
  сообщение «Это шаблонный вариант — плату не беру» и включает Pro на
  `DEMO_PRO_DAYS` дней.
- `PAYMENTS_MODE=stars`: бот отправляет инвойс в XTR; `pre_checkout_query`
  проверяет payload, валюту и сумму; `successful_payment` идемпотентно
  активирует Pro по `telegram_payment_charge_id`.

## Заметки

- Все demo-экраны используют одну клавиатуру `demo_menu`.
- `sub:buy` в demo-режиме отправляет **новое** сообщение, а не редактирует
  текущее.
- `reset` не меняет экран, только очищает историю.
