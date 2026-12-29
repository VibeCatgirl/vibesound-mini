#!/bin/bash

# Publish VibeSound Mini API to the VPS: run checks, git pull, rebuild Docker, health check.
#
# RU: Публикация на VPS: проверки, git pull, пересборка Docker, проверка /health.
# Usage / Использование:
#   ./publish_vps.sh [ssh-host-or-alias]
#
# Defaults match the production server:
#   ssh alias "vibesound", /opt/vibesound-mini, container vibesound-mini,
#   published on 127.0.0.1:8010 behind Nginx at /mini/.

set -euo pipefail

SSH_TARGET="${1:-vibesound}"
VPS_DIR="${VPS_DIR:-/opt/vibesound-mini}"
CONTAINER="${CONTAINER:-vibesound-mini}"
IMAGE="${IMAGE:-vibesound-mini}"
HOST_BIND="${HOST_BIND:-127.0.0.1:8010}"

echo "== Local checks / Локальные проверки =="
python -m ruff check .
python -m pytest -q

echo "== Pull on VPS / Обновление кода на VPS =="
ssh "$SSH_TARGET" \
    "VPS_DIR='$VPS_DIR' CONTAINER='$CONTAINER' IMAGE='$IMAGE' HOST_BIND='$HOST_BIND' bash -s" <<'ENDSSH'
set -euo pipefail
cd "$VPS_DIR"
git pull --ff-only

echo "== Rebuild image / Пересборка образа =="
docker build -t "$IMAGE" .

echo "== Restart container / Перезапуск контейнера =="
docker stop "$CONTAINER" >/dev/null 2>&1 || true
docker rm "$CONTAINER" >/dev/null 2>&1 || true
docker run -d \
    --name "$CONTAINER" \
    --restart unless-stopped \
    -p "$HOST_BIND:8000" \
    "$IMAGE"
ENDSSH

echo "== Health check / Проверка =="
sleep 3
ssh "$SSH_TARGET" "curl -fsS http://127.0.0.1:8010/health"
echo
echo "OK: https://vibesound.duckdns.org/mini/health"
