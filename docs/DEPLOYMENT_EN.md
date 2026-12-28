# VibeSound Mini API — Deployment Guide

## 🚀 Quick Start

### Option 1: Automated Deployment (Recommended)

```bash
# 1. Create user
./setup_vps_user.sh vibesound@your-vps-ip

# 2. Deploy
./deploy_vps.sh vibesound@your-vps-ip

# 3. Monitor
./monitor_vps.sh vibesound@your-vps-ip
```

See `DEPLOYMENT_SCRIPTS.md` for detailed instructions.

### Option 2: Manual Deployment

See `docs/DEPLOYMENT.md` for manual installation instructions.

### Option 3: Docker Deployment

```bash
docker build -t vibesound-mini .
docker run -d --name vibesound-mini --restart unless-stopped -p 127.0.0.1:8010:8000 vibesound-mini
```

## 📚 Detailed Instructions

### Step 1: Prepare VPS

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python 3.12
sudo apt install python3.12 python3.12-venv python3-pip -y

# Create user (recommended)
sudo adduser --gecos "" --disabled-password vibesound
sudo usermod -aG sudo vibesound
su - vibesound
```

### Step 2: Install Dependencies

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt
```

### Step 3: Configuration

```bash
# Copy files
cp /path/to/vibesound-mini/* .

# Create .env file
cp .env.example .env

# Edit .env
nano .env
```

Configure `.env`:
```
PORT=8000
PUBLIC_BASE_URL=https://vibesound.duckdns.org/mini
CORS_ORIGINS=*
```

### Step 4: Run as Background Process

```bash
# Create systemd service
sudo nano /etc/systemd/system/vibesound-mini.service
```

Add:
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
# Activate service
sudo systemctl daemon-reload
sudo systemctl enable vibesound-mini
sudo systemctl start vibesound-mini

# Check status
sudo systemctl status vibesound-mini

# View logs
sudo journalctl -u vibesound-mini -f
```

### Step 5: Configure Nginx (Optional)

```bash
# Install Nginx
sudo apt install nginx -y

# Create config
sudo nano /etc/nginx/sites-available/vibesound-mini
```

Add:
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
# Activate config
sudo ln -s /etc/nginx/sites-available/vibesound-mini /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

### Step 6: Configure SSL (Optional)

```bash
# Install Certbot
sudo apt install certbot python3-certbot-nginx -y

# Get SSL certificate
sudo certbot --nginx -d your-domain.com

# Auto-renew
sudo certbot renew --dry-run
```

### Step 7: Configure Firewall

```bash
# Allow ports
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw allow 8000/tcp
sudo ufw enable
```

### Step 8: Monitoring

```bash
# Check logs
sudo journalctl -u vibesound-mini -f

# Check health
curl http://localhost:8000/health

# Check API
curl "http://localhost:8000/api/search?q=queen&limit=1"
```

### Step 9: Update

```bash
# Stop service
sudo systemctl stop vibesound-mini

# Update code
cd /home/vibesound/vibesound-mini
git pull origin main

# Update dependencies
source venv/bin/activate
pip install -r requirements.txt

# Restart
sudo systemctl start vibesound-mini
```

### Step 10: Automated Backups (Optional)

```bash
# Create backup script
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
# Setup cron
crontab -e
# Add:
0 2 * * * /home/vibesound/backup.sh
```

## 🛠️ Useful Commands

### Service Management

```bash
# Start
sudo systemctl start vibesound-mini

# Stop
sudo systemctl stop vibesound-mini

# Restart
sudo systemctl restart vibesound-mini

# Status
sudo systemctl status vibesound-mini

# Logs
sudo journalctl -u vibesound-mini -f
```

### Docker Management

```bash
# Start
docker start vibesound-mini

# Stop
docker stop vibesound-mini

# Restart
docker restart vibesound-mini

# Status
docker ps --filter name=vibesound-mini

# Logs
docker logs vibesound-mini -f
```

### API Testing

```bash
# Health check
curl http://localhost:8000/health

# Search
curl "http://localhost:8000/api/search?q=queen&limit=5"

# Download
curl "http://localhost:8000/api/download?url=https://example.com/song.mp3"
```

## 🐛 Troubleshooting

### Service won't start

```bash
# Check logs
sudo journalctl -u vibesound-mini -n 50

# Check port
sudo netstat -tlnp | grep 8000
```

### Docker container won't start

```bash
# Check logs
docker logs vibesound-mini

# Check ports
sudo netstat -tlnp | grep 8000
```

### API not responding

```bash
# Health check
curl http://localhost:8000/health

# Check with Python
python3 -c "import httpx; print(httpx.get('http://localhost:8000/health').json())"
```

## 📖 Additional Resources

- **Deployment scripts:** `DEPLOYMENT_SCRIPTS.md`
- **Beginner guide:** `docs/BEGINNER_GUIDE.md`
- **Official site:** https://vibecatgirl.github.io/vibesound-mini/

## 🎯 Recommended VPS Settings

- **CPU:** 1+ vCPU
- **RAM:** 512MB+ (recommended 1GB)
- **Disk:** 10GB+ (recommended 20GB)
- **OS:** Ubuntu 22.04 LTS or 24.04 LTS
- **Location:** Choose nearest to your audience

## 🔒 Security

- Use HTTPS (SSL certificate)
- Limit CORS_ORIGINS in .env
- Use firewall (ufw)
- Regular system updates
- Make backups
- Monitor logs

## 📝 License

MIT License — Free for any purpose.
