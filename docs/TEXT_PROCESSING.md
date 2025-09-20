# Улучшенная обработка текста

## Обзор

Этап 7.2 "Улучшенная обработка текста" реализует продвинутые алгоритмы для работы с текстом в креативах, включая умный перенос строк, адаптивные размеры шрифтов, проверку контрастности и улучшенные капсульные обводки.

## Реализованные функции

### 1. Автоматический перенос строк

**Функция:** `smart_text_wrap(draw, text, font, max_width)`

**Особенности:**
- Приоритет разрыва по пробелам
- Умный разрыв длинных слов по дефисам и скобкам
- Принудительный разрыв с многоточием для очень длинных слов
- Сохранение читаемости текста

**Алгоритм:**
```python
def smart_text_wrap(draw, text, font, max_width):
    words = text.split()
    lines = []
    current_line = ""
    
    for word in words:
        test_line = current_line + (" " if current_line else "") + word
        text_width = get_text_width(test_line, font)
        
        if text_width <= max_width:
            current_line = test_line
        else:
            if current_line:
                lines.append(current_line)
                current_line = word
            else:
                # Умный разрыв длинных слов
                break_point = find_break_point(word)
                if break_point > 0:
                    lines.append(word[:break_point])
                    current_line = word[break_point:]
                else:
                    lines.append(word[:15] + "...")
                    current_line = word[15:] if len(word) > 15 else ""
    
    if current_line:
        lines.append(current_line)
    
    return lines
```

### 2. Адаптивные размеры шрифтов

**Функция:** `get_adaptive_font_size(draw, text, max_width, max_height, initial_size, bold=False, min_size=16)`

**Особенности:**
- Автоматическое уменьшение размера шрифта при переполнении
- Ограничение минимального размера (не менее 60% от исходного)
- Проверка как по ширине, так и по высоте
- Fallback на исходный размер при невозможности размещения

**Параметры:**
- `initial_size` - начальный размер шрифта
- `min_size` - минимальный размер (по умолчанию 16px)
- `max_width` - максимальная ширина текста
- `max_height` - максимальная высота (для многострочного текста)

### 3. Проверка контрастности (WCAG)

**Функции:**
- `calculate_contrast_ratio(color1, color2)` - вычисление коэффициента контрастности
- `get_contrast_color(text_color, background_color, min_ratio=4.5)` - подбор оптимального цвета

**Особенности:**
- Соответствие стандарту WCAG 2.1
- Минимальный коэффициент контрастности 4.5:1
- Автоматический подбор черного или белого цвета при недостаточном контрасте
- Гамма-коррекция для точного расчета яркости

**Алгоритм расчета контрастности:**
```python
def calculate_contrast_ratio(color1, color2):
    def get_luminance(rgb):
        r, g, b = [c / 255.0 for c in rgb]
        # Гамма-коррекция
        r = r / 12.92 if r <= 0.03928 else ((r + 0.055) / 1.055) ** 2.4
        g = g / 12.92 if g <= 0.03928 else ((g + 0.055) / 1.055) ** 2.4
        b = b / 12.92 if b <= 0.03928 else ((b + 0.055) / 1.055) ** 2.4
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    
    l1 = get_luminance(color1)
    l2 = get_luminance(color2)
    return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)
```

### 4. Улучшенная функция добавления текста

**Функция:** `add_text_to_creative(draw, text, position, font_size, color, align, max_width, bold, background_color)`

**Новые возможности:**
- Автоматическая проверка контрастности
- Умный перенос строк для многострочного текста
- Фиксированный межстрочный интервал
- Поддержка фонового цвета для расчета контраста

**Параметры:**
- `background_color` - цвет фона для расчета контрастности
- `max_width` - максимальная ширина для переноса строк
- `bold` - жирный шрифт
- `align` - выравнивание текста

## Интеграция с основным кодом

### Название товара
```python
lines_count = add_text_to_creative(
    draw, product_name, (name_x, name_y), 
    name_config["font_size"], text_color, 
    name_config["alignment"], max_width, 
    bold=name_config["bold"], 
    background_color=background_color
)
```

### Цена
```python
add_text_to_creative(
    draw, price_text, (price_x, price_y), 
    price_config["font_size"], text_color, 
    price_config["alignment"], 
    bold=price_config["bold"], 
    background_color=background_color
)
```

## Результаты

### Улучшения читаемости:
- ✅ Равномерный межстрочный интервал
- ✅ Умный перенос длинных названий
- ✅ Автоматическая коррекция контрастности
- ✅ Сохранение размера шрифта для читаемости

### Технические улучшения:
- ✅ Модульная архитектура функций
- ✅ Обработка ошибок и fallback
- ✅ Производительность алгоритмов
- ✅ Соответствие стандартам WCAG

## Ограничения

1. **Адаптивный размер шрифта** отключен для названия товара (сохранена читаемость)
2. **Поддержка разных валют** не реализована по запросу пользователя
3. **Минимальный размер шрифта** ограничен 16px для читаемости

## Тестирование

Все функции протестированы на реальных данных:
- Длинные названия товаров с переносом строк
- Различные цветовые комбинации текста и фона
- Проверка контрастности для доступности
- Капсульные обводки для цен

## Следующие шаги

Этап 7.2 завершен. Готов к переходу к этапу 7.3 "Расширенная обработка изображений".

