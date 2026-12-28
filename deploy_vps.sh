#!/bin/bash

# Скрипт автоматического деплоя VibeSound Mini API на VPS
# Использование: ./deploy_vps.sh [vps_user@vps_ip]

set -e

# Конфигурация
VPS_USER="${1:-vibesound}"
VPS_HOST="${2:-your-vps-ip}"
VPS_DIR="/home/vibesound/vibesound-mini"
SSH_KEY="${3:-~/.ssh/id_rsa}"

echo "🚀 Начало деплоя на VPS: $VPS_USER@$VPS_HOST"
echo "📁 Целевая директория: $VPS_DIR"
echo ""

# Проверка SSH ключа
if [ ! -f "$SSH_KEY" ]; then
    echo "❌ SSH ключ не найден: $SSH_KEY"
    echo "Установите ключ или укажите другой путь"
    exit 1
fi

# Проверка наличия SSH ключа на VPS
echo "🔍 Проверка SSH ключа на VPS..."
ssh -i "$SSH_KEY" -o StrictHostKeyChecking=no "$VPS_USER@$VPS_HOST" "echo 'SSH ключ доступен'"

if [ $? -ne 0 ]; then
    echo "❌ Не удалось подключиться к VPS"
    echo "Проверьте:"
    echo "  1. IP адрес и пользователь верны"
    echo "  2. SSH ключ настроен"
    echo "  3. Firewall разрешает SSH (22 порт)"
    exit 1
fi

echo "✅ Подключение к VPS успешно установлено"
echo ""

# Создание директории на VPS
echo "📁 Создание директории на VPS..."
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" "mkdir -p $VPS_DIR"

# Копирование файлов на VPS
echo "📤 Копирование файлов на VPS..."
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

echo "✅ Файлы скопированы на VPS"
echo ""

# Установка зависимостей на VPS
echo "📦 Установка зависимостей на VPS..."
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" << 'ENDSSH'
cd /home/vibesound/vibesound-mini

# Создание виртуального окружения
python3 -m venv venv
source venv/bin/activate

# Обновление pip
pip install --upgrade pip

# Установка зависимостей
pip install -r requirements.txt

echo "✅ Зависимости установлены"
ENDSSH

echo "✅ Зависимости установлены на VPS"
echo ""

# Создание .env файла
echo "⚙️ Создание .env файла..."
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" << 'ENDSSH'
cd /home/vibesound/vibesound-mini

if [ ! -f .env ]; then
    cp .env.example .env
    echo "✅ .env создан"
else
    echo "ℹ️ .env уже существует, пропускаем"
fi
ENDSSH

echo "✅ .env создан"
echo ""

# Создание systemd сервиса
echo "🔧 Создание systemd сервиса..."
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" << 'ENDSSH'
cd /home/vibesound/vibesound-mini

# Создание systemd сервиса
sudo tee /etc/systemd/system/vibesound-mini.service > /dev/null << 'EOF'
[Unit]
Description=VibeSound Mini API
After=network.target

[Service]
Type=simple
User=vibesound
WorkingDirectory=/home/vibesound/vibesound-mini
Environment="PATH=/home/vibesound/vibesound-mini/venv/bin"
ExecStart=/home/vibesound/vibesound-mini/venv/bin/python main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Активация сервиса
sudo systemctl daemon-reload
sudo systemctl enable vibesound-mini

echo "✅ Systemd сервис создан"
ENDSSH

echo "✅ Systemd сервис создан"
echo ""

# Запуск сервиса
echo "▶️ Запуск сервиса..."
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" << 'ENDSSH'
sudo systemctl start vibesound-mini
sudo systemctl status vibesound-mini --no-pager -l
ENDSSH

echo ""
echo "✅ Деплой завершен!"
echo ""
echo "📊 Проверка статуса:"
echo "  sudo systemctl status vibesound-mini"
echo "  sudo journalctl -u vibesound-mini -f"
echo ""
echo "🌐 Доступ к API:"
echo "  http://$VPS_HOST:8000/health"
echo "  http://$VPS_HOST:8000/api/search?q=queen&limit=1"
echo ""
echo "📝 Логи:"
echo "  sudo journalctl -u vibesound-mini -f"
echo ""
echo "🛑 Остановка:"
echo "  sudo systemctl stop vibesound-mini"
echo ""
echo "🔄 Перезапуск:"
echo "  sudo systemctl restart vibesound-mini"
