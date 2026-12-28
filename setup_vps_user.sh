#!/bin/bash

# Скрипт создания пользователя на VPS для VibeSound Mini
# Использование: ./setup_vps_user.sh [vps_user@vps_ip]

set -e

VPS_USER="${1:-vibesound}"
VPS_HOST="${2:-your-vps-ip}"
SSH_KEY="${3:-~/.ssh/id_rsa}"

echo "👤 Создание пользователя на VPS: $VPS_USER@$VPS_HOST"
echo ""

# Проверка SSH ключа
if [ ! -f "$SSH_KEY" ]; then
    echo "❌ SSH ключ не найден: $SSH_KEY"
    exit 1
fi

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "1️⃣ Создание пользователя"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" << 'ENDSSH'
# Создание пользователя
if ! id "$USER" &>/dev/null; then
    sudo adduser --gecos "" --disabled-password $USER
    echo "✅ Пользователь $USER создан"
else
    echo "ℹ️ Пользователь $USER уже существует"
fi
ENDSSH

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "2️⃣ Добавление в sudo группу"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" << 'ENDSSH'
sudo usermod -aG sudo $USER
echo "✅ Пользователь добавлен в sudo группу"
ENDSSH

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "3️⃣ Настройка SSH ключей"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" << 'ENDSSH'
# Создание директории .ssh
mkdir -p /home/$USER/.ssh
chmod 700 /home/$USER/.ssh

# Копирование authorized_keys
if [ -f ~/.ssh/authorized_keys ]; then
    sudo cp ~/.ssh/authorized_keys /home/$USER/.ssh/
    sudo chown $USER:$USER /home/$USER/.ssh/authorized_keys
    sudo chmod 600 /home/$USER/.ssh/authorized_keys
    echo "✅ SSH ключи скопированы"
else
    echo "ℹ️ ~/.ssh/authorized_keys не найден"
fi
ENDSSH

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "4️⃣ Настройка прав доступа"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" << 'ENDSSH'
# Права на домашнюю директорию
sudo chown -R $USER:$USER /home/$USER
sudo chmod 700 /home/$USER

# Права на .ssh
sudo chmod 700 /home/$USER/.ssh
sudo chmod 600 /home/$USER/.ssh/authorized_keys

echo "✅ Права доступа настроены"
ENDSSH

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "5️⃣ Тестирование подключения"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" "echo '✅ Подключение успешно!'"
echo ""

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "6️⃣ Установка Python и зависимостей"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" << 'ENDSSH'
# Обновление системы
sudo apt update && sudo apt upgrade -y

# Установка Python 3.12
sudo apt install python3.12 python3.12-venv python3-pip -y

# Создание виртуального окружения
cd /home/$USER
python3 -m venv venv
source venv/bin/activate

# Установка зависимостей
pip install --upgrade pip
pip install -r requirements.txt

echo "✅ Python и зависимости установлены"
ENDSSH

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "7️⃣ Создание директории проекта"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" << 'ENDSSH'
mkdir -p /home/$USER/vibesound-mini
echo "✅ Директория проекта создана"
ENDSSH

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "8️⃣ Создание .env файла"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" << 'ENDSSH'
cd /home/$USER/vibesound-mini

if [ ! -f .env ]; then
    cp .env.example .env
    echo "✅ .env создан"
else
    echo "ℹ️ .env уже существует"
fi
ENDSSH

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "9️⃣ Создание systemd сервиса"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" << 'ENDSSH'
cd /home/$USER/vibesound-mini

# Создание systemd сервиса
sudo tee /etc/systemd/system/vibesound-mini.service > /dev/null << 'EOF'
[Unit]
Description=VibeSound Mini API
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=/home/$USER/vibesound-mini
Environment="PATH=/home/$USER/vibesound-mini/venv/bin"
ExecStart=/home/$USER/vibesound-mini/venv/bin/python main.py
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

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ Настройка завершена!"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "📋 Инструкция по использованию:"
echo ""
echo "1. Подключение к VPS:"
echo "   ssh -i $SSH_KEY $VPS_USER@$VPS_HOST"
echo ""
echo "2. Запуск сервиса:"
echo "   sudo systemctl start vibesound-mini"
echo ""
echo "3. Проверка статуса:"
echo "   sudo systemctl status vibesound-mini"
echo ""
echo "4. Просмотр логов:"
echo "   sudo journalctl -u vibesound-mini -f"
echo ""
echo "5. Остановка:"
echo "   sudo systemctl stop vibesound-mini"
echo ""
echo "6. Перезапуск:"
echo "   sudo systemctl restart vibesound-mini"
echo ""
echo "7. Проверка API:"
echo "   curl http://localhost:8000/health"
echo ""
echo "8. Проверка API с Python:"
echo "   python3 -c \"import httpx; print(httpx.get('http://localhost:8000/api/search?q=queen&limit=1').json())\""
echo ""
echo "🚀 Следующий шаг: Деплой кода на VPS"
echo "   ./deploy_vps.sh $VPS_USER@$VPS_HOST"
