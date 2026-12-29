# Скрипты деплоя и мониторинга VibeSound Mini API

Этот каталог содержит скрипты для автоматического деплоя и мониторинга API на VPS сервер.

## 📁 Скрипты

### `publish_vps.sh` — фактическая публикация на продовый VPS

Запускает локальные проверки (`ruff`, `pytest`), затем на сервере делает
`git pull`, пересобирает Docker-образ и перезапускает контейнер.

Actual production publish: runs local checks, then pulls, rebuilds Docker and
restarts the container on the VPS.

```bash
./publish_vps.sh            # ssh alias "vibesound"
./publish_vps.sh root@host  # explicit target
```

Defaults: `/opt/vibesound-mini`, container `vibesound-mini`,
bind `127.0.0.1:8010` (Nginx proxies `/mini/`).

### `deploy_vps.sh`
Полный деплой на VPS с использованием systemd.

### `deploy_vps_docker.sh`
Быстрый деплой с использованием Docker.

### `update_vps.sh`
Обновление существующего деплоя.

### `monitor_vps.sh`
Мониторинг статуса и ресурсов.

### `setup_vps_user.sh`
Автоматическая настройка пользователя на VPS.

## 🚀 Быстрый старт

### Предварительные требования

1. **SSH ключ** — должен быть настроен на вашем компьютере
2. **VPS сервер** — Ubuntu 22.04 LTS или 24.04 LTS
3. **Доступ к SSH** — порты 22 (SSH) и 8000 (API)

### Шаг 1: Подготовка VPS

#### Вариант A: Создание пользователя (рекомендуется)

```bash
./setup_vps_user.sh vibesound@your-vps-ip
```

Этот скрипт автоматически:
- Создаст пользователя `vibesound`
- Настроит SSH ключи
- Установит Python 3.12
- Создаст виртуальное окружение
- Установит зависимости
- Создаст systemd сервис

#### Вариант B: Ручная установка

Смотрите `docs/DEPLOYMENT.md` для ручной установки.

### Шаг 2: Деплой кода

#### Вариант A: Деплой с systemd (рекомендуется)

```bash
./deploy_vps.sh vibesound@your-vps-ip
```

Этот скрипт автоматически:
- Копирует все файлы на VPS
- Создает .env файл
- Создает systemd сервис
- Запускает сервис

#### Вариант B: Деплой с Docker

```bash
./deploy_vps_docker.sh vibesound@your-vps-ip
```

Этот скрипт автоматически:
- Устанавливает Docker
- Создает docker-compose.yml
- Запускает контейнер

### Шаг 3: Проверка

```bash
# Проверка статуса сервиса
ssh vibesound@your-vps-ip "sudo systemctl status vibesound-mini"

# Проверка API
curl http://your-vps-ip:8000/health

# Проверка с Python
python3 -c "import httpx; print(httpx.get('http://your-vps-ip:8000/api/search?q=queen&limit=1').json())"
```

## 📊 Мониторинг

### Запуск монитора

```bash
./monitor_vps.sh vibesound@your-vps-ip
```

Монитор показывает:
- Статус сервиса
- Статус контейнера (Docker)
- Проверку API
- Последние логи
- Использование ресурсов (RAM, Disk)
- Сетевые соединения

### Автоматический мониторинг (cron)

```bash
# Добавить в crontab
crontab -e

# Каждые 5 минут проверять статус
*/5 * * * * /path/to/monitor_vps.sh vibesound@your-vps-ip > /tmp/vibesound-monitor.log 2>&1
```

## 🔄 Обновление

### Обновление кода

```bash
./update_vps.sh vibesound@your-vps-ip
```

Этот скрипт автоматически:
- Останавливает сервис
- Копирует новые файлы
- Обновляет зависимости
- Перезапускает сервис

### Обновление вручную

```bash
# Остановка сервиса
ssh vibesound@your-vps-ip "sudo systemctl stop vibesound-mini"

# Обновление кода
cd /path/to/vibesound-mini
git pull origin main

# Обновление зависимостей
source venv/bin/activate
pip install -r requirements.txt

# Перезапуск
sudo systemctl start vibesound-mini
```

## 🛠️ Полезные команды

### Управление сервисом

```bash
# Старт
ssh vibesound@your-vps-ip "sudo systemctl start vibesound-mini"

# Остановка
ssh vibesound@your-vps-ip "sudo systemctl stop vibesound-mini"

# Перезапуск
ssh vibesound@your-vps-ip "sudo systemctl restart vibesound-mini"

# Статус
ssh vibesound@your-vps-ip "sudo systemctl status vibesound-mini"

# Логи
ssh vibesound@your-vps-ip "sudo journalctl -u vibesound-mini -f"
```

### Управление Docker контейнером

```bash
# Старт
ssh vibesound@your-vps-ip "docker start vibesound-mini"

# Остановка
ssh vibesound@your-vps-ip "docker stop vibesound-mini"

# Перезапуск
ssh vibesound@your-vps-ip "docker restart vibesound-mini"

# Статус
ssh vibesound@your-vps-ip "docker ps --filter name=vibesound-mini"

# Логи
ssh vibesound@your-vps-ip "docker logs vibesound-mini -f"
```

### Проверка API

```bash
# Health check
curl http://your-vps-ip:8000/health

# Поиск
curl "http://your-vps-ip:8000/api/search?q=queen&limit=5"

# Скачивание
curl "http://your-vps-ip:8000/api/download?url=https://example.com/song.mp3"
```

## 📖 Дополнительная документация

- **Полная документация:** `docs/DEPLOYMENT.md`
- **Руководство для начинающих:** `docs/BEGINNER_GUIDE.md`
- **Примеры кода:** `examples/`

## ⚙️ Настройка

### Изменение порта

1. Редактируйте `.env` файл на VPS:
```
PORT=8000
```

2. Перезапустите сервис:
```bash
ssh vibesound@your-vps-ip "sudo systemctl restart vibesound-mini"
```

### Изменение CORS_ORIGINS

1. Редактируйте `.env` файл на VPS:
```
CORS_ORIGINS=https://yourdomain.com,https://app.yourdomain.com
```

2. Перезапустите сервис.

### Настройка Nginx (опционально)

Смотрите `docs/DEPLOYMENT.md` для инструкций по настройке Nginx.

## 🔒 Безопасность

### Firewall

```bash
# Разрешение портов
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw allow 8000/tcp
sudo ufw enable
```

### SSL сертификат

```bash
sudo apt install certbot python3-certbot-nginx -y
sudo certbot --nginx -d your-domain.com
```

## 🐛 Troubleshooting

### Сервис не запускается

```bash
# Проверка логов
ssh vibesound@your-vps-ip "sudo journalctl -u vibesound-mini -n 50"

# Проверка порта
ssh vibesound@your-vps-ip "sudo netstat -tlnp | grep 8000"
```

### Docker контейнер не запускается

```bash
# Проверка логов
ssh vibesound@your-vps-ip "docker logs vibesound-mini"

# Проверка портов
ssh vibesound@your-vps-ip "sudo netstat -tlnp | grep 8000"
```

### API не отвечает

```bash
# Проверка здоровья
curl http://your-vps-ip:8000/health

# Проверка с Python
python3 -c "import httpx; print(httpx.get('http://your-vps-ip:8000/health').json())"
```

## 📞 Поддержка

Если возникают проблемы:
1. Проверьте логи: `sudo journalctl -u vibesound-mini -f`
2. Проверьте статус: `sudo systemctl status vibesound-mini`
3. Проверьте порт: `sudo netstat -tlnp | grep 8000`
4. Проверьте Nginx: `sudo systemctl status nginx`

## 🎯 Рекомендуемые VPS настройки

- **CPU:** 1+ vCPU
- **RAM:** 512MB+ (рекомендуется 1GB)
- **Disk:** 10GB+ (рекомендуется 20GB)
- **OS:** Ubuntu 22.04 LTS или 24.04 LTS
- **Location:** Выберите ближайший к вашей аудитории

## 📝 Лицензия

MIT License — свободное использование для любых целей.
