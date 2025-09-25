#!/usr/bin/env python3
"""
Скрипт для создания креатива с вырезанным товаром
Создает изображение с настраиваемыми параметрами: размеры, цвета, позиции элементов
"""

from PIL import Image, ImageDraw, ImageFont
import numpy as np
import os
import sys
import json
import io
import subprocess
from typing import Dict, Any, Optional

def remove_background_hybrid(input_path, output_path=None):
    """
    Удаляет фон с изображения используя гибридный алгоритм с защитой краев
    """
    try:
        # Запускаем гибридный скрипт
        script_path = "/app/app/core/image_processing/remove_bg_hybrid.py"
        
        # Временно изменяем пути для скрипта
        temp_input = input_path
        temp_output = output_path or "temp_nobg_hybrid.png"
        
        # Запускаем скрипт из корневой директории проекта
        result = subprocess.run([
            sys.executable, script_path, temp_input, temp_output
        ], capture_output=False, text=True, cwd="/app")
        
        print(f"🔍 Гибридный скрипт завершился с кодом: {result.returncode}")
        print(f"📁 Ищем файл: {temp_output}")
        
        if result.returncode != 0:
            print(f"⚠️ Гибридный скрипт завершился с ошибкой: {result.stderr}")
            return None
        
        # Загружаем результат - проверяем все возможные пути
        search_paths = [
            temp_output,
            f"results/{os.path.basename(temp_output)}",
            f"/app/results/{os.path.basename(temp_output)}",
            f"/app/{temp_output}",
            f"/app/results/{os.path.basename(temp_output)}"
        ]
        
        for search_path in search_paths:
            if os.path.exists(search_path):
                result_image = Image.open(search_path)
                print(f"✅ Фон удален с помощью гибридного алгоритма: {search_path}")
                print(f"   - Размер: {result_image.size}")
                print(f"   - Режим: {result_image.mode}")
                return result_image
        
        print(f"❌ Гибридный скрипт не создал выходной файл")
        print(f"   - Искали пути: {search_paths}")
        print(f"   - Рабочая директория: {os.getcwd()}")
        print(f"   - Файлы в results: {os.listdir('results') if os.path.exists('results') else 'папка не существует'}")
        return None
            
    except Exception as e:
        print(f"❌ Ошибка при запуске гибридного скрипта: {str(e)}")
        return None

def remove_background_edge(input_path, output_path=None, edge_threshold=50, feather_margin=15, crop_transparent=True, background_color='transparent'):
    """
    Удаляет фон с изображения, используя библиотеку rembg
    """
    try:
        from rembg import remove, new_session
        # Используем rembg для удаления фона
        with open(input_path, 'rb') as input_file:
            input_data = input_file.read()
        
        # Удаляем фон
        output_data = remove(input_data)
        
        # Сохраняем результат
        result_image = Image.open(io.BytesIO(output_data))
        
        if output_path:
            result_image.save(output_path)
            print(f"✅ Фон удален: {output_path}")
            print(f"   - Размер: {result_image.size}")
            print(f"   - Режим: {result_image.mode}")
        
        return result_image
        
    except ImportError:
        print("⚠️ rembg не установлен, используем старый алгоритм...")
        # Fallback к старому алгоритму
        return remove_background_edge_old(input_path, output_path, edge_threshold, feather_margin, crop_transparent, background_color)

def remove_background_edge_old(input_path, output_path=None, edge_threshold=50, feather_margin=15, crop_transparent=True, background_color='transparent'):
    """
    Старый алгоритм удаления фона (Edge Mask)
    """
    from scipy.ndimage import binary_fill_holes, binary_dilation, binary_erosion
    from skimage.filters import sobel
    from skimage.morphology import remove_small_holes
    from skimage.filters import gaussian
    
    # Загружаем изображение
    img = Image.open(input_path)
    if img.mode != 'RGB':
        img = img.convert('RGB')
    
    img_array = np.array(img)
    
    # Находим края объекта
    def find_object_edges(image_array, edge_threshold=50):
        """Находит края объекта с помощью фильтра Собеля"""
        gray = np.mean(image_array, axis=2)
        edges = sobel(gray)
        return edges > (edge_threshold / 255.0)
    
    # Создаем маску на основе краев
    def create_edge_mask(image_array, edge_threshold=50, feather_margin=15):
        """Создает маску, заполняя области внутри найденных краев"""
        edges = find_object_edges(image_array, edge_threshold)
        
        # Заполняем дыры внутри краев
        mask = binary_fill_holes(edges)
        
        # Удаляем маленькие дыры
        mask = remove_small_holes(mask, area_threshold=1000)
        
        # Расширяем маску для более мягких краев
        mask = binary_dilation(mask, iterations=feather_margin)
        
        # Сглаживаем маску
        mask = gaussian(mask, sigma=3)
        
        return mask
    
    # Создаем маску
    mask = create_edge_mask(img_array, edge_threshold, feather_margin)
    
    # Создаем RGBA изображение
    h, w = img_array.shape[:2]
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    
    # Применяем маску к альфа-каналу
    rgba[:, :, 3] = (mask * 255).astype(np.uint8)
    
    # Устанавливаем фон в зависимости от параметра
    if background_color == 'white':
        # Белый фон - создаем RGB изображение без альфа-канала
        rgb = np.full((h, w, 3), 255, dtype=np.uint8)  # Белый фон
        # Копируем RGB каналы из исходного изображения только для непрозрачных областей
        opaque_mask = mask >= 0.95
        rgb[opaque_mask, :3] = img_array[opaque_mask]
        # Создаем RGB изображение
        result_image = Image.fromarray(rgb, 'RGB')
    elif background_color == 'black':
        # Черный фон - создаем RGB изображение без альфа-канала
        rgb = np.zeros((h, w, 3), dtype=np.uint8)  # Черный фон
        # Копируем RGB каналы из исходного изображения только для непрозрачных областей
        opaque_mask = mask >= 0.95
        rgb[opaque_mask, :3] = img_array[opaque_mask]
        # Создаем RGB изображение
        result_image = Image.fromarray(rgb, 'RGB')
    else:
        # Прозрачный фон (по умолчанию)
        # Копируем RGB каналы из исходного изображения только для непрозрачных областей
        opaque_mask = mask >= 0.95
        rgba[opaque_mask, :3] = img_array[opaque_mask]
        # Создаем RGBA изображение
        result_image = Image.fromarray(rgba, 'RGBA')
    
    # Обрезаем прозрачный фон если нужно
    if crop_transparent:
        print("Обрезка прозрачного фона...")
        result_image = crop_transparent_background(result_image)
    
    if output_path:
        result_image.save(output_path)
        print(f"✅ Фон удален: {output_path}")
        print(f"   - Размер: {result_image.size}")
        print(f"   - Режим: {result_image.mode}")
    
    return result_image

def crop_transparent_background(image):
    """
    Обрезает прозрачный фон со всех сторон, оставляя только непрозрачные области
    """
    # Конвертируем в numpy array
    img_array = np.array(image)
    
    # Определяем режим изображения
    if img_array.shape[2] == 4:
        # RGBA изображение
        alpha = img_array[:, :, 3]
        rows_with_content = np.any(alpha > 0, axis=1)
        cols_with_content = np.any(alpha > 0, axis=0)
        mode = 'RGBA'
    elif img_array.shape[2] == 3:
        # RGB изображение - ищем не белые области
        non_white_mask = (img_array != 255).any(axis=2)
        rows_with_content = np.any(non_white_mask, axis=1)
        cols_with_content = np.any(non_white_mask, axis=0)
        mode = 'RGB'
    else:
        # Если нет альфа-канала, возвращаем оригинал
        return image
    
    if not np.any(rows_with_content) or not np.any(cols_with_content):
        # Если нет контента, возвращаем оригинал
        return image
    
    # Находим границы
    top = np.argmax(rows_with_content)
    bottom = len(rows_with_content) - np.argmax(rows_with_content[::-1])
    left = np.argmax(cols_with_content)
    right = len(cols_with_content) - np.argmax(cols_with_content[::-1])
    
    # Обрезаем изображение
    cropped_array = img_array[top:bottom, left:right]
    
    # Создаем новое изображение
    cropped_image = Image.fromarray(cropped_array, mode)
    
    print(f"   - Обрезано: {image.size} -> {cropped_image.size}")
    print(f"   - Удалено: {image.size[0] - cropped_image.size[0]}x{image.size[1] - cropped_image.size[1]} пикселей")
    
    return cropped_image

def detect_image_format(image_path):
    """
    Определяет формат изображения по содержимому файла
    """
    try:
        with open(image_path, 'rb') as f:
            header = f.read(12)
            
        # Проверяем сигнатуры форматов
        if header.startswith(b'\xff\xd8\xff'):
            return 'JPEG'
        elif header.startswith(b'\x89PNG\r\n\x1a\n'):
            return 'PNG'
        elif header.startswith(b'RIFF') and b'WEBP' in header:
            return 'WEBP'
        elif header.startswith(b'GIF87a') or header.startswith(b'GIF89a'):
            return 'GIF'
        elif header.startswith(b'BM'):
            return 'BMP'
        else:
            return 'UNKNOWN'
    except:
        return 'UNKNOWN'

def convert_image_format(image_path, target_format='PNG', output_path=None):
    """
    Конвертирует изображение в нужный формат
    """
    try:
        # Открываем изображение
        with Image.open(image_path) as img:
            # Конвертируем в RGB если нужно (для JPEG)
            if target_format == 'JPEG' and img.mode in ('RGBA', 'LA', 'P'):
                # Создаем белый фон для прозрачных изображений
                background = Image.new('RGB', img.size, (255, 255, 255))
                if img.mode == 'P':
                    img = img.convert('RGBA')
                background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
                img = background
            elif target_format == 'PNG' and img.mode == 'RGB':
                # Сохраняем RGB как есть для PNG
                pass
            elif target_format == 'WEBP':
                # WebP поддерживает RGBA
                if img.mode == 'RGB':
                    img = img.convert('RGBA')
            
            # Определяем выходной путь
            if not output_path:
                base_name = os.path.splitext(image_path)[0]
                output_path = f"{base_name}_converted.{target_format.lower()}"
            
            # Сохраняем в нужном формате
            img.save(output_path, format=target_format, quality=95, optimize=True)
            return output_path
            
    except Exception as e:
        print(f"❌ Ошибка конвертации {image_path}: {e}")
        return image_path

def optimize_image_for_processing(image_path, max_size=(2000, 2000)):
    """
    Оптимизирует изображение для обработки:
    - Конвертирует в подходящий формат
    - Изменяет размер если нужно
    - Оптимизирует качество
    """
    try:
        with Image.open(image_path) as img:
            original_format = detect_image_format(image_path)
            print(f"📷 Формат изображения: {original_format}")
            print(f"📏 Размер: {img.size}")
            print(f"🎨 Режим: {img.mode}")
            
            # Проверяем размер
            if img.size[0] > max_size[0] or img.size[1] > max_size[1]:
                print(f"🔄 Уменьшаем размер с {img.size} до {max_size}")
                img.thumbnail(max_size, Image.Resampling.LANCZOS)
            
            # Конвертируем в оптимальный формат для обработки
            if original_format not in ['PNG', 'JPEG']:
                print(f"🔄 Конвертируем {original_format} в PNG")
                base_name = os.path.splitext(image_path)[0]
                optimized_path = f"{base_name}_optimized.png"
                img.save(optimized_path, 'PNG', optimize=True)
                return optimized_path
            
            return image_path
            
    except Exception as e:
        print(f"❌ Ошибка оптимизации {image_path}: {e}")
        return image_path

def crop_transparent_edges(image):
    """
    Обрезает прозрачные края вокруг изображения
    """
    if image.mode != 'RGBA':
        return image
    
    # Конвертируем в numpy для обработки
    img_array = np.array(image)
    
    # Находим непрозрачные пиксели (альфа > 0)
    alpha_channel = img_array[:, :, 3]
    non_transparent = alpha_channel > 0
    
    # Находим границы непрозрачной области
    rows = np.any(non_transparent, axis=1)
    cols = np.any(non_transparent, axis=0)
    
    if not np.any(rows) or not np.any(cols):
        # Если нет непрозрачных пикселей, возвращаем исходное изображение
        return image
    
    # Находим индексы границ
    top = np.argmax(rows)
    bottom = len(rows) - np.argmax(rows[::-1])
    left = np.argmax(cols)
    right = len(cols) - np.argmax(cols[::-1])
    
    # Обрезаем изображение
    cropped = image.crop((left, top, right, bottom))
    
    return cropped

def smart_resize_product(product_image, canvas_width, canvas_height, target_percent=60, min_size=(100, 100)):
    """
    Умное масштабирование товара с сохранением пропорций
    """
    original_width, original_height = product_image.size
    aspect_ratio = original_width / original_height
    
    print(f"📦 Оригинальные размеры товара: {original_width}x{original_height}")
    print(f"📐 Соотношение сторон: {aspect_ratio:.2f}")
    
    # Центральная линия - правая граница для товара
    center_line = canvas_width // 2
    available_width = canvas_width - center_line - 20  # Доступная ширина справа от центра с отступом
    
    # Вычисляем максимальные размеры на основе доступной ширины
    max_width = min(int(canvas_width * target_percent / 100), available_width)
    max_height = int(canvas_height * target_percent / 100)
    
    print(f"🎯 Целевые размеры: {max_width}x{max_height}")
    print(f"📏 Доступная ширина справа от центра: {available_width}px")
    
    # Вычисляем размеры с сохранением пропорций
    if max_width / aspect_ratio <= max_height:
        # Ограничиваем по ширине
        target_width = max_width
        target_height = int(max_width / aspect_ratio)
    else:
        # Ограничиваем по высоте
        target_height = max_height
        target_width = int(max_height * aspect_ratio)
    
    # Проверяем минимальные размеры
    if target_width < min_size[0] or target_height < min_size[1]:
        print(f"⚠️ Размер слишком мал, используем минимальные размеры")
        if min_size[0] / aspect_ratio <= min_size[1]:
            target_width = min_size[0]
            target_height = int(min_size[0] / aspect_ratio)
        else:
            target_height = min_size[1]
            target_width = int(min_size[1] * aspect_ratio)
    
    print(f"✅ Финальные размеры: {target_width}x{target_height}")
    print(f"🔍 Проверка: товар помещается в правую половину? {target_width <= available_width}")
    
    # Масштабируем изображение
    resized_image = product_image.resize((target_width, target_height), Image.Resampling.LANCZOS)
    
    return resized_image

def calculate_optimal_position(product_size, canvas_size, alignment="center", margins=(10, 10)):
    """
    Вычисляет оптимальную позицию для размещения товара
    """
    product_width, product_height = product_size
    canvas_width, canvas_height = canvas_size
    margin_x, margin_y = margins
    
    if alignment == "center":
        x = (canvas_width - product_width) // 2
        y = (canvas_height - product_height) // 2
    elif alignment == "right":
        x = canvas_width - product_width - margin_x
        y = (canvas_height - product_height) // 2
    elif alignment == "left":
        x = margin_x
        y = (canvas_height - product_height) // 2
    else:
        x = margin_x
        y = margin_y
    
    return (x, y)

def calculate_smart_position(product_size, canvas_size, stripe_height):
    """
    Умное позиционирование товара в зависимости от его пропорций:
    - Вертикальный товар: центрируется по высоте от нижнего края полос
    - Горизонтальный товар: центрируется от правого края до центральной линии
    """
    product_width, product_height = product_size
    canvas_width, canvas_height = canvas_size
    
    # Вычисляем соотношение сторон товара
    aspect_ratio = product_width / product_height
    
    # Центральная линия креатива (левая граница для текстов)
    center_line = canvas_width // 2
    
    # Доступная высота между полосами
    available_height = canvas_height - (stripe_height * 2) - 20
    
    print(f"📐 Анализ пропорций товара:")
    print(f"   - Размер: {product_width}x{product_height}")
    print(f"   - Соотношение сторон: {aspect_ratio:.2f}")
    print(f"   - Центральная линия: {center_line}px")
    print(f"   - Доступная высота: {available_height}px")
    
    if aspect_ratio < 1.0:  # Вертикальный товар (высота > ширины)
        print("📏 Вертикальный товар: центрируем в правой половине")
        
        # X: центрируем в правой половине (между центральной линией и правым краем)
        available_width = canvas_width - center_line - 20  # Доступная ширина справа от центра
        if product_width <= available_width:
            # Товар помещается, центрируем в правой половине
            x = center_line + (available_width - product_width) // 2
        else:
            # Товар слишком широкий, размещаем от правого края
            x = canvas_width - product_width - 20
        
        # Y: центрируем по доступной высоте от нижнего края верхней полосы
        y = stripe_height + 10 + (available_height - product_height) // 2
        
    else:  # Горизонтальный товар (ширина >= высоты)
        print("📐 Горизонтальный товар: центрируем от правого края до центральной линии")
        
        # X: центрируем между центральной линией и правым краем
        available_width = canvas_width - center_line - 20  # Доступная ширина справа от центра
        if product_width <= available_width:
            # Товар помещается, центрируем в доступной области
            x = center_line + (available_width - product_width) // 2
        else:
            # Товар слишком широкий, размещаем от правого края
            x = canvas_width - product_width - 20
        
        # Y: центрируем по доступной высоте
        y = stripe_height + 10 + (available_height - product_height) // 2
    
    print(f"🎯 Финальная позиция: ({x}, {y})")
    print(f"   - Отступ от центральной линии: {x + product_width - center_line}px")
    
    return (x, y)

def enhance_transparency(image, alpha_threshold=10):
    """
    Улучшает прозрачность изображения, убирая полупрозрачные пиксели
    """
    if image.mode != 'RGBA':
        return image
    
    # Конвертируем в numpy array для обработки
    img_array = np.array(image)
    alpha = img_array[:, :, 3]
    
    # Создаем бинарную маску: полностью прозрачные или непрозрачные
    binary_alpha = np.where(alpha < alpha_threshold, 0, 255)
    
    # Применяем маску
    img_array[:, :, 3] = binary_alpha
    
    return Image.fromarray(img_array, 'RGBA')

def optimize_for_paste(source_image, background_color=(255, 255, 255)):
    """
    Оптимизирует изображение для вставки на фон
    """
    if source_image.mode == 'RGBA':
        # Улучшаем прозрачность
        enhanced = enhance_transparency(source_image)
        
        # Создаем предварительный просмотр на фоне
        preview = Image.new('RGB', enhanced.size, background_color)
        preview.paste(enhanced, mask=enhanced.split()[-1])
        
        return enhanced, preview
    else:
        return source_image, source_image

def get_font(size, bold=False):
    """Получает шрифт Roboto нужного размера с поддержкой символа рубля"""
    try:
        if bold:
            # Используем Roboto Bold для жирного шрифта
            return ImageFont.truetype("fonts/Roboto-Bold.ttf", size)
        else:
            # Используем Roboto Regular для обычного шрифта
            return ImageFont.truetype("fonts/Roboto-Regular.ttf", size)
    except:
        try:
            if bold:
                # Fallback на системные шрифты
                return ImageFont.truetype("/System/Library/Fonts/Helvetica-Bold.ttc", size)
            else:
                return ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", size)
        except:
            # Используем стандартный шрифт
            return ImageFont.load_default()

def smart_text_wrap(draw, text, font, max_width):
    """
    Умный алгоритм переноса строк с учетом:
    - Приоритета пробелов для разрыва
    - Минимальной длины строки
    - Специальных символов (скобки, дефисы)
    """
    words = text.split()
    lines = []
    current_line = ""
    
    for i, word in enumerate(words):
        # Проверяем, поместится ли слово
        test_line = current_line + (" " if current_line else "") + word
        bbox = draw.textbbox((0, 0), test_line, font=font)
        text_width = bbox[2] - bbox[0]
        
        if text_width <= max_width:
            current_line = test_line
        else:
            # Если текущая строка не пустая, сохраняем её
            if current_line:
                lines.append(current_line)
                current_line = word
            else:
                # Если слово не помещается в одну строку, разбиваем принудительно
                if len(word) > 20:  # Длинное слово
                    # Ищем место для разрыва (дефис, скобка)
                    break_point = find_break_point(word)
                    if break_point > 0:
                        lines.append(word[:break_point])
                        current_line = word[break_point:]
                    else:
                        # Принудительный разрыв
                        lines.append(word[:15] + "...")
                        current_line = word[15:] if len(word) > 15 else ""
                else:
                    lines.append(word)
    
    # Добавляем последнюю строку
    if current_line:
        lines.append(current_line)
    
    return lines

def find_break_point(word):
    """Находит оптимальную точку разрыва в слове"""
    # Приоритет разрыва: дефис, скобка, середина
    for char in ['-', '(', '[', '{']:
        pos = word.find(char)
        if pos > 0 and pos < len(word) - 1:
            return pos + 1
    
    # Если нет специальных символов, разрываем по середине
    return len(word) // 2

def calculate_contrast_ratio(color1, color2):
    """
    Вычисляет коэффициент контрастности между двумя цветами (WCAG)
    Возвращает значение от 1 до 21 (21 = максимальный контраст)
    """
    def get_luminance(rgb):
        """Вычисляет относительную яркость цвета"""
        r, g, b = rgb
        # Нормализуем значения
        r = r / 255.0
        g = g / 255.0
        b = b / 255.0
        
        # Применяем гамма-коррекцию
        r = r / 12.92 if r <= 0.03928 else ((r + 0.055) / 1.055) ** 2.4
        g = g / 12.92 if g <= 0.03928 else ((g + 0.055) / 1.055) ** 2.4
        b = b / 12.92 if b <= 0.03928 else ((b + 0.055) / 1.055) ** 2.4
        
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    
    l1 = get_luminance(color1)
    l2 = get_luminance(color2)
    
    # Вычисляем коэффициент контрастности
    lighter = max(l1, l2)
    darker = min(l1, l2)
    
    return (lighter + 0.05) / (darker + 0.05)

def get_contrast_color(text_color, background_color, min_ratio=4.5):
    """
    Подбирает цвет текста с достаточным контрастом к фону
    """
    # Проверяем текущий контраст
    current_ratio = calculate_contrast_ratio(text_color, background_color)
    
    if current_ratio >= min_ratio:
        return text_color  # Контраст достаточный
    
    # Пробуем черный и белый
    black = (0, 0, 0)
    white = (255, 255, 255)
    
    black_ratio = calculate_contrast_ratio(black, background_color)
    white_ratio = calculate_contrast_ratio(white, background_color)
    
    if black_ratio >= min_ratio and black_ratio >= white_ratio:
        return black
    elif white_ratio >= min_ratio:
        return white
    else:
        # Если ни черный, ни белый не подходят, возвращаем исходный
        return text_color

def get_adaptive_font_size(draw, text, max_width, max_height, initial_size, bold=False, min_size=12):
    """
    Адаптивно подбирает размер шрифта для текста с умным анализом
    """
    font_size = initial_size
    
    # Уменьшаем минимальный размер для длинных текстов
    min_size = max(min_size, 12)  # Минимум 12px для читаемости
    
    print(f"🔍 Анализ текста: '{text[:30]}{'...' if len(text) > 30 else ''}'")
    print(f"   - Исходный размер: {initial_size}px")
    print(f"   - Максимальная ширина: {max_width}px")
    print(f"   - Максимальная высота: {max_height}px")
    
    # Сначала пробуем с переносом строк
    while font_size >= min_size:
        font = get_font(font_size, bold)
        
        # Всегда используем перенос строк для длинных текстов
        lines = smart_text_wrap(draw, text, font, max_width)
        line_height = font_size + 2
        total_height = len(lines) * line_height
        
        # Проверяем, помещается ли по высоте
        if total_height <= max_height:
            print(f"✅ Оптимальный размер найден: {font_size}px, строк: {len(lines)}")
            return font_size, lines
        else:
            print(f"   - Размер {font_size}px: высота {total_height}px (слишком высоко)")
        
        font_size -= 1  # Уменьшаем размер на 1px для более точной настройки
    
    # Если даже с минимальным размером не помещается, принудительно используем перенос
    print(f"⚠️ Принудительный перенос с минимальным размером: {min_size}px")
    font = get_font(min_size, bold)
    lines = smart_text_wrap(draw, text, font, max_width)
    return min_size, lines

def add_text_to_creative(draw, text, position, font_size, color=(0, 0, 0), align="left", max_width=None, bold=False, background_color=(255, 255, 255)):
    """Добавляет текст на изображение с улучшенной обработкой"""
    # Проверяем контрастность и корректируем цвет
    optimized_color = get_contrast_color(color, background_color)
    
    # Инициализируем шрифт
    font = get_font(font_size, bold)
    
    if max_width and align == "center":
        # Умный перенос строк без изменения размера шрифта
        lines = smart_text_wrap(draw, text, font, max_width)
        
        # Рисуем каждую строку с фиксированным межстрочным интервалом
        y_offset = 0
        for i, line in enumerate(lines):
            bbox = draw.textbbox((0, 0), line, font=font)
            text_width = bbox[2] - bbox[0]
            x = position[0] - text_width // 2
            y = position[1] + y_offset
            
            draw.text((x, y), line, font=font, fill=optimized_color)
            
            # Фиксированный межстрочный интервал
            if i < len(lines) - 1:  # Не добавляем отступ после последней строки
                y_offset += font_size + 2  # Используем исходный размер + 2px отступ
        
        return len(lines)  # Возвращаем количество строк
    else:
        # Обычный текст без переноса
        if align == "center":
            bbox = draw.textbbox((0, 0), text, font=font)
            text_width = bbox[2] - bbox[0]
            x = position[0] - text_width // 2
            y = position[1]
        else:
            x, y = position
        
        draw.text((x, y), text, font=font, fill=optimized_color)
        return 1

def load_config(config_file: Optional[str] = None) -> Dict[str, Any]:
    """
    Загружает конфигурацию из файла или возвращает значения по умолчанию
    """
    default_config = {
        "canvas_size": {"width": 600, "height": 600},
        "background_color": "#FFFFFF",
        "brand_stripes": {
            "color": "#006400",
            "height_percent": 10,
            "positions": ["top", "bottom"]
        },
        "logo": {
            "position": "top_left",
            "size_percent": 40,
            "margin_x": 20,
            "margin_y": 5
        },
        "product": {
            "height_percent": 60,
            "alignment": "center",
            "background_removal": True,
            "padding_top": 15,
            "padding_bottom": 15
        },
        "product_name": {
            "text": "Sirius сухой корм для взрослых собак (Ягненок и рис 2 кг)",
            "font_size": 36,
            "color": "#000000",
            "bold": False,
            "alignment": "center",
            "max_lines": 2,
            "min_font_size": 16,
            "truncate_policy": "reduce_then_truncate",
            "margin_top": 10
        },
        "price": {
            "text": "827",
            "font_size": 48,
            "color": "#000000",
            "bold": True,
            "alignment": "center",
            "currency_format": "RUB",
            "margin_top": 20,
            "capsule": {
                "enabled": True,
                "color": "#00FF00",
                "thickness": 5,
                "blur": 2
            }
        },
        "contrast": {
            "min_threshold": 4.5,
            "background_fallback": True
        }
    }
    
    if config_file and os.path.exists(config_file):
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                user_config = json.load(f)
                # Объединяем с дефолтными значениями
                default_config.update(user_config)
                print(f"✅ Конфигурация загружена из {config_file}")
        except Exception as e:
            print(f"⚠️ Ошибка загрузки конфигурации: {e}, используются значения по умолчанию")
    
    return default_config

def create_creative(config_file: Optional[str] = None, product_path: Optional[str] = None, logo_path: Optional[str] = None):
    """
    Создает креатив с вырезанным товаром
    """
    import os
    print("🎨 Создание креатива...")
    
    # Загружаем конфигурацию
    config = load_config(config_file)
    
    # Извлекаем параметры
    canvas_width = config["canvas_size"]["width"]
    canvas_height = config["canvas_size"]["height"]
    background_color = tuple(int(config["background_color"][i:i+2], 16) for i in (1, 3, 5))
    
    # 1. Создаем базовое изображение с настраиваемыми размерами
    creative = Image.new('RGB', (canvas_width, canvas_height), background_color)
    
    # 2. Добавляем брендовые полосы
    stripe_color = tuple(int(config["brand_stripes"]["color"][i:i+2], 16) for i in (1, 3, 5))
    stripe_height = int(canvas_height * config["brand_stripes"]["height_percent"] / 100)
    draw = ImageDraw.Draw(creative)
    
    # Добавляем полосы согласно конфигурации
    if "top" in config["brand_stripes"]["positions"]:
        draw.rectangle([0, 0, canvas_width, stripe_height], fill=stripe_color)
    
    if "bottom" in config["brand_stripes"]["positions"]:
        bottom_y = canvas_height - stripe_height
        draw.rectangle([0, bottom_y, canvas_width, canvas_height], fill=stripe_color)
    
    print("✅ Добавлены брендовые полосы")
    
    # 3. Оптимизируем и вырезаем товар с прозрачным фоном
    if product_path is None:
        # Пытаемся получить путь из конфигурации
        product_path = config.get("temp_product_path", "images/image.jpeg")
    if not os.path.exists(product_path):
        print(f"❌ Файл {product_path} не найден!")
        return None
    
    # Оптимизируем изображение для обработки
    print("🔄 Оптимизация изображения...")
    optimized_path = optimize_image_for_processing(product_path, max_size=(2000, 2000))
    
    print("🔄 Вырезаем товар с фона...")
    
    # Удаляем фон с помощью гибридного алгоритма с защитой краев
    product_nobg_path = config.get("product_nobg_path", "results/product_nobg.png")
    product_nobg = remove_background_hybrid(
        optimized_path, 
        product_nobg_path
    )
    
    # Fallback: если гибридный алгоритм не сработал, используем исходное изображение
    if product_nobg is None:
        print("⚠️ Гибридный алгоритм не сработал, используем исходное изображение")
        product_nobg = Image.open(optimized_path)
        if product_nobg.mode != 'RGBA':
            product_nobg = product_nobg.convert('RGBA')
    
    # Обрезаем пустое пространство вокруг товара
    print("✂️ Обрезаем пустое пространство вокруг товара...")
    product_nobg = crop_transparent_edges(product_nobg)
    print(f"   - Размер после обрезки: {product_nobg.size}")
    
    # Конвертируем прозрачный фон в белый для избежания черной обводки
    if product_nobg.mode == 'RGBA':
        print("🔄 Конвертируем прозрачный фон в белый...")
        # Создаем белый фон
        white_bg = Image.new('RGB', product_nobg.size, (255, 255, 255))
        # Накладываем изображение с альфа-каналом на белый фон
        product_nobg = Image.alpha_composite(white_bg.convert('RGBA'), product_nobg).convert('RGB')
        print(f"   - Новый режим: {product_nobg.mode}")
    
    # 4. Умное размещение товара с автоматическим масштабированием
    print("🔄 Умное масштабирование товара...")
    
    # Вычисляем доступную высоту (между полосами)
    available_height = canvas_height - (stripe_height * 2) - 20  # Высота минус полосы минус отступы
    
    # Умное масштабирование товара
    product_resized = smart_resize_product(
        product_nobg, 
        config["canvas_size"]["width"], 
        config["canvas_size"]["height"],
        target_percent=75  # Уменьшаем до 70% чтобы товар не залезал на полосы
    )
    
    # Умное позиционирование в зависимости от пропорций товара
    x_pos, y_pos = calculate_smart_position(
        product_resized.size, 
        (canvas_width, canvas_height), 
        stripe_height
    )
    
    # Оптимизируем изображение для вставки
    print("🔄 Оптимизация прозрачности...")
    optimized_product, preview = optimize_for_paste(product_resized, background_color)
    
    # Вставляем товар с улучшенной прозрачностью
    if optimized_product.mode == 'RGB':
        creative.paste(optimized_product, (x_pos, y_pos))
    else:
        creative.paste(optimized_product, (x_pos, y_pos), optimized_product)
    print("✅ Товар размещен в правой части")
    
    # 5. Добавляем логотип согласно конфигурации
    if logo_path is None:
        # Пытаемся получить путь из конфигурации
        logo_path = config.get("temp_logo_path", "images/logo.png")
    if os.path.exists(logo_path):
        logo = Image.open(logo_path)
        
        # Размер логотипа в процентах от ширины канваса
        logo_size = int(canvas_width * config["logo"]["size_percent"] / 100)
        logo_resized = logo.resize((logo_size, int(logo_size * logo.height / logo.width)), Image.Resampling.LANCZOS)
        
        # Позиционирование логотипа
        if config["logo"]["position"] == "top_left":
            logo_x = config["logo"]["margin_x"]
            logo_y = config["logo"]["margin_y"]
        elif config["logo"]["position"] == "top_right":
            logo_x = canvas_width - logo_size - config["logo"]["margin_x"]
            logo_y = config["logo"]["margin_y"]
        else:  # center
            logo_x = (canvas_width - logo_size) // 2
            logo_y = config["logo"]["margin_y"]
        
        creative.paste(logo_resized, (logo_x, logo_y), logo_resized if logo_resized.mode == 'RGBA' else None)
        print("✅ Логотип добавлен")
    else:
        print(f"⚠️ Логотип {logo_path} не найден")
    
    
    # 7. Добавляем тексты согласно конфигурации
    draw = ImageDraw.Draw(creative)
    
    # Инициализируем переменные
    lines_count = 1
    name_y = stripe_height + 10
    
    # Инициализируем переменные для цены
    adaptive_font_size = 48  # размер по умолчанию
    lines_count = 1  # количество строк по умолчанию
    name_y = stripe_height + 10  # позиция названия по умолчанию
    price_available_height = 100  # доступная высота для цены по умолчанию
    
    # 7.1. Название товара
    if "title" in config and config["title"] is not None:
        # Если title - это строка, создаем конфигурацию по умолчанию
        if isinstance(config["title"], str):
            product_name = config["title"]
            # Конфигурация по умолчанию для названия
            name_config = {
                "font_size": 48,
                "color": "#000000",
                "alignment": "center",
                "bold": False,
                "margin_top": 10
            }
        else:
            # Если title - это объект конфигурации
            name_config = config["title"]
            product_name = name_config.get("text", "")
        
        name_y = stripe_height + name_config["margin_top"]
        name_x = canvas_width // 4  # Центр левой четверти
        max_width = canvas_width // 2 - 40  # Максимальная ширина для левой половины
        
        # Цвет текста
        text_color = tuple(int(name_config["color"][i:i+2], 16) for i in (1, 3, 5))
        
        # Умное масштабирование названия товара
        print("🔄 Анализируем размер названия товара...")
        
        # Вычисляем доступную высоту для названия + цены
        # Общая область: от полосы + 50px до низа холста
        # Разделяем: 70% для названия, 30% для цены
        total_available_height = canvas_height - stripe_height - 50  # От полосы + 50px до низа
        name_available_height = int(total_available_height * 0.7)  # 70% для названия
        price_available_height = int(total_available_height * 0.3)  # 30% для цены
        
        print(f"📏 Расчет области для текста и цены:")
        print(f"   - Общая доступная высота: {total_available_height}px")
        print(f"   - Для названия: {name_available_height}px (70%)")
        print(f"   - Для цены: {price_available_height}px (30%)")
        
        available_height = name_available_height
        
        # Получаем адаптивный размер шрифта
        adaptive_font_size, lines = get_adaptive_font_size(
            draw, 
            product_name, 
            max_width, 
            available_height, 
            name_config["font_size"], 
            bold=name_config["bold"],
            min_size=16
        )
        
        print(f"   - Исходный размер шрифта: {name_config['font_size']}")
        print(f"   - Адаптивный размер: {adaptive_font_size}")
        print(f"   - Количество строк: {len(lines)}")
        print(f"   - Доступная ширина: {max_width}px")
        print(f"   - Доступная высота: {available_height}px")
        
        # Добавляем название с адаптивным размером шрифта
        lines_count = add_text_to_creative(draw, product_name, (name_x, name_y), adaptive_font_size, text_color, name_config["alignment"], max_width, bold=name_config["bold"], background_color=background_color)
        print("✅ Название товара добавлено с адаптивным размером")
    
    # 7.2. Цена
    if "price" in config and config["price"] is not None:
        price_config = config["price"]
        price_text = price_config["text"]
        
        # Форматирование валюты
        if price_config["currency_format"] == "RUB":
            price_text = f"{price_text} ₽"  # Используем правильный символ рубля
        elif price_config["currency_format"] == "USD":
            price_text = f"${price_text}"
        elif price_config["currency_format"] == "EUR":
            price_text = f"€{price_text}"
        
        # Позиция цены
        price_x = canvas_width // 4  # Центр левой четверти
        
        # Рассчитываем позицию цены правильно
        # Цена должна быть сразу после названия
        # name_y - это позиция названия, lines_count - количество строк названия
        # Высота одной строки названия = adaptive_font_size + 2
        line_height = adaptive_font_size + 2
        price_y = name_y + (lines_count * line_height) + 20  # 20px отступ после названия
        
        print(f"📍 Позиция цены:")
        print(f"   - X: {price_x}px (центр левой четверти)")
        print(f"   - Y: {price_y}px (после названия + 20px отступ)")
        print(f"   - Позиция названия: {name_y}px")
        print(f"   - Количество строк названия: {lines_count}")
        print(f"   - Высота строки: {line_height}px")
        print(f"   - Доступная область для цены: {price_available_height}px")
        
        # Цвет текста
        text_color = tuple(int(price_config["color"][i:i+2], 16) for i in (1, 3, 5))
        
        # Капсульная обводка (если включена)
        capsule_enabled = price_config.get("capsule", False)
        if capsule_enabled:
            # Используем цвет из brand_stripes
            stripe_color = tuple(int(config["brand_stripes"]["color"][i:i+2], 16) for i in (1, 3, 5))
            capsule_color = stripe_color
            thickness = 5
            
            # Получаем размеры текста
            font = get_font(price_config["font_size"], bold=price_config["bold"])
            bbox = draw.textbbox((0, 0), price_text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            # Размеры капсулы
            capsule_width = text_width + 30
            capsule_height = text_height + 20
            capsule_x = price_x - capsule_width // 2
            capsule_y = price_y - 3  # Еще на пиксель ниже
            
            # Рисуем капсулу
            for i in range(thickness):
                alpha = 255 - (i * 20)
                outline_color = (*capsule_color, alpha)
                
                outline_width = capsule_width + (i * 2)
                outline_height = capsule_height + (i * 2)
                outline_x = capsule_x - i
                outline_y = capsule_y - i
                
                # Создаем временное изображение для капсулы
                temp_img = Image.new('RGBA', (outline_width + 10, outline_height + 10), (0, 0, 0, 0))
                temp_draw = ImageDraw.Draw(temp_img)
                
                # Рисуем капсулу
                temp_draw.rounded_rectangle([5, 5, outline_width + 5, outline_height + 5], 
                                           radius=outline_height // 2, outline=outline_color, width=1, fill=None)
                
                # Применяем размытие
                from PIL import ImageFilter
                temp_img = temp_img.filter(ImageFilter.GaussianBlur(radius=0.5))
                
                # Накладываем на основной креатив
                creative.paste(temp_img, (outline_x - 5, outline_y - 5), temp_img)
        
        # Добавляем текст цены
        add_text_to_creative(draw, price_text, (price_x, price_y), price_config["font_size"], text_color, price_config["alignment"], bold=price_config["bold"], background_color=background_color)
        print("✅ Цена добавлена")
    
    
    # 8. Сохраняем результат
    output_path = config.get("output_path") or "results/out.png"
    
    # Убеждаемся, что файл сохраняется в папку results/
    if not output_path.startswith("results/"):
        filename = os.path.basename(output_path)
        output_path = f"results/{filename}"
    
    # Создаем папку results/ если её нет
    os.makedirs("results", exist_ok=True)
    
    creative.save(output_path)
    
    print(f"🎯 Креатив создан: {output_path}")
    print(f"   - Размер: {creative.size}")
    print(f"   - Режим: {creative.mode}")
    
    return creative

if __name__ == "__main__":
    # Поддержка аргументов командной строки
    config_file = None
    if len(sys.argv) > 1:
        config_file = sys.argv[1]
    
    creative = create_creative(config_file)
    if creative:
        print("\n🎉 Креатив успешно создан!")
    else:
        print("\n❌ Ошибка при создании креатива")