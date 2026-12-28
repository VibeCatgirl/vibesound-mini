#!/bin/bash

# Скрипт мониторинга VibeSound Mini API
# Использование: ./monitor_vps.sh [vps_user@vps_ip]

VPS_USER="${1:-vibesound}"
VPS_HOST="${2:-your-vps-ip}"
SSH_KEY="${3:-~/.ssh/id_rsa}"

echo "📊 Мониторинг VibeSound Mini API на VPS: $VPS_USER@$VPS_HOST"
echo ""

# Проверка SSH ключа
if [ ! -f "$SSH_KEY" ]; then
    echo "❌ SSH ключ не найден: $SSH_KEY"
    exit 1
fi

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📊 Статус сервиса"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" "sudo systemctl status vibesound-mini --no-pager -l"
echo ""

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🐳 Статус контейнера (Docker)"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" "docker ps --filter name=vibesound-mini"
echo ""

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🌐 Проверка API"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Health check:"
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" "curl -s http://localhost:8000/health | jq ."
echo ""
echo "Поиск:"
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" "curl -s 'http://localhost:8000/api/search?q=queen&limit=1' | jq ."
echo ""

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📝 Последние логи (последние 50 строк)"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" "sudo journalctl -u vibesound-mini -n 50 --no-pager"
echo ""

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "💾 Использование ресурсов"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" "free -h"
echo ""
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" "df -h"
echo ""

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🌐 Сетевые соединения"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" "sudo netstat -tlnp | grep 8000"
echo ""

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🔄 Перезапуск сервиса"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Введите 'yes' для перезапуска: "
read -r response
if [ "$response" = "yes" ]; then
    ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" "sudo systemctl restart vibesound-mini"
    echo "✅ Сервис перезапущен"
    echo ""
    echo "Статус:"
    ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" "sudo systemctl status vibesound-mini --no-pager -l"
fi
