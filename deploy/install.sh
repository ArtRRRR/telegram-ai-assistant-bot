#!/usr/bin/env bash
# Установка бота на Ubuntu/Debian без Docker: venv + systemd.
# Запускать от root: bash deploy/install.sh
set -euo pipefail

APP_DIR="${APP_DIR:-/opt/tg-ai-bot}"
SERVICE="tg-ai-bot"

if [ "$(id -u)" -ne 0 ]; then
  echo "Запусти от root: sudo bash deploy/install.sh"
  exit 1
fi

cd "$APP_DIR"

if [ ! -f .env ]; then
  cp .env.example .env
  chmod 600 .env
  echo "Создан .env. Заполни BOT_TOKEN и ADMIN_IDS, затем запусти скрипт снова."
  exit 0
fi

python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt

id -u bot >/dev/null 2>&1 || adduser --system --group bot
mkdir -p data
chown -R bot:bot "$APP_DIR"
chmod 600 .env

install -m 644 deploy/tg-ai-bot.service "/etc/systemd/system/${SERVICE}.service"
systemctl daemon-reload
systemctl enable "$SERVICE"
systemctl restart "$SERVICE"

echo
echo "Готово. Статус:"
systemctl --no-pager --lines=8 status "$SERVICE" || true
echo
echo "Логи: journalctl -u ${SERVICE} -f"
