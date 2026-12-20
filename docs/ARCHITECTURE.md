# Архитектура бота

Визуальная версия: [architecture.svg](architecture.svg).
Схема кнопок: [BUTTONS.md](BUTTONS.md) · [buttons.svg](buttons.svg).

## Общая схема

```mermaid
flowchart TB
    U["Пользователь<br/>Telegram"] -->|"сообщения, кнопки"| API["Telegram Bot API"]
    A["Админ"] -->|"/admin, /grant, /ban"| API
    API -->|"long polling: getUpdates"| BOT
    BOT -->|"sendMessage / sendInvoice"| API

    subgraph VPS["VPS · Docker Compose"]
        BOT["bot · aiogram 3<br/>Dispatcher + middlewares + routers"]
        DB[("PostgreSQL<br/>users · daily_usage<br/>chat_messages · payments")]
        REDIS[("Redis<br/>FSM-состояния")]
        CFG["config.py · .env"]
        BOT -->|"SQLAlchemy async"| DB
        BOT -->|"FSM storage"| REDIS
        CFG -.->|"настройки при старте"| BOT
    end

    BOT -->|"HTTPS · OpenAI API"| LLM["LLM API<br/>Gemini / DeepSeek / OpenRouter"]
    BOT -->|"XTR · счёт"| STARS["Telegram Stars"]
    STARS -->|"successful_payment"| BOT
```

## Обработка сообщения

```mermaid
sequenceDiagram
    participant U as Пользователь
    participant TG as Telegram Bot API
    participant MW as Middlewares
    participant H as chat.py
    participant Q as quota.py
    participant DB as PostgreSQL
    participant L as LLM API

    U->>TG: текст
    TG->>MW: update (long polling)
    MW->>DB: get_or_create_user
    MW->>MW: throttle + ban-check
    MW->>H: on_text
    H->>Q: try_consume()
    Q->>DB: upsert daily_usage (атомарно)
    alt лимит исчерпан
        H-->>U: «Лимит на сегодня исчерпан»
    else bot_mode = template
        H-->>U: шаблонный ответ + меню
    else bot_mode = ai
        H->>DB: get_context(10)
        H->>L: system prompt + история
        L-->>H: ответ
        H->>DB: add_message(user / assistant)
        H-->>U: ответ (HTML, разбит на части)
    end
```

## Оплата Telegram Stars

```mermaid
sequenceDiagram
    participant U as Пользователь
    participant B as subscription.py
    participant TG as Telegram
    participant DB as PostgreSQL

    U->>B: /subscribe → «Купить Pro»
    B->>TG: sendInvoice (XTR, 150 ⭐)
    TG-->>U: счёт
    U->>TG: оплата
    TG->>B: pre_checkout_query
    B->>TG: answer(ok)
    TG->>B: successful_payment
    B->>DB: register_payment (идемпотентно)
    B->>DB: activate_subscription(+30 дней)
    B-->>U: «Pro активен до …»
```

В режиме `PAYMENTS_MODE=demo` вместо счёта бот показывает заглушку
«это шаблон, плату не беру» и включает Pro на `DEMO_PRO_DAYS` дней.

## Модель данных

```mermaid
erDiagram
    users ||--o{ daily_usage : "расход лимита"
    users ||--o{ chat_messages : "история диалога"
    users ||--o{ payments : "платежи"

    users {
        bigint id PK
        string username
        string first_name
        bool is_banned
        datetime sub_until
        datetime created_at
        int requests_total
    }
    daily_usage {
        bigint user_id PK
        date day PK
        int count
    }
    chat_messages {
        int id PK
        bigint user_id
        string role
        text content
        datetime created_at
    }
    payments {
        int id PK
        bigint user_id
        string charge_id
        int stars
        int days
        datetime created_at
    }
```

## Роутеры

| Роутер | Команды / callback | Назначение |
|---|---|---|
| `admin.py` | `/admin`, `/grant`, `/ban`, `/unban`, `/broadcast`, `/cancel` | только для `ADMIN_IDS` |
| `subscription.py` | `/subscribe`, `sub:show`, `sub:buy`, `pre_checkout_query`, `successful_payment` | тариф, счёт, активация Pro |
| `demo.py` | `demo:abilities`, `demo:examples`, `demo:contact`, `demo:menu` | меню и заглушки |
| `start.py` | `/start`, `/menu`, `/help`, `/reset`, `reset` | меню, справка, очистка контекста |
| `chat.py` | текст без команд, не-текст | лимит → template/AI → ответ |

## Слои кода

| Файл | Роль |
|---|---|
| `bot/main.py` | сборка Dispatcher, middleware, роутеров, polling |
| `bot/config.py` | настройки из `.env` (pydantic-settings) |
| `bot/middlewares/db.py` | сессия БД на апдейт, commit/rollback |
| `bot/middlewares/user.py` | создание пользователя, проверка бана |
| `bot/middlewares/throttle.py` | антифлуд |
| `bot/middlewares/context.py` | инъекция `settings` и `llm` в хендлеры |
| `bot/services/quota.py` | лимиты, атомарное списание, возврат |
| `bot/services/llm.py` | OpenAI-совместимый клиент + mock-режим |
| `bot/services/payments.py` | payload, проверка pre-checkout |
| `bot/services/templates.py` | ответы в режиме `template` |
| `bot/db/repo.py` | запросы к БД, подписка, платежи, статистика |
| `bot/handlers/*.py` | сценарии Telegram |
| `bot/texts/messages.py` | тексты сообщений |

## Инфраструктура

Docker Compose поднимает три сервиса:

- `bot` — приложение;
- `db` — PostgreSQL 16;
- `redis` — Redis 7 (FSM-состояния).

`DATABASE_URL` и `REDIS_URL` подставляются compose-файлом. Локально можно
запустить на SQLite (`DATABASE_URL=sqlite+aiosqlite:///./data/bot.db`) и
`MemoryStorage` без Redis.

## Режимы

- `BOT_MODE=template` — без AI, ответы из `templates.py`.
- `BOT_MODE=ai` — запросы в LLM (Gemini / DeepSeek / OpenRouter).
- `PAYMENTS_MODE=demo` — Pro-заглушка.
- `PAYMENTS_MODE=stars` — реальные Telegram Stars.
