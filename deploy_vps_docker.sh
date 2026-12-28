#!/bin/bash

# Скрипт быстрого деплоя VibeSound Mini API на VPS с Docker
# Использование: ./deploy_vps_docker.sh [vps_user@vps_ip]

set -e

# Конфигурация
VPS_USER="${1:-vibesound}"
VPS_HOST="${2:-your-vps-ip}"
VPS_DIR="/home/vibesound/vibesound-mini"
SSH_KEY="${3:-~/.ssh/id_rsa}"

echo "🐳 Начало деплоя с Docker на VPS: $VPS_USER@$VPS_HOST"
echo ""

# Проверка SSH ключа
if [ ! -f "$SSH_KEY" ]; then
    echo "❌ SSH ключ не найден: $SSH_KEY"
    exit 1
fi

# Проверка наличия Docker
echo "🔍 Проверка Docker на VPS..."
ssh -i "$SSH_KEY" -o StrictHostKeyChecking=no "$VPS_USER@$VPS_HOST" "docker --version"

if [ $? -ne 0 ]; then
    echo "🐳 Установка Docker..."
    ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" << 'ENDSSH'
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER
echo "✅ Docker установлен"
ENDSSH
fi

echo "✅ Docker готов"
echo ""

# Создание директории
echo "📁 Создание директории..."
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" "mkdir -p $VPS_DIR"
echo "✅ Директория создана"
echo ""

# Копирование Dockerfile
echo "📤 Копирование Dockerfile..."
rsync -avz -e "ssh -i $SSH_KEY" Dockerfile "$VPS_USER@$VPS_HOST:$VPS_DIR/"
echo "✅ Dockerfile скопирован"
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

# Создание docker-compose.yml
echo "📄 Создание docker-compose.yml..."
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" << 'ENDSSH'
cd /home/vibesound/vibesound-mini

if [ ! -f docker-compose.yml ]; then
cat > docker-compose.yml << 'EOF'
version: '3.8'

services:
  vibesound-mini:
    build: .
    container_name: vibesound-mini
    restart: unless-stopped
    ports:
      - "127.0.0.1:8000:8000"
    environment:
      - PORT=8000
      - PUBLIC_BASE_URL=https://vibesound.duckdns.org/mini
      - CORS_ORIGINS=*
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
EOF
    echo "✅ docker-compose.yml создан"
else
    echo "ℹ️ docker-compose.yml уже существует"
fi
ENDSSH

echo "✅ docker-compose.yml создан"
echo ""

# Запуск контейнера
echo "▶️ Запуск контейнера..."
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" << 'ENDSSH'
cd /home/vibesound/vibesound-mini

# Остановка старого контейнера
docker stop vibesound-mini 2>/dev/null || true
docker rm vibesound-mini 2>/dev/null || true

# Запуск нового контейнера
docker build -t vibesound-mini .

docker run -d \
  --name vibesound-mini \
  --restart unless-stopped \
  -p 127.0.0.1:8000:8000 \
  vibesound-mini

echo "✅ Контейнер запущен"
ENDSSH

echo "✅ Контейнер запущен"
echo ""

# Проверка статуса
echo "📊 Проверка статуса..."
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" "docker ps --filter name=vibesound-mini"
echo ""

# Проверка логов
echo "📝 Последние логи:"
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" "docker logs vibesound-mini --tail 20"
echo ""

echo "✅ Деплой с Docker завершен!"
echo ""
echo "🌐 Доступ к API:"
echo "  http://$VPS_HOST:8000/health"
echo "  http://$VPS_HOST:8000/api/search?q=queen&limit=1"
echo ""
echo "📊 Статус контейнера:"
echo "  docker ps --filter name=vibesound-mini"
echo ""
echo "📝 Логи:"
echo "  docker logs vibesound-mini -f"
echo ""
echo "🛑 Остановка:"
echo "  docker stop vibesound-mini"
echo ""
echo "🔄 Перезапуск:"
echo "  docker restart vibesound-mini"
echo ""
echo "🗑️ Удаление:"
echo "  docker rm -f vibesound-mini"
