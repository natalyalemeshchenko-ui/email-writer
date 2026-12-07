#!/bin/bash
# Раз в час проверяет Docker Hub и поднимает новые образы, если они появились.
# Cron: 0 * * * * /opt/email-writer/update-containers.sh >> /var/log/email-writer-update.log 2>&1

set -euo pipefail

# cron запускает скрипт с урезанным PATH, поэтому перечисляем каталоги с docker.
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

# Папка на сервере с docker-compose.yml и .env.
COMPOSE_DIR=/opt/email-writer

# Ник Docker Hub и тег. Чтобы сменить версию, поменяйте тег здесь и в docker-compose.yml.
HUB_USER=natalyalemeshchenko
TAG=latest
BACKEND_IMAGE="${HUB_USER}/email-backend:${TAG}"
FRONTEND_IMAGE="${HUB_USER}/email-frontend:${TAG}"

# Имена сервисов в docker-compose.yml. От них зависят строки лога.
BACKEND_SERVICE=backend
FRONTEND_SERVICE=frontend

# Файл блокировки: если прошлый запуск ещё идёт, новый час пропускаем.
LOCK=/var/lock/email-writer-update.lock

exec 9>"$LOCK"
flock -n 9 || exit 0

log() {
    echo "[$(date -Is)] $*"
}

# Печатает короткий id образа, который уже скачан. Если образа нет — none.
image_id() {
    docker image inspect "$1" --format '{{.Id}}' 2>/dev/null || echo none
}

cd "$COMPOSE_DIR"

# Запоминаем id до pull, чтобы понять, скачалось ли что-то новое.
old_backend="$(image_id "$BACKEND_IMAGE")"
old_frontend="$(image_id "$FRONTEND_IMAGE")"

log "Проверяю ${BACKEND_IMAGE} (сейчас: ${old_backend:0:19})"
docker pull "$BACKEND_IMAGE" >/dev/null
log "Проверяю ${FRONTEND_IMAGE} (сейчас: ${old_frontend:0:19})"
docker pull "$FRONTEND_IMAGE" >/dev/null

new_backend="$(image_id "$BACKEND_IMAGE")"
new_frontend="$(image_id "$FRONTEND_IMAGE")"

backend_changed=0
frontend_changed=0

if [ "$old_backend" = "$new_backend" ]; then
    log "Без изменений: ${BACKEND_SERVICE}"
else
    backend_changed=1
    log "Есть новая версия: ${BACKEND_SERVICE} (${old_backend:0:19} -> ${new_backend:0:19})"
fi

if [ "$old_frontend" = "$new_frontend" ]; then
    log "Без изменений: ${FRONTEND_SERVICE}"
else
    frontend_changed=1
    log "Есть новая версия: ${FRONTEND_SERVICE} (${old_frontend:0:19} -> ${new_frontend:0:19})"
fi

# Пересоздаём контейнеры только если хотя бы один образ обновился.
if [ "$backend_changed" -eq 0 ] && [ "$frontend_changed" -eq 0 ]; then
    log "Контейнеры оставлены без изменений"
    exit 0
fi

log "Останавливаю текущие контейнеры и поднимаю новые версии"
docker compose up -d --remove-orphans --no-build
docker image prune -f >/dev/null

if [ "$backend_changed" -eq 1 ]; then
    log "Обновлён контейнер: ${BACKEND_SERVICE}"
else
    log "Контейнер оставлен без пересборки образа: ${BACKEND_SERVICE}"
fi

if [ "$frontend_changed" -eq 1 ]; then
    log "Обновлён контейнер: ${FRONTEND_SERVICE}"
else
    log "Контейнер оставлен без пересборки образа: ${FRONTEND_SERVICE}"
fi

log "Готово"
