#!/bin/bash

echo "🐳 Запуск Creative Generator API в Docker..."

# Сборка образа
echo "📦 Сборка Docker образа..."
docker build -t creative-generator-api .

# Запуск контейнера
echo "🚀 Запуск контейнера..."
docker run -d \
  --name creative-api \
  -p 7000:7000 \
  -v $(pwd)/results:/app/results \
  -e API_KEY=test-key-123 \
  creative-generator-api

echo "✅ API запущен на http://localhost:7000"
echo "📊 Health check: http://localhost:7000/health"
echo "📚 API docs: http://localhost:7000/docs"

# Показываем логи
echo "📋 Логи контейнера:"
docker logs creative-api

