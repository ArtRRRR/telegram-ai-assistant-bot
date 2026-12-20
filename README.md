# AI-ассистент — Telegram-бот

Портфолио-кейс: Telegram-бот с меню, лимитами, подпиской и админкой.
Работает в двух режимах: **AI** (настоящие ответы через Gemini) и
**template** (прототип на заготовках без внешнего API).

## Что демонстрирует

- **aiogram 3**: роутеры, middleware, FSM, инлайн-клавиатуры, платежи
- **SQLAlchemy 2 (async)**: модели, репозиторий, идемпотентность платежей
- **Лимиты без гонок**: `INSERT ... ON CONFLICT DO UPDATE` с условием
- **Монетизация**: Telegram Stars + демо-заглушка
- **Инфраструктура**: Docker, PostgreSQL, Redis, systemd, тесты

## Что уже работает

| Возможность | Статус |
|---|---|
| Меню на кнопках: «Что умеет», «Примеры», «Связаться» | ✅ |
| Ответы по ключевым словам (цена, привет, код, спасибо) | ✅ |
| Лимит 10 сообщений в день, Pro — 200 | ✅ |
| Pro-подписка: демо-заглушка «плату не беру» | ✅ |
| Настоящие Telegram Stars (код готов, выключен) | ⚙️ `PAYMENTS_MODE=stars` |
| Админка: статистика, выдача Pro, бан, рассылка | ✅ |
| Контекст диалога и `/reset` | ✅ (в режиме AI) |
| Настоящий AI-ответ | ✅ Gemini (`gemini-3.5-flash-lite`) |

## Стек

- Python 3.13, aiogram 3
- SQLAlchemy 2 async + SQLite (локально) / PostgreSQL (прод)
- pydantic-settings, Redis (FSM в проде)
- OpenAI-совместимый клиент (Gemini / DeepSeek / OpenAI / OpenRouter)
- Docker, docker compose, systemd

## Структура

```
tg-ai-bot/
├── bot/
│   ├── main.py              # запуск, middleware, роутеры
│   ├── config.py            # настройки из .env
│   ├── db/                  # модели и репозиторий
│   ├── services/            # квоты, LLM, платежи, шаблоны
│   ├── handlers/            # start, demo, chat, subscription, admin
│   ├── middlewares/         # сессия БД, пользователь, антифлуд
│   ├── keyboards/, texts/, utils/
├── tests/                   # pytest
├── scripts/demo.py          # демо без Telegram
├── deploy/                  # systemd-юнит
├── Dockerfile, docker-compose.yml
└── .env.example
```

Архитектура: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) ·
блок-схема: [docs/architecture.svg](docs/architecture.svg) ·
кнопки: [docs/BUTTONS.md](docs/BUTTONS.md) · [docs/buttons.svg](docs/buttons.svg).

## Быстрый старт (Windows)

```powershell
cd tg-ai-bot
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
copy .env.example .env
```

В `.env` вставь токен от [@BotFather](https://t.me/BotFather) и свой ID
(узнать: [@userinfobot](https://t.me/userinfobot)):

```env
BOT_TOKEN=123456789:AA...
ADMIN_IDS=123456789
```

Если провайдер блокирует Telegram API, добавь прокси своего VPN-клиента:

```env
TELEGRAM_PROXY=http://127.0.0.1:10809
# или socks5://127.0.0.1:10808
```

Запуск:

```powershell
.\.venv\Scripts\python.exe -m bot.main
```

> Если `py` по умолчанию указывает на несуществующую версию, используй
> `py -3.13` или полный путь к `python.exe`.

## Режимы работы

**`BOT_MODE=template`** (по умолчанию) — прототип: кнопки и заготовленные
ответы. AI не нужен, ключ не нужен.

**`BOT_MODE=ai`** — настоящие ответы:

```env
BOT_MODE=ai
LLM_PROVIDER=deepseek
LLM_API_KEY=sk-...
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_MODEL=deepseek-chat
```

Подойдёт любой OpenAI-совместимый провайдер (DeepSeek, OpenAI, OpenRouter).
Если ключа нет — бот сам перейдёт в mock-режим и не упадёт.

Пошаговая инструкция с получением ключа, проверкой и разбором ошибок:
[docs/AI_SETUP.md](docs/AI_SETUP.md).

Для LLM-запросов через тот же VPN httpx читает переменную окружения:

```powershell
$env:HTTPS_PROXY = 'http://127.0.0.1:10809'
```

## Если Telegram API недоступен

`api.telegram.org` может не открываться напрямую (типично для части
российских провайдеров). Решение — указать прокси VPN-клиента:

```env
TELEGRAM_PROXY=http://127.0.0.1:10809    # HTTP-прокси
# TELEGRAM_PROXY=socks5://127.0.0.1:10808  # SOCKS5
```

Проверить, что прокси видит Telegram, можно так:

```powershell
curl.exe -x http://127.0.0.1:10809 https://api.telegram.org
```

## Кнопки

| Кнопка | Что делает |
|---|---|
| 🤖 Что умеет | список возможностей |
| 💡 Примеры | примеры запросов |
| ⭐ Pro-подписка | тариф, лимиты, кнопка покупки |
| 📞 Связаться | контакт автора |
| 🧹 Сбросить контекст | очищает историю диалога |

## Оплата

**Демо (по умолчанию):** `PAYMENTS_MODE=demo`. Кнопка покупки не берёт денег,
показывает «это шаблонный вариант — плату не беру» и включает Pro на
`DEMO_PRO_DAYS` дней, чтобы можно было посмотреть лимиты.

**Боевой режим:** `PAYMENTS_MODE=stars`. Тогда открывается настоящий счёт в
Telegram Stars (валюта XTR), с pre-checkout-валидацией и идемпотентной
активацией по `telegram_payment_charge_id`. Ничего дописывать не нужно.

## Админка

Команды доступны только ID из `ADMIN_IDS`:

```
/admin                — статистика
/grant 123456789 30   — выдать Pro на 30 дней
/ban 123456789        — забанить
/unban 123456789      — разбанить
/broadcast            — рассылка (текст следующим сообщением)
/cancel               — отменить рассылку
```

## Тесты

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Покрыто: лимиты и их сброс по дням, возврат сообщения при ошибке LLM,
идемпотентность платежей, продление подписки, обрезка контекста,
шаблонные ответы, разбиение длинных сообщений, а также сквозные сценарии
`/start`, вопрос о цене, ответ по шаблону и колбэк кнопки — через настоящий
Dispatcher с подменённым Telegram API.

Демо без Telegram (БД + лимиты + шаблоны):

```powershell
.\.venv\Scripts\python.exe -m scripts.demo
```

## Деплой на VPS (Ubuntu 22.04/24.04)

Нужен VPS с Ubuntu и доступом root/sudo. Ниже два пути: Docker
(рекомендую) и systemd без Docker.

### 0. Проверка доступа к Telegram

На сервере:

```bash
curl -sS -m 10 -o /dev/null -w '%{http_code}\n' https://api.telegram.org
```

`200`/`404` — доступ есть. Таймаут — Telegram заблокирован и на VPS:
подними на сервере прокси/WARP и укажи его в `TELEGRAM_PROXY`.

### 1. Перенос кода с Windows

```powershell
# из папки, где лежит tg-ai-bot
tar -czf tg-ai-bot.tar.gz --exclude=.venv --exclude=data --exclude=.env --exclude=__pycache__ tg-ai-bot
scp .\tg-ai-bot.tar.gz root@IP_СЕРВЕРА:/root/
```

### 2. Docker (рекомендуется)

```bash
ssh root@IP_СЕРВЕРА
curl -fsSL https://get.docker.com | sh

mkdir -p /opt
tar -xzf /root/tg-ai-bot.tar.gz -C /opt
cd /opt/tg-ai-bot

cp .env.example .env
nano .env        # BOT_TOKEN, ADMIN_IDS, TELEGRAM_PROXY (если нужен)
chmod 600 .env

docker compose up -d --build
docker compose logs -f bot
```

Compose сам поднимает PostgreSQL и Redis и подставляет `DATABASE_URL`
и `REDIS_URL` — в `.env` их трогать не нужно.

### 3. Без Docker (systemd + SQLite)

```bash
apt update && apt install -y python3 python3-venv
mkdir -p /opt
tar -xzf /root/tg-ai-bot.tar.gz -C /opt
cd /opt/tg-ai-bot

python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

cp .env.example .env
nano .env        # BOT_TOKEN, ADMIN_IDS; DATABASE_URL оставь sqlite
chmod 600 .env

bash deploy/install.sh
journalctl -u tg-ai-bot -f
```

`install.sh` создаст системного пользователя `bot`, поставит unit и запустит
сервис. Повторный запуск обновляет зависимости и перезапускает бота.

### 4. Важно

- Останови локального бота перед запуском на сервере: два polling-процесса
  с одним токеном конфликтуют (`409 Conflict`).
- `.env` не коммитится и должен иметь права `600`.
- Обновление кода: повтори `scp` + `docker compose up -d --build`
  (или `bash deploy/install.sh` в venv-варианте).

## Как это продавать

1. **Позиционирование.** Не «телеграм-бот», а «ассистент, который снимает
   рутину»: отвечает клиентам, пишет тексты, разбирает заявки.
2. **Пакеты.**
   - Демо/портфолио — бесплатно (этот бот).
   - Базовый бот на заказ — 15–25 тыс. ₽.
   - Бот с оплатой и админкой — 30–50 тыс. ₽.
   - Поддержка и доработки — 3–5 тыс. ₽/мес.
3. **Где искать первых.** Чаты предпринимателей, знакомые с бизнесом,
   Kwork/FL, локальные сообщества. Первые 2–3 кейса — по себестоимости,
   дальше по прайсу.
4. **Что показывать.** Ссылка на этого бота + репозиторий + 30-секундное
   видео сценария «написал → получил ответ → оплатил Pro».
5. **Следующий кейс для портфолио.** Бот записи/заказов для салона или
   доставки — там видны каталог, корзина и оплата.

## Roadmap

- [ ] Webhook + nginx вместо polling (для нагрузки)
- [ ] Alembic-миграции вместо `create_all`
- [ ] Стриминг ответа (редактирование сообщения на лету)
- [ ] Telegram Mini App с историей диалогов
- [ ] Аналитика: токены, стоимость, конверсия в Pro
- [ ] Мультиязычность (ru/en)
