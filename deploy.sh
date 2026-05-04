#!/bin/bash
# Запускай на своей машине: bash deploy.sh
# Копирует проект на сервер и перезапускает бота

SERVER="ubuntu@YOUR_EC2_IP"   # замени на свой IP
REMOTE_DIR="/home/ubuntu/telegrambot"

echo "==> Синхронизация файлов..."
rsync -avz --exclude='.env' \
           --exclude='venv/' \
           --exclude='__pycache__/' \
           --exclude='data/bot.db' \
           --exclude='.git/' \
  ./ "$SERVER:$REMOTE_DIR/"

echo "==> Перезапуск бота..."
ssh "$SERVER" "cd $REMOTE_DIR && \
  source venv/bin/activate && \
  pip install -r requirements.txt -q && \
  sudo systemctl restart telegrambot"

echo "==> Готово! Статус:"
ssh "$SERVER" "sudo systemctl status telegrambot --no-pager -l"
