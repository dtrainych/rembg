#!/bin/bash

echo "🛑 Остановка Creative Generator API..."

# Останавливаем и удаляем контейнер
docker stop creative-api 2>/dev/null || true
docker rm creative-api 2>/dev/null || true

echo "✅ API остановлен"

