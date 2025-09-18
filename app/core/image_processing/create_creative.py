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
from typing import Dict, Any, Optional

def remove_background_edge(input_path, output_path=None, edge_threshold=50, feather_margin=15, crop_transparent=True, background_color='transparent'):
    """
    Удаляет фон с изображения, используя алгоритм Edge Mask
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
        # Сначала делаем все белым
        rgba[:, :, :3] = 255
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

def add_text_to_creative(draw, text, position, font_size, color=(0, 0, 0), align="left", max_width=None, bold=False):
    """Добавляет текст на изображение с поддержкой переноса строк"""
    font = get_font(font_size, bold)
    
    if max_width and align == "center":
        # Разбиваем текст на строки
        words = text.split()
        lines = []
        current_line = ""
        
        for word in words:
            test_line = current_line + (" " if current_line else "") + word
            bbox = draw.textbbox((0, 0), test_line, font=font)
            text_width = bbox[2] - bbox[0]
            
            if text_width <= max_width:
                current_line = test_line
            else:
                if current_line:
                    lines.append(current_line)
                    current_line = word
                else:
                    lines.append(word)
        
        if current_line:
            lines.append(current_line)
        
        # Рисуем каждую строку с фиксированным межстрочным интервалом
        y_offset = 0
        for i, line in enumerate(lines):
            bbox = draw.textbbox((0, 0), line, font=font)
            text_width = bbox[2] - bbox[0]
            x = position[0] - text_width // 2
            y = position[1] + y_offset
            
            draw.text((x, y), line, font=font, fill=color)
            
            # Фиксированный межстрочный интервал
            if i < len(lines) - 1:  # Не добавляем отступ после последней строки
                y_offset += font_size + 2  # Используем размер шрифта + 2px отступ
        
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
        
        draw.text((x, y), text, font=font, fill=color)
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
            "padding_top": 10,
            "padding_bottom": 10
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

def create_creative(config_file: Optional[str] = None):
    """
    Создает креатив с вырезанным товаром
    """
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
    
    # 3. Вырезаем товар с прозрачным фоном
    product_path = "images/image.jpeg"
    if not os.path.exists(product_path):
        print(f"❌ Файл {product_path} не найден!")
        return None
    
    print("🔄 Вырезаем товар с фона...")
    product_nobg = remove_background_edge(product_path, "results/product_nobg.png", crop_transparent=True, background_color='transparent')
    
    # 4. Размещаем вырезанный товар в правой части
    # Динамические размеры на основе канваса
    max_width = int(canvas_width * 0.6)  # 60% от ширины канваса
    max_height = canvas_height - (stripe_height * 2) - 20  # Высота минус полосы минус отступы
    
    # Используем оригинальные пропорции изображения для правильного масштабирования
    original_width, original_height = product_nobg.size
    aspect_ratio = original_width / original_height
    
    print(f"   - Оригинальные размеры: {original_width}x{original_height}")
    print(f"   - Соотношение сторон: {aspect_ratio:.2f}")
    
    # Вычисляем размеры с сохранением пропорций - используем максимально возможный размер
    if max_width / aspect_ratio <= max_height:
        # Ограничиваем по ширине - используем всю ширину
        target_width = max_width
        target_height = int(max_width / aspect_ratio)
    else:
        # Ограничиваем по высоте - используем максимальную высоту с отступами
        target_height = max_height
        target_width = int(max_height * aspect_ratio)
    
    product_resized = product_nobg.resize((target_width, target_height), Image.Resampling.LANCZOS)
    
    # Размещаем ближе к правому краю
    x_pos = canvas_width - target_width - 10  # Отступ 10px от правого края
    # Центрируем между зелеными полосами
    available_height = canvas_height - (stripe_height * 2)  # Учитываем две полосы
    y_pos = stripe_height + (available_height - target_height) // 2  # Центрируем в доступной области
    
    # Если товар RGB (без альфа-канала), используем paste без маски
    if product_resized.mode == 'RGB':
        creative.paste(product_resized, (x_pos, y_pos))
    else:
        creative.paste(product_resized, (x_pos, y_pos), product_resized)
    print("✅ Товар размещен в правой части")
    
    # 5. Добавляем логотип согласно конфигурации
    logo_path = "images/logo.png"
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
    
    # 7.1. Название товара
    if "product_name" in config and config["product_name"] is not None:
        name_config = config["product_name"]
        product_name = name_config["text"]
        name_y = stripe_height + name_config["margin_top"]
        name_x = canvas_width // 4  # Центр левой четверти
        max_width = canvas_width // 2 - 40  # Максимальная ширина для левой половины
        
        # Цвет текста
        text_color = tuple(int(name_config["color"][i:i+2], 16) for i in (1, 3, 5))
        
        # Добавляем название с переносом строк
        lines_count = add_text_to_creative(draw, product_name, (name_x, name_y), name_config["font_size"], text_color, name_config["alignment"], max_width)
        print("✅ Название товара добавлено")
    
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
        price_y = name_y + lines_count * 50 + price_config["margin_top"]  # Под названием
        
        # Цвет текста
        text_color = tuple(int(price_config["color"][i:i+2], 16) for i in (1, 3, 5))
        
        # Капсульная обводка (если включена)
        if price_config.get("capsule", {}).get("enabled", False):
            capsule_config = price_config["capsule"]
            capsule_color = tuple(int(capsule_config["color"][i:i+2], 16) for i in (1, 3, 5))
            thickness = capsule_config.get("thickness", 5)
            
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
        add_text_to_creative(draw, price_text, (price_x, price_y), price_config["font_size"], text_color, price_config["alignment"], bold=price_config["bold"])
        print("✅ Цена добавлена")
    
    
    # 8. Сохраняем результат
    output_path = config.get("output_path", "results/out.png")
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