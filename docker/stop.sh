#!/bin/bash

echo "🛑 Остановка Creative Generator API..."

# Переходим в папку docker
cd "$(dirname "$0")"

# Остановка через Docker Compose
docker-compose down

echo "✅ API остановлен"
