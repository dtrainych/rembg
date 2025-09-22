# Creative Generator API

Микросервис для генерации креативных изображений с вырезкой фона и наложением элементов.

## Структура проекта

```
rembg/
├── app/                          # FastAPI приложение
│   ├── main.py                   # Основной файл приложения
│   ├── models/                   # Pydantic модели
│   │   └── schemas.py            # Схемы запросов/ответов
│   └── core/                     # Основная логика
│       └── image_processing/     # Обработка изображений
│           ├── create_creative.py    # Генерация креатива
│           ├── remove_bg_hybrid.py   # Гибридный алгоритм (основной)
│           ├── remove_bg_rembg.py    # Тестирование rembg моделей
│           └── remove_bg_edge.py     # Edge-алгоритм (резерв)
├── images/                       # Исходные изображения
│   ├── image.jpeg               # Товар
│   ├── logo.png                 # Логотип
│   ├── 1.webp                   # Товар с Wildberries
│   └── 2.png                    # Дополнительный товар
├── results/                      # Результаты
│   ├── out.png                  # Готовый креатив
│   ├── product_nobg.png         # Товар без фона
│   └── hybrid_*.png             # Тестовые результаты
├── docs/                         # Документация
│   ├── API_DESIGN.md            # Дизайн API
│   ├── API_DOCUMENTATION.md     # Документация API
│   ├── IMPLEMENTATION_PLAN.md   # План реализации + алгоритм
│   ├── ROADMAP.md               # Дорожная карта
│   └── TESTING.md               # Тестирование
├── fonts/                        # Шрифты
│   ├── Roboto-Bold.ttf          # Жирный шрифт
│   └── Roboto-Regular.ttf       # Обычный шрифт
├── docker-compose.yml           # Docker Compose
├── Dockerfile                   # Docker образ
└── requirements.txt             # Зависимости
```

## Быстрый старт

1. **Установка зависимостей:**
```bash
pip3 install -r requirements.txt
```

2. **Запуск API:**
```bash
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

3. **Генерация креатива через API:**
```bash
curl -X POST "http://localhost:8000/generate-creative" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: test-key-123" \
  -d '{
    "product_image_url": "http://localhost:8080/image.jpeg",
    "logo_image_url": "http://localhost:8080/logo.png"
  }'
```

4. **Генерация креатива через консоль:**
```bash
python3 app/core/image_processing/create_creative.py
```

## API Endpoints

- `GET /` - Корневой endpoint
- `GET /health` - Проверка здоровья
- `POST /generate-creative` - Генерация креатива
- `GET /download/{filename}` - Скачивание файла

## API Keys

- `test-key-123` - для тестирования
- `prod-key-456` - для продакшена

## Результат

Креатив содержит:
- 🟢 Зеленые полосы сверху и снизу
- 🏷️ Логотип в верхнем левом углу  
- 📦 Товар в правой части (вырезанный с фона)
- 📝 Название товара
- 💰 Цену с капсульной обводкой

Файл сохраняется в `results/out.png` (600x600, RGBA)
