# Creative Generator API

Микросервис для автоматической генерации креативных изображений с товарами, логотипами и текстом. API принимает URL изображений и конфигурацию, возвращает готовый креатив.

## 🚀 Быстрый старт

### Продакшн (рекомендуется)
API развернут на: **https://rembg.molinos.dev/**

```bash
# Проверка работы
curl https://rembg.molinos.dev/health

# Генерация креатива
curl -X POST "https://rembg.molinos.dev/generate-creative" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: test-key-123" \
  -d '{
    "product_image_url": "https://example.com/product.jpg",
    "logo_image_base64": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==",
    "product_name": "Мой товар"
  }'
```

### Локальная разработка (Docker)
```bash
# Запуск API
cd docker && ./start.sh

# Или напрямую через Docker Compose
cd docker && docker-compose up -d

# Проверка работы
curl http://localhost:7000/health

# Остановка
cd docker && ./stop.sh
```

## 📚 Документация

- **[Полная документация API](docs/API_DOCUMENTATION.md)** - все endpoints, примеры, конфигурация
- **[Docker](docs/DOCKER.md)** - развертывание в контейнерах
- **[Swagger UI](https://rembg.molinos.dev/docs)** - интерактивная документация API (продакшн)
- **[Swagger UI (локально)](http://localhost:7000/docs)** - интерактивная документация API (разработка)

## 🔧 API Endpoints

| Endpoint | Метод | Описание |
|----------|-------|----------|
| `/health` | GET | Проверка состояния API |
| `/generate-creative` | POST | Генерация креатива с реальными изображениями |
| `/preview-creative` | POST | Предварительный просмотр с моковой картинкой |
| `/download/{filename}` | GET | Скачивание результата |
| `/docs` | GET | Swagger UI документация |

## 🎨 Возможности API

### Генерация креативов
- ✅ **Автоматическое вырезание фона** - товар без фона
- ✅ **Умное масштабирование** - товар подгоняется под размер креатива
- ✅ **Брендовые полосы** - верхняя и нижняя полосы с логотипом
- ✅ **Адаптивный текст** - название товара с автоматическим размером шрифта
- ✅ **Цена** - отображение цены в левой части
- ✅ **Позиционирование** - товар размещается в правой части креатива

### Поддерживаемые форматы
- **Входные:** JPEG, PNG, WebP
- **Выходные:** PNG (600x600 пикселей)
- **Логотип:** Base64 (PNG)

## 📁 Структура проекта

```
rembg/
├── app/                    # Основное приложение
│   ├── main.py            # FastAPI приложение
│   ├── models/            # Pydantic модели
│   │   └── schemas.py     # Схемы запросов/ответов
│   └── core/              # Основная логика
│       └── image_processing/
│           ├── create_creative.py    # Генерация креативов
│           ├── remove_bg_rembg.py    # Удаление фона (rembg)
│           ├── remove_bg_edge.py     # Удаление фона (edge detection)
│           └── remove_bg_hybrid.py   # Гибридный алгоритм
├── docker/                # Docker конфигурация
│   ├── Dockerfile
│   ├── docker-compose.yml
│   └── nginx.conf
├── docs/                  # Документация
├── images/                # Тестовые изображения
├── results/               # Результаты генерации (в .gitignore)
├── ai_models/             # AI модели для удаления фона
├── fonts/                 # Шрифты для текста
├── requirements.txt       # Python зависимости
└── README.md             # Документация
```

## 🛠 Разработка

### Локальный запуск
```bash
# Установка зависимостей
pip install -r requirements.txt

# Запуск приложения
cd app && python main.py

# Или с переменной окружения
PYTHONPATH=. python app/main.py
```

### Переменные окружения
```bash
# API ключи для аутентификации (через запятую)
API_KEYS=test-key-123,prod-key-456,your-secret-key

# Настройки сервера
HOST=0.0.0.0
PORT=8000
```

## 🔐 Управление API ключами

### Настройка ключей

**Локальная разработка:**
```bash
# Установка переменной окружения
export API_KEYS="test-key-123,my-dev-key,another-key"

# Или в .env файле
echo "API_KEYS=test-key-123,my-dev-key" > .env
```

**Docker:**
```yaml
# docker-compose.yml
environment:
  - API_KEYS=test-key-123,prod-key-456,staging-key-789
```

**Продакшн сервер:**
```bash
# Установка на сервере
export API_KEYS="prod-key-456,backup-key-789,admin-key-123"

# Или в systemd service
Environment=API_KEYS=prod-key-456,backup-key-789
```

### Использование ключей

**В запросах:**
```bash
# Заголовок X-API-Key обязателен для всех запросов
curl -H "X-API-Key: test-key-123" https://rembg.molinos.dev/health

# Генерация креатива
curl -X POST "https://rembg.molinos.dev/generate-creative" \
  -H "X-API-Key: test-key-123" \
  -H "Content-Type: application/json" \
  -d '{"product_image_url": "...", "logo_image_base64": "..."}'
```

**В коде:**
```javascript
// JavaScript
const response = await fetch('https://rembg.molinos.dev/generate-creative', {
  headers: {
    'X-API-Key': 'test-key-123',
    'Content-Type': 'application/json'
  },
  body: JSON.stringify(data)
});
```

```php
// PHP Laravel
$response = Http::withHeaders([
    'X-API-Key' => 'test-key-123'
])->post('https://rembg.molinos.dev/generate-creative', $data);
```

### Безопасность

**Рекомендации:**
- ✅ Используйте разные ключи для разных окружений
- ✅ Регулярно ротируйте ключи
- ✅ Не храните ключи в коде
- ✅ Используйте переменные окружения
- ❌ Не передавайте ключи в URL параметрах
- ❌ Не логируйте ключи

**Примеры ключей:**
```bash
# Разработка
API_KEYS=dev-key-123,test-key-456

# Стейджинг
API_KEYS=staging-key-789,staging-backup-012

# Продакшн
API_KEYS=prod-key-345,prod-backup-678,admin-key-901
```

### Обновление ключей

**На продакшн сервере:**
```bash
# 1. Установить новые ключи
export API_KEYS="new-prod-key-123,new-backup-key-456"

# 2. Перезапустить приложение
pkill -f "python3 app/main.py"
cd /opt/rembg && PYTHONPATH=/opt/rembg nohup python3 app/main.py > /tmp/rembg.log 2>&1 &

# 3. Проверить работу
curl -H "X-API-Key: new-prod-key-123" https://rembg.molinos.dev/health
```

**В Docker:**
```bash
# 1. Обновить docker-compose.yml
# 2. Перезапустить контейнер
docker-compose down && docker-compose up -d
```

### Тестирование API
```bash
# Проверка здоровья
curl http://localhost:8000/health

# Генерация превью
curl -X POST "http://localhost:8000/preview-creative" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: test-key-123" \
  -d '{"logo_image_base64": "data:image/png;base64,..."}'
```

## 🎯 Алгоритм генерации креативов

### Процесс создания креатива
1. **Загрузка изображения** - скачивание товара по URL
2. **Удаление фона** - использование AI модели (rembg) или edge detection
3. **Обрезка** - удаление пустого пространства вокруг товара
4. **Масштабирование** - умное изменение размера под креатив
5. **Позиционирование** - размещение товара в правой части
6. **Добавление элементов** - брендовые полосы, логотип, текст, цена

### Алгоритмы удаления фона
- **rembg** - AI модель для точного вырезания
- **Edge Detection** - детекция краев для сложных случаев
- **Гибридный** - комбинация методов для лучшего результата

## 📈 Производительность

### Время обработки
- **Генерация креатива**: ~3-5 секунд
- **Превью**: ~1-2 секунды
- **Размер креатива**: 600x600 пикселей
- **Максимальный размер товара**: до 2000x2000 пикселей

### Оптимизация
- Асинхронная обработка изображений
- Кэширование AI моделей
- Эффективная работа с памятью
- Параллельная обработка запросов

## 🧪 Тестирование

### Тестирование API
```bash
# Проверка всех endpoints
curl https://rembg.molinos.dev/health
curl https://rembg.molinos.dev/docs

# Тест генерации превью
curl -X POST "https://rembg.molinos.dev/preview-creative" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: test-key-123" \
  -d '{"logo_image_base64": "data:image/png;base64,..."}'
```

### Проверка качества
- Валидация размера креатива (600x600)
- Проверка корректности позиционирования элементов
- Тестирование на различных типах товаров

## 🔧 Устранение неполадок

### Ошибки API
```json
{"detail": "Invalid API key"}
```
**Решение:** Проверьте заголовок `X-API-Key: test-key-123`

### Ошибка загрузки изображения
```json
{"detail": "Failed to download image"}
```
**Решение:** Проверьте URL изображения и доступность ресурса.

### Ошибка генерации
```json
{"detail": "Creative generation failed"}
```
**Решение:** Проверьте логи в `/tmp/rembg.log` на сервере.

### Проблемы с Docker
```bash
# Перезапуск контейнера
cd docker && ./stop.sh && ./start.sh

# Проверка логов
docker-compose logs -f
```

## 📋 Технические требования

### Системные требования
- **Python**: 3.10+
- **RAM**: минимум 2GB, рекомендуется 4GB+
- **CPU**: 2+ ядра
- **Диск**: 1GB для AI моделей

### Зависимости
- FastAPI 0.104.1
- Pillow 10.1.0
- OpenCV 4.8.1.78
- rembg 2.0.50
- NumPy 1.24.3

## 🔗 Интеграция

### Использование в Laravel (PHP)
```php
// Генерация креатива через API
$response = Http::withHeaders([
    'X-API-Key' => 'test-key-123',
    'Content-Type' => 'application/json'
])->post('https://rembg.molinos.dev/generate-creative', [
    'product_image_url' => $productImageUrl,
    'logo_image_base64' => $logoBase64,
    'product_name' => $productName
]);

$creativeUrl = $response->json()['file_url'];
```

### JavaScript/Node.js
```javascript
const response = await fetch('https://rembg.molinos.dev/generate-creative', {
    method: 'POST',
    headers: {
        'X-API-Key': 'test-key-123',
        'Content-Type': 'application/json'
    },
    body: JSON.stringify({
        product_image_url: productImageUrl,
        logo_image_base64: logoBase64,
        product_name: productName
    })
});

const result = await response.json();
const creativeUrl = result.file_url;
```

## 📚 Технические детали

### Архитектура
- **FastAPI** - веб-фреймворк для API
- **Uvicorn** - ASGI сервер
- **Pydantic** - валидация данных
- **AsyncIO** - асинхронная обработка

### Обработка изображений
- **PIL/Pillow** - базовая обработка изображений
- **OpenCV** - компьютерное зрение и фильтры
- **rembg** - AI модель для удаления фона
- **NumPy** - численные операции с массивами
- **scikit-image** - морфологические операции

### Алгоритмы
- **U-Net** - нейронная сеть для сегментации
- **Edge Detection** - детекция краев (Собель)
- **Морфологические операции** - расширение и заполнение
- **Адаптивное масштабирование** - умное изменение размера

## 🚀 Развертывание

### Продакшн сервер
- **URL**: https://rembg.molinos.dev/
- **Сервер**: Ubuntu 22.04
- **Веб-сервер**: Nginx
- **Процесс**: Python FastAPI (порт 8000)
- **Логи**: `/tmp/rembg.log`

### Обновление на сервере
```bash
# Подключение к серверу
ssh rembg.staging

# Обновление кода
cd /opt/rembg
git pull origin main

# Перезапуск приложения
pkill -f "python3 app/main.py"
cd /opt/rembg && PYTHONPATH=/opt/rembg nohup python3 app/main.py > /tmp/rembg.log 2>&1 &
```

## 📄 Лицензия

Этот проект использует MIT лицензию.

## 🤝 Вклад в проект

1. Форкните репозиторий
2. Создайте ветку для новой функции
3. Внесите изменения
4. Добавьте тесты
5. Создайте Pull Request

## 📞 Поддержка

Если у вас есть вопросы или проблемы:
1. Проверьте раздел "Устранение неполадок"
2. Создайте Issue в GitLab
3. Обратитесь к документации проекта

---

**Автор:** Никита  
**Версия:** 2.0.0  
**Дата:** 2025  
**Статус:** ✅ Рабочий продукт  
**Продакшн:** https://rembg.molinos.dev/
