# 🎨 Creative Generator API - Полная документация

## 📋 Обзор

API для генерации креативных изображений с товарами, логотипами и текстом.

**Базовый URL:** `https://rembg.molinos.dev/` (продакшн) или `http://localhost:7000` (локально)

## 🔑 Аутентификация

Все запросы требуют API-ключ в заголовке:
```
X-API-Key: test-key-123
```

## 🚀 Endpoints

### 1. Генерация креатива (основной)

**POST** `/generate-creative`

Генерирует креатив с реальными изображениями товара и логотипа из URL.

**Использование:** Для продакшена с реальными изображениями товаров.

#### Параметры запроса

| Поле | Тип | Обязательное | Описание |
|------|-----|--------------|----------|
| `product_image_url` | string | ✅ | URL изображения товара (https://) |
| `logo_image_base64` | string | ✅ | Логотип в формате base64 (data:image/png;base64,...) |
| `product_name` | string | ❌ | Название товара |
| `config` | object | ❌ | Конфигурация креатива |

#### Пример запроса

```json
{
  "product_image_url": "https://example.com/product.jpg",
  "logo_image_base64": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==",
  "product_name": "Название товара",
  "config": {
    "price": {
      "text": "999",
      "font_size": 48
    }
  }
}
```

#### Ответ

```json
{
  "success": true,
  "message": "Creative generated successfully",
  "file_url": "https://rembg.molinos.dev/download/creative_1758977714499_3485.png",
  "product_nobg_url": "https://rembg.molinos.dev/download/product_nobg_1758977714499_3485.png",
  "metadata": {
    "size": "(600, 600)",
    "format": "PNG",
    "mode": "RGB"
  },
  "logs": "🎨 Создание креатива...",
  "config_used": { ... }
}
```

### 2. Предварительный просмотр (быстрый)

**POST** `/preview-creative`

Генерирует креатив с моковой картинкой товара для предварительного просмотра.

**Использование:** Для быстрого тестирования и демонстрации без загрузки реальных изображений.

#### Параметры запроса

| Поле | Тип | Обязательное | Описание |
|------|-----|--------------|----------|
| `logo_image_base64` | string | ✅ | Логотип в формате base64 (data:image/png;base64,...) |
| `config` | object | ❌ | Конфигурация креатива |

#### Пример запроса

```json
{
  "logo_image_base64": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==",
  "config": {
    "title": {
      "text": "Тестовый товар",
      "font_size": 32
    },
    "price": {
      "text": "1299",
      "font_size": 60
    }
  }
}
```

#### Ответ

```json
{
  "success": true,
  "file_url": "https://rembg.molinos.dev/download/preview.png"
}
```

## 🔄 Различия между endpoint'ами

| Параметр | `/generate-creative` | `/preview-creative` |
|----------|---------------------|-------------------|
| **Назначение** | Реальная генерация | Быстрый предварительный просмотр |
| **Изображение товара** | Загружается по URL | Используется моковое `images/image.jpeg` |
| **Логотип** | Base64 | Base64 |
| **Ответ** | Полный (с логами, конфигурацией) | Упрощенный (только success + file_url) |
| **Файл результата** | `results/creative_*.png` | `results/preview.png` |
| **Скорость** | Медленнее (скачивание) | Быстрее (локальные файлы) |
| **Использование** | Продакшен | Тестирование, демо |

### 3. Скачивание файла

**GET** `/download/{filename}`

Скачивает сгенерированный файл.

#### Параметры

| Параметр | Тип | Описание |
|----------|-----|----------|
| `filename` | string | Имя файла (например, `out.png`) |

### 4. Проверка здоровья

**GET** `/health`

Проверяет статус API.

#### Ответ

```json
{
  "status": "healthy"
}
```

## ⚙️ Конфигурация

### Полная структура config

```json
{
  "canvas_size": {
    "width": 600,
    "height": 600
  },
  "background_color": "#FFFFFF",
  "brand_stripes": {
    "color": "#00FF00",
    "height_percent": 10,
    "positions": ["top", "bottom"]
  },
  "logo": {
    "position": "top_left",
    "size_percent": 15,
    "margin_x": 20,
    "margin_y": 5
  },
  "product": {
    "height_percent": 60,
    "alignment": "center",
    "background_removal": true,
    "padding_top": 10,
    "padding_bottom": 10
  },
  "product_name": {
    "text": "Название товара",
    "font_size": 36,
    "color": "#000000",
    "bold": false,
    "alignment": "center",
    "max_lines": 2,
    "min_font_size": 16,
    "truncate_policy": "reduce_then_truncate",
    "margin_top": 10
  },
  "price": {
    "text": "999",
    "font_size": 48,
    "color": "#000000",
    "bold": true,
    "alignment": "center",
    "currency_format": "RUB",
    "margin_top": 20,
    "capsule": {
      "enabled": true,
      "color": "#00FF00",
      "thickness": 5,
      "blur": 2
    }
  },
  "contrast": {
    "min_threshold": 4.5,
    "background_fallback": true
  },
  "output_path": "results/out.png"
}
```

### Детальное описание параметров

#### Canvas (Канвас)
| Параметр | Тип | По умолчанию | Описание |
|----------|-----|--------------|----------|
| `canvas_size.width` | int | 600 | Ширина канваса (100-4000) |
| `canvas_size.height` | int | 600 | Высота канваса (100-4000) |
| `background_color` | string | "#FFFFFF" | Цвет фона в HEX |

#### Brand Stripes (Брендовые полосы)
| Параметр | Тип | По умолчанию | Описание |
|----------|-----|--------------|----------|
| `brand_stripes.color` | string | "#00FF00" | Цвет полос в HEX |
| `brand_stripes.height_percent` | int | 10 | Высота полос в % от канваса (5-30) |
| `brand_stripes.positions` | array | ["top", "bottom"] | Позиции: "top", "bottom" |

#### Logo (Логотип)
| Параметр | Тип | По умолчанию | Описание |
|----------|-----|--------------|----------|
| `logo.position` | string | "top_left" | Позиция: "top_left", "top_right", "center" |
| `logo.size_percent` | int | 15 | Размер в % от ширины канваса (5-30) |
| `logo.margin_x` | int | 20 | Отступ по X в пикселях (0-100) |
| `logo.margin_y` | int | 5 | Отступ по Y в пикселях (0-100) |

#### Product (Товар)
| Параметр | Тип | По умолчанию | Описание |
|----------|-----|--------------|----------|
| `product.height_percent` | int | 60 | Высота в % от канваса (40-80) |
| `product.alignment` | string | "center" | Выравнивание: "left", "center", "right" |
| `product.background_removal` | bool | true | Удаление фона |
| `product.padding_top` | int | 10 | Отступ сверху от полосы (0-50) |
| `product.padding_bottom` | int | 10 | Отступ снизу от полосы (0-50) |

#### Product Name (Название товара)
| Параметр | Тип | По умолчанию | Описание |
|----------|-----|--------------|----------|
| `product_name.text` | string | - | Текст названия |
| `product_name.font_size` | int | 36 | Размер шрифта (8-200) |
| `product_name.color` | string | "#000000" | Цвет текста в HEX |
| `product_name.bold` | bool | false | Жирный шрифт |
| `product_name.alignment` | string | "center" | Выравнивание: "left", "center", "right" |
| `product_name.max_lines` | int | 2 | Максимум строк |
| `product_name.min_font_size` | int | 16 | Минимальный размер шрифта |
| `product_name.truncate_policy` | string | "reduce_then_truncate" | Политика обрезки |
| `product_name.margin_top` | int | 10 | Отступ сверху |

#### Price (Цена)
| Параметр | Тип | По умолчанию | Описание |
|----------|-----|--------------|----------|
| `price.text` | string | - | Текст цены |
| `price.font_size` | int | 48 | Размер шрифта (8-200) |
| `price.color` | string | "#000000" | Цвет текста в HEX |
| `price.bold` | bool | true | Жирный шрифт |
| `price.alignment` | string | "center" | Выравнивание: "left", "center", "right" |
| `price.currency_format` | string | "RUB" | Валюта: "RUB", "USD", "EUR" |
| `price.margin_top` | int | 20 | Отступ сверху |
| `price.capsule.enabled` | bool | true | Включить капсульную обводку |
| `price.capsule.color` | string | "#00FF00" | Цвет обводки в HEX |
| `price.capsule.thickness` | int | 5 | Толщина обводки |
| `price.capsule.blur` | int | 2 | Размытие обводки |

#### Contrast (Контрастность)
| Параметр | Тип | По умолчанию | Описание |
|----------|-----|--------------|----------|
| `contrast.min_threshold` | float | 4.5 | Минимальный порог контраста |
| `contrast.background_fallback` | bool | true | Автоподбор цвета фона |

#### Output (Вывод)
| Параметр | Тип | По умолчанию | Описание |
|----------|-----|--------------|----------|
| `output_path` | string | "results/out.png" | Путь для сохранения файла |

## 🚀 Быстрые примеры

### 1. Генерация креатива (реальные изображения)
```bash
curl -X POST "https://rembg.molinos.dev/generate-creative" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: test-key-123" \
  -d '{
    "product_image_url": "https://example.com/product.jpg",
    "logo_image_base64": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==",
    "product_name": "Мой товар",
    "config": {
      "price": {
        "text": "1999",
        "font_size": 60
      }
    }
  }'
```

### 2. Простой preview (быстрый)
```bash
curl -X POST "https://rembg.molinos.dev/preview-creative" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: test-key-123" \
  -d '{
    "logo_image_base64": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg=="
  }'
```

> **Примечание:** Логотип передается только в формате base64

### 3. Preview с кастомным текстом (base64 логотип)
```bash
curl -X POST "http://localhost:7000/preview-creative" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: test-key-123" \
  -d '{
    "logo_image_base64": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg==",
    "config": {
      "product_name": {
        "text": "Мой товар",
        "font_size": 40
      },
      "price": {
        "text": "1999",
        "font_size": 60
      }
    }
  }'
```

### 4. Preview с кастомными полосами
```bash
curl -X POST "http://localhost:7000/preview-creative" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: test-key-123" \
  -d '{
    "logo_image_url": "https://example.com/logo.png",
    "config": {
      "brand_stripes": {
        "color": "#006400"
      },
      "product_name": {
        "text": "Премиум товар",
        "font_size": 36,
        "color": "#2C3E50"
      },
      "price": {
        "text": "2999",
        "font_size": 56,
        "color": "#E74C3C",
        "capsule": true
      }
    }
  }'
```

## 📝 Полные примеры

### Минимальный запрос (только preview)

```json
{
  "logo_image_url": "https://example.com/logo.png"
}
```

### Полная конфигурация

```json
{
  "logo_image_url": "https://example.com/logo.png",
  "config": {
    "canvas_size": {
      "width": 800,
      "height": 600
    },
    "background_color": "#F8F9FA",
    "brand_stripes": {
      "color": "#006400",
      "height_percent": 12,
      "positions": ["top", "bottom"]
    },
    "logo": {
      "position": "top_right",
      "size_percent": 20,
      "margin_x": 15,
      "margin_y": 10
    },
    "product": {
      "height_percent": 70,
      "alignment": "center",
      "background_removal": true,
      "padding_top": 15,
      "padding_bottom": 15
    },
    "product_name": {
      "text": "Премиум корм для собак",
      "font_size": 42,
      "color": "#2C3E50",
      "bold": true,
      "alignment": "center",
      "max_lines": 3,
      "min_font_size": 18,
      "truncate_policy": "reduce_then_truncate",
      "margin_top": 15
    },
    "price": {
      "text": "2499",
      "font_size": 64,
      "color": "#E74C3C",
      "bold": true,
      "alignment": "center",
      "currency_format": "RUB",
      "margin_top": 25,
      "capsule": {
        "enabled": true,
        "color": "#F39C12",
        "thickness": 8,
        "blur": 3
      }
    },
    "contrast": {
      "min_threshold": 4.5,
      "background_fallback": true
    },
    "output_path": "results/custom_creative.png"
  }
}
```

### JavaScript

```javascript
// Предварительный просмотр с полной конфигурацией
const response = await fetch('http://localhost:7000/preview-creative', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'X-API-Key': 'test-key-123'
  },
  body: JSON.stringify({
    logo_image_url: 'https://example.com/logo.png',
    config: {
      brand_stripes: {
        color: '#006400',
        height_percent: 12
      },
      product_name: {
        text: 'Премиум корм для собак',
        font_size: 42,
        color: '#2C3E50',
        bold: true
      },
      price: {
        text: '2499',
        font_size: 64,
        color: '#E74C3C',
        currency_format: 'RUB',
        capsule: {
          enabled: true,
          color: '#F39C12',
          thickness: 8
        }
      }
    }
  })
});

const result = await response.json();
console.log('Preview создан:', result.output_file);
```

### Python

```python
import requests

# Предварительный просмотр
response = requests.post(
    'http://localhost:7000/preview-creative',
    headers={
        'Content-Type': 'application/json',
        'X-API-Key': 'test-key-123'
    },
    json={
        'logo_image_url': 'https://example.com/logo.png',
        'config': {
            'product_name': {
                'text': 'Тестовый товар',
                'font_size': 32
            },
            'price': {
                'text': '1299',
                'font_size': 60
            }
        }
    }
)

result = response.json()
print(f"Preview создан: {result['output_file']}")
```

### cURL

```bash
# Предварительный просмотр
curl -X POST "http://localhost:7000/preview-creative" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: test-key-123" \
  -d '{
    "logo_image_url": "https://example.com/logo.png",
    "config": {
      "product_name": {
        "text": "Тестовый товар",
        "font_size": 32
      },
      "price": {
        "text": "1299",
        "font_size": 60
      }
    }
  }'
```

## 🔧 Локальные файлы

Для тестирования можно использовать локальные файлы:

```json
{
  "logo_image_url": "https://example.com/logo.png"
}
```

## 📊 Коды ответов

| Код | Описание |
|-----|----------|
| 200 | Успешно |
| 400 | Неверный запрос |
| 401 | Неверный API-ключ |
| 404 | Файл не найден |
| 500 | Ошибка сервера |

## 🚨 Ошибки

### Неверный API-ключ
```json
{
  "detail": "Invalid API key"
}
```

### Ошибка генерации
```json
{
  "detail": "Creative generation failed: [описание ошибки]"
}
```

## 📚 Дополнительные ресурсы

- **Swagger UI:** https://rembg.molinos.dev/docs (продакшн) или http://localhost:7000/docs (локально)
- **OpenAPI:** https://rembg.molinos.dev/openapi.json (продакшн) или http://localhost:7000/openapi.json (локально)
