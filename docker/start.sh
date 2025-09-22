#!/bin/bash

echo "🐳 Запуск Creative Generator API в Docker..."

# Переходим в папку docker
cd "$(dirname "$0")"

# Запуск через Docker Compose
echo "🚀 Запуск контейнеров..."
docker-compose up -d

echo "✅ API запущен на http://localhost:7000"
echo "📊 Health check: http://localhost:7000/health"
echo "📚 API docs: http://localhost:7000/docs"

# Показываем логи
echo "📋 Логи API:"
docker-compose logs creative-api --tail=20
