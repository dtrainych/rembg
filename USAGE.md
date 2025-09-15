# Инструкции по использованию скрипта удаления фона

## Установка

### 1. Клонирование репозитория
```bash
git clone <repository-url>
cd rembg
```

### 2. Установка зависимостей
```bash
pip install -r requirements.txt
```

## Быстрый старт

### Обработка изображения
```bash
# Базовое использование
python3 remove_bg_edge.py image.jpeg results/output.png

# С настройкой параметров
python3 remove_bg_edge.py image.jpeg results/output.png 50 15
```

## Параметры скрипта

| Параметр | Описание | По умолчанию |
|----------|----------|--------------|
| `входной_файл` | Путь к изображению (JPEG, PNG, WebP) | обязательный |
| `выходной_файл` | Путь для сохранения результата (PNG) | обязательный |
| `порог_краев` | Порог для детекции краев (0-255) | `50` |
| `размытие` | Радиус размытия краев в пикселях | `15` |

## Примеры использования

### 1. Базовое использование
```bash
# Обработка с дефолтными параметрами
python3 remove_bg_edge.py image.jpeg results/output.png
```

### 2. Настройка параметров
```bash
# Мягкие края (низкий порог, малое размытие)
python3 remove_bg_edge.py image.jpeg results/soft.png 30 10

# Четкие края (высокий порог, большое размытие)
python3 remove_bg_edge.py image.jpeg results/sharp.png 70 20
```

### 3. Обработка разных форматов
```bash
# JPEG в PNG
python3 remove_bg_edge.py image.jpeg results/output.png

# PNG в PNG
python3 remove_bg_edge.py image2.png results/output2.png

# WebP в PNG
python3 remove_bg_edge.py image3.webp results/output3.png
```

## Структура проекта

```
rembg/
├── remove_bg_edge.py    # Основной рабочий скрипт
├── results/             # Результаты обработки
│   ├── image_nobg.png
│   ├── image2_nobg.png
│   ├── image3_nobg.png
│   ├── test_*.png       # Тестовые изображения
│   └── ...
├── image.jpeg           # Исходные изображения
├── image2.png
├── image3.webp
├── requirements.txt     # Зависимости
├── README.md           # Документация
├── src/                # Исходный код (для справки)
├── tests/              # Тесты
└── models/             # Модели
```

## Алгоритм обработки

### Стратегия "Edge Mask"
1. **Детекция краев** - фильтр Собеля для поиска границ
2. **Расширение краев** - морфологическое расширение
3. **Заполнение отверстий** - устранение внутренних пустот
4. **Сглаживание** - гауссово размытие для мягких краев
5. **Создание маски** - применение к альфа-каналу
6. **Белая обводка** - RGB в прозрачных областях = белый

### Преимущества алгоритма
- ✅ Сохраняет внутренние белые пиксели объекта
- ✅ Создает естественные мягкие края
- ✅ Не повреждает детали изображения
- ✅ Работает с различными типами фонов

## Тестирование результатов

### Автоматические тесты
Скрипт автоматически создает тестовые изображения:
```bash
# После обработки создаются файлы:
results/test_output_on_red.png    # На красном фоне
results/test_output_on_black.png  # На черном фоне
```

### Проверка качества
Скрипт выводит статистику:
```
Прозрачных пикселей: 450307
Непрозрачных пикселей: 484460
Полупрозрачных пикселей: 65233
✅ Фон успешно удален (маска краев)!
```

## Производительность

### Время обработки
- **Среднее время**: ~2-3 секунды на изображение
- **Размер изображения**: до 1200x1200 пикселей
- **Устройство**: CPU (Apple Silicon M1)

### Оптимизация
- Эффективная обработка массивов NumPy
- Оптимизированные алгоритмы OpenCV
- Минимальное использование памяти

## Устранение неполадок

### Ошибка загрузки изображения
```
Ошибка: Файл не найден
```
**Решение:** Проверьте путь к файлу и его существование.

### Ошибка сохранения
```
Ошибка: Не удается сохранить файл
```
**Решение:** Убедитесь, что папка results/ существует и доступна для записи.

### Плохое качество вырезания
```
Объект поврежден или фон не удален
```
**Решение:** Попробуйте разные параметры:
```bash
# Более мягкие края
python3 remove_bg_edge.py image.jpeg results/output.png 20 5

# Более четкие края
python3 remove_bg_edge.py image.jpeg results/output.png 80 25
```

### Белый фон вместо прозрачного
```
Результат имеет белый фон
```
**Решение:** Проверьте, что сохраняете в формате PNG и открываете в программе, поддерживающей прозрачность.

## Форматы изображений

### Поддерживаемые входные форматы
- **JPEG/JPG** - сжатые изображения
- **PNG** - изображения без потерь
- **WebP** - современный формат

### Выходные форматы
- **PNG** - с поддержкой прозрачности (рекомендуется)

## Интеграция с другими проектами

### Использование в Laravel (PHP)
```php
// Вызов Python скрипта из PHP
$command = "python3 /path/to/rembg/remove_bg_edge.py {$inputPath} {$outputPath}";
$result = shell_exec($command);

// Проверка результата
if (file_exists($outputPath)) {
    echo "Фон успешно удален!";
} else {
    echo "Ошибка обработки";
}
```

### API Endpoint (Flask)
```python
from flask import Flask, request, send_file
import subprocess
import os

app = Flask(__name__)

@app.route('/remove-background', methods=['POST'])
def remove_background():
    file = request.files['image']
    input_path = 'temp_input.png'
    output_path = 'temp_output.png'
    
    # Сохраняем загруженное изображение
    file.save(input_path)
    
    try:
        # Вызываем скрипт
        result = subprocess.run([
            'python3', 'remove_bg_edge.py', 
            input_path, output_path
        ], capture_output=True, text=True)
        
        if result.returncode == 0:
            return send_file(output_path, mimetype='image/png')
        else:
            return {'error': result.stderr}, 500
            
    finally:
        # Очищаем временные файлы
        if os.path.exists(input_path):
            os.remove(input_path)
        if os.path.exists(output_path):
            os.remove(output_path)
```

### API Endpoint (FastAPI)
```python
from fastapi import FastAPI, UploadFile, File
from fastapi.responses import FileResponse
import subprocess
import os

app = FastAPI()

@app.post("/remove-background")
async def remove_background(file: UploadFile = File(...)):
    input_path = f"temp_{file.filename}"
    output_path = f"output_{file.filename}.png"
    
    # Сохраняем файл
    with open(input_path, "wb") as buffer:
        buffer.write(await file.read())
    
    try:
        # Обрабатываем
        result = subprocess.run([
            'python3', 'remove_bg_edge.py', 
            input_path, output_path
        ], capture_output=True, text=True)
        
        if result.returncode == 0:
            return FileResponse(output_path, media_type='image/png')
        else:
            return {"error": result.stderr}
            
    finally:
        # Очищаем
        if os.path.exists(input_path):
            os.remove(input_path)
        if os.path.exists(output_path):
            os.remove(output_path)
```

## Пакетная обработка

### Bash скрипт для обработки папки
```bash
#!/bin/bash
# batch_process.sh

input_dir="input_images"
output_dir="results"

mkdir -p "$output_dir"

for file in "$input_dir"/*.{jpg,jpeg,png,webp}; do
    if [ -f "$file" ]; then
        filename=$(basename "$file")
        name_without_ext="${filename%.*}"
        output_file="$output_dir/${name_without_ext}_nobg.png"
        
        echo "Обрабатываю: $filename"
        python3 remove_bg_edge.py "$file" "$output_file"
    fi
done

echo "Пакетная обработка завершена!"
```

### Python скрипт для пакетной обработки
```python
import os
import subprocess
from pathlib import Path

def batch_process(input_dir, output_dir):
    """Пакетная обработка изображений"""
    
    # Создаем папку для результатов
    Path(output_dir).mkdir(exist_ok=True)
    
    # Поддерживаемые форматы
    extensions = ['*.jpg', '*.jpeg', '*.png', '*.webp']
    
    for ext in extensions:
        for input_file in Path(input_dir).glob(ext):
            # Формируем имя выходного файла
            output_file = Path(output_dir) / f"{input_file.stem}_nobg.png"
            
            print(f"Обрабатываю: {input_file.name}")
            
            try:
                # Вызываем скрипт
                result = subprocess.run([
                    'python3', 'remove_bg_edge.py',
                    str(input_file), str(output_file)
                ], capture_output=True, text=True)
                
                if result.returncode == 0:
                    print(f"✅ Успешно: {output_file.name}")
                else:
                    print(f"❌ Ошибка: {result.stderr}")
                    
            except Exception as e:
                print(f"❌ Исключение: {e}")

# Использование
batch_process('input_images', 'results')
```

## Лицензия

Этот проект использует MIT лицензию.

---

**Автор:** Никита  
**Версия:** 1.0.0  
**Дата:** 2025  
**Статус:** ✅ Рабочий продукт
