# Деплой на VPS

## Инструкция по деплою VibeSound Mini API на VPS сервер

### Шаг 1: Подготовка VPS

```bash
# Обновление системы
sudo apt update && sudo apt upgrade -y

# Установка Python 3.12
sudo apt install python3.12 python3.12-venv python3-pip -y

# Создание пользователя (рекомендуется)
sudo adduser --gecos "" --disabled-password vibesound
sudo usermod -aG sudo vibesound
su - vibesound
```

### Шаг 2: Установка зависимостей

```bash
# Создание виртуального окружения
python3 -m venv venv
source venv/bin/activate

# Установка зависимостей
pip install --upgrade pip
pip install -r requirements.txt
```

### Шаг 3: Настройка

```bash
# Копирование файлов
cp /path/to/vibesound-mini/* .

# Создание .env файла
cp .env.example .env

# Редактирование .env
nano .env
```

Настройте .env:
```
PORT=8000
PUBLIC_BASE_URL=https://vibesound.duckdns.org/mini
CORS_ORIGINS=*
```

### Шаг 4: Запуск как фоновый процесс

```bash
# Создание systemd сервиса
sudo nano /etc/systemd/system/vibesound-mini.service
```

Добавьте:
```ini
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
```

```bash
# Активация сервиса
sudo systemctl daemon-reload
sudo systemctl enable vibesound-mini
sudo systemctl start vibesound-mini

# Проверка статуса
sudo systemctl status vibesound-mini

# Просмотр логов
sudo journalctl -u vibesound-mini -f
```

### Шаг 5: Настройка Nginx (опционально)

```bash
# Установка Nginx
sudo apt install nginx -y

# Создание конфигурации
sudo nano /etc/nginx/sites-available/vibesound-mini
```

Добавьте:
```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

    }

    location /health {
        proxy_pass http://127.0.0.1:8000/health;
    }
}
```

```bash
# Активация конфигурации
sudo ln -s /etc/nginx/sites-available/vibesound-mini /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

### Шаг 6: Настройка SSL (опционально)

```bash
# Установка Certbot
sudo apt install certbot python3-certbot-nginx -y

# Получение SSL сертификата
sudo certbot --nginx -d your-domain.com

# Автоматическое продление
sudo certbot renew --dry-run
```

### Шаг 7: Настройка Firewall

```bash
# Разрешение портов
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw allow 8000/tcp
sudo ufw enable
```

### Шаг 8: Мониторинг

```bash
# Проверка логов
sudo journalctl -u vibesound-mini -f

# Проверка здоровья
curl http://localhost:8000/health

# Проверка API
curl http://localhost:8000/api/search?q=queen&limit=1
```

### Шаг 9: Обновление

```bash
# Остановка сервиса
sudo systemctl stop vibesound-mini

# Обновление кода
cd /home/vibesound/vibesound-mini
git pull origin main

# Обновление зависимостей
source venv/bin/activate
pip install -r requirements.txt

# Перезапуск
sudo systemctl start vibesound-mini
```

### Шаг 10: Автоматические бэкапы (опционально)

```bash
# Создание скрипта бэкапа
nano /home/vibesound/backup.sh
```

```bash
#!/bin/bash
BACKUP_DIR="/home/vibesound/backups"
DATE=$(date +%Y%m%d_%H%M%S)
tar -czf "$BACKUP_DIR/vibesound-$DATE.tar.gz" /home/vibesound/vibesound-mini
find "$BACKUP_DIR" -name "vibesound-*.tar.gz" -mtime +7 -delete
```

```bash
# Настройка cron
crontab -e
# Добавить:
0 2 * * * /home/vibesound/backup.sh
```

### Полезные команды

```bash
# Просмотр логов
sudo journalctl -u vibesound-mini -n 100 --no-pager

# Перезапуск
sudo systemctl restart vibesound-mini

# Статус
sudo systemctl status vibesound-mini

# Остановка
sudo systemctl stop vibesound-mini

# Старт
sudo systemctl start vibesound-mini
```

### Проверка работоспособности

```bash
# Health check
curl http://localhost:8000/health

# API endpoint
curl "http://localhost:8000/api/search?q=queen&limit=5"

# Nginx
curl http://localhost
```

### Удаление

```bash
# Остановка и удаление сервиса
sudo systemctl stop vibesound-mini
sudo systemctl disable vibesound-mini
sudo rm /etc/systemd/system/vibesound-mini.service
sudo systemctl daemon-reload

# Удаление пользователя
sudo userdel -r vibesound
```

### Рекомендуемые VPS настройки

- **CPU:** 1+ vCPU
- **RAM:** 512MB+ (рекомендуется 1GB)
- **Disk:** 10GB+ (рекомендуется 20GB)
- **OS:** Ubuntu 22.04 LTS или 24.04 LTS
- **Location:** Выберите ближайший к вашей аудитории

### Дополнительные опции

#### Docker деплой

```bash
# Установка Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Запуск контейнера
docker build -t vibesound-mini .
docker run -d \
  --name vibesound-mini \
  --restart unless-stopped \
  -p 127.0.0.1:8000:8000 \
  vibesound-mini
```

#### PM2 (альтернатива systemd)

```bash
# Установка PM2
npm install -g pm2

# Запуск
pm2 start main.py --name vibesound-mini
pm2 save
pm2 startup
```

### Тестирование после деплоя

```bash
# Тестирование API
curl "https://your-domain.com/api/search?q=queen&limit=3"

# Тестирование health
curl "https://your-domain.com/health"

# Тестирование с Python
python3 -c "
import httpx
response = httpx.get('https://your-domain.com/api/search?q=queen&limit=1')
print(response.json())
"
```

### Поддержка

Если возникают проблемы:
1. Проверьте логи: `sudo journalctl -u vibesound-mini -f`
2. Проверьте статус: `sudo systemctl status vibesound-mini`
3. Проверьте порт: `sudo netstat -tlnp | grep 8000`
4. Проверьте Nginx: `sudo systemctl status nginx`

### Безопасность

- Используйте HTTPS (SSL сертификат)
- Ограничьте CORS_ORIGINS в .env
- Используйте firewall (ufw)
- Регулярно обновляйте систему
- Делайте бэкапы
- Мониторинг логов
