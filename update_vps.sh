#!/bin/bash

# Скрипт обновления VibeSound Mini API на VPS
# Использование: ./update_vps.sh [vps_user@vps_ip]

set -e

# Конфигурация
VPS_USER="${1:-vibesound}"
VPS_HOST="${2:-your-vps-ip}"
VPS_DIR="/home/vibesound/vibesound-mini"
SSH_KEY="${3:-~/.ssh/id_rsa}"

echo "🔄 Начало обновления на VPS: $VPS_USER@$VPS_HOST"
echo ""

# Проверка SSH ключа
if [ ! -f "$SSH_KEY" ]; then
    echo "❌ SSH ключ не найден: $SSH_KEY"
    exit 1
fi

# Остановка сервиса
echo "🛑 Остановка сервиса..."
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" "sudo systemctl stop vibesound-mini"
echo "✅ Сервис остановлен"
echo ""

# Копирование новых файлов
echo "📤 Копирование новых файлов..."
rsync -avz -e "ssh -i $SSH_KEY" \
    --exclude='.git' \
    --exclude='__pycache__' \
    --exclude='*.pyc' \
    --exclude='*.db' \
    --exclude='*.db-wal' \
    --exclude='*.db-shm' \
    --exclude='.pytest_cache' \
    --exclude='.ruff_cache' \
    --exclude='.coverage' \
    --exclude='htmlcov' \
    --exclude='dist' \
    --exclude='build' \
    --exclude='*.egg-info' \
    --exclude='examples/*.mp3' \
    --exclude='examples/*.wav' \
    --exclude='examples/*.ogg' \
    --exclude='examples/*.m4a' \
    --exclude='examples/*.flac' \
    --exclude='examples/*.txt' \
    --exclude='examples/.env' \
    --exclude='examples/__pycache__' \
    . "$VPS_USER@$VPS_HOST:$VPS_DIR/"

echo "✅ Файлы обновлены"
echo ""

# Обновление зависимостей
echo "📦 Обновление зависимостей..."
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" << 'ENDSSH'
cd /home/vibesound/vibesound-mini
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
echo "✅ Зависимости обновлены"
ENDSSH

echo "✅ Зависимости обновлены"
echo ""

# Перезапуск сервиса
echo "▶️ Перезапуск сервиса..."
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" "sudo systemctl restart vibesound-mini"
echo "✅ Сервис перезапущен"
echo ""

# Проверка статуса
echo "📊 Проверка статуса..."
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" "sudo systemctl status vibesound-mini --no-pager -l"
echo ""

# Проверка логов
echo "📝 Последние логи:"
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" "sudo journalctl -u vibesound-mini -n 20 --no-pager"
echo ""

echo "✅ Обновление завершено!"
echo ""
echo "🌐 Проверка API:"
echo "  curl http://$VPS_HOST:8000/health"
echo "  curl \"http://$VPS_HOST:8000/api/search?q=queen&limit=1\""
