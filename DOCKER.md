# Docker Deployment

## Быстрый старт

### 1. Запуск API
```bash
# Запуск в Docker
./start.sh

# Или через Docker Compose
docker-compose up -d
```

### 2. Проверка работы
```bash
# Health check
curl http://localhost:8000/health

# API документация
open http://localhost:8000/docs
```

### 3. Остановка
```bash
# Остановка
./stop.sh

# Или через Docker Compose
docker-compose down
```

## Конфигурация

### Порты
- **8000** - API сервер
- **80** - Nginx (если используется)

### Переменные окружения
- `API_KEY` - ключ для авторизации (по умолчанию: test-key-123)

### Volumes
- `./results:/app/results` - результаты генерации креативов

## Архитектура

### Multi-stage build
1. **Builder stage** - установка зависимостей
2. **Production stage** - финальный образ

### Компоненты
- **creative-api** - FastAPI приложение
- **nginx** - reverse proxy (опционально)

### Health checks
- Проверка каждые 30 секунд
- Таймаут: 30 секунд
- Retries: 3

## Разработка

### Hot reload
```bash
# Монтирование кода для разработки
docker run -v $(pwd)/app:/app/app creative-generator-api
```

### Логи
```bash
# Просмотр логов
docker logs creative-api

# Следить за логами
docker logs -f creative-api
```

## Production

### Оптимизации
- Multi-stage build для уменьшения размера
- Non-root пользователь для безопасности
- Health checks для мониторинга
- Nginx для load balancing

### Мониторинг
```bash
# Статус контейнера
docker ps

# Использование ресурсов
docker stats creative-api
```

