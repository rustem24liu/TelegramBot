#!/bin/bash
# Запускай ОДИН РАЗ на сервере после подключения по SSH:
# ssh ubuntu@YOUR_EC2_IP
# bash server_setup.sh

set -e

REMOTE_DIR="/home/ubuntu/telegrambot"

echo "==> Обновление системы..."
sudo apt update && sudo apt upgrade -y

echo "==> Установка Python..."
sudo apt install -y python3 python3-pip python3.10-venv git

echo "==> Создание папки проекта..."
mkdir -p "$REMOTE_DIR/data"

echo "==> Создание виртуального окружения..."
cd "$REMOTE_DIR"
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

echo "==> Установка systemd сервиса..."
sudo cp "$REMOTE_DIR/telegrambot.service" /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable telegrambot

echo ""
echo "✅ Готово! Теперь:"
echo "   1. Создай .env файл: nano $REMOTE_DIR/.env"
echo "   2. Запусти бота:     sudo systemctl start telegrambot"
echo "   3. Проверь статус:   sudo systemctl status telegrambot"
echo "   4. Смотри логи:      journalctl -u telegrambot -f"
