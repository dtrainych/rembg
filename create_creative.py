#!/usr/bin/env python3
"""
Скрипт для создания креатива с вырезанным товаром
Создает изображение 600x600 с белым фоном, зелеными полосами, логотипом и изображением собаки
"""

from PIL import Image, ImageDraw, ImageFont
import numpy as np
import os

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
    """Получает шрифт нужного размера"""
    try:
        if bold:
            # Пробуем загрузить жирный шрифт
            return ImageFont.truetype("/System/Library/Fonts/Arial Bold.ttf", size)
        else:
            # Пробуем загрузить обычный шрифт
            return ImageFont.truetype("/System/Library/Fonts/Arial.ttf", size)
    except:
        try:
            if bold:
                # Альтернативный жирный шрифт для macOS
                return ImageFont.truetype("/System/Library/Fonts/Helvetica-Bold.ttc", size)
            else:
                # Альтернативный шрифт для macOS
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
        
        # Рисуем каждую строку
        y_offset = 0
        for line in lines:
            bbox = draw.textbbox((0, 0), line, font=font)
            text_width = bbox[2] - bbox[0]
            x = position[0] - text_width // 2
            y = position[1] + y_offset
            
            draw.text((x, y), line, font=font, fill=color)
            
            # Вычисляем высоту строки для следующей
            line_height = bbox[3] - bbox[1]
            y_offset += line_height + 6  # 6px отступ между строками (уменьшен для акции)
        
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

def create_creative():
    """
    Создает креатив 600x600 с вырезанным товаром
    """
    print("🎨 Создание креатива...")
    
    # 1. Создаем базовое изображение 600x600 с белым фоном
    creative = Image.new('RGBA', (600, 600), (255, 255, 255, 255))
    
    # 2. Добавляем зеленые полосы сверху и снизу (80px высота)
    green_color = (34, 139, 34)  # Зеленый цвет
    draw = ImageDraw.Draw(creative)
    
    # Верхняя зеленая полоса
    draw.rectangle([0, 0, 600, 80], fill=green_color)
    
    # Нижняя зеленая полоса
    draw.rectangle([0, 520, 600, 600], fill=green_color)
    
    print("✅ Добавлены зеленые полосы")
    
    # 3. Вырезаем товар с прозрачным фоном
    product_path = "images/image.jpeg"
    if not os.path.exists(product_path):
        print(f"❌ Файл {product_path} не найден!")
        return None
    
    print("🔄 Вырезаем товар с фона...")
    product_nobg = remove_background_edge(product_path, "results/product_nobg.png", crop_transparent=True, background_color='white')
    
    # 4. Размещаем вырезанный товар в правой части (уменьшаем отступ от правого края)
    # Максимальная ширина: 350px (увеличиваем для меньшего отступа), максимальная высота: 420px (440-20, по 10px отступ с каждой стороны)
    max_width = 350
    max_height = 420  # 440 - 20 (по 10px отступ сверху и снизу)
    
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
    x_pos = 600 - target_width - 10  # Отступ 10px от правого края
    # Центрируем между зелеными полосами (от 80 до 520)
    available_height = 440  # 520 - 80
    y_pos = 80 + (available_height - target_height) // 2  # Центрируем в доступной области
    
    # Если товар RGB (без альфа-канала), используем paste без маски
    if product_resized.mode == 'RGB':
        creative.paste(product_resized, (x_pos, y_pos))
    else:
        creative.paste(product_resized, (x_pos, y_pos), product_resized)
    print("✅ Товар размещен в правой части")
    
    # 5. Добавляем логотип (250x50) в верхний левый угол зеленой полосы
    logo_path = "images/logo.png"
    if os.path.exists(logo_path):
        logo = Image.open(logo_path)
        logo_resized = logo.resize((250, 50), Image.Resampling.LANCZOS)
        
        # Позиция: x=15, y=10 (уменьшаем отступ слева на 5px, увеличиваем сверху на 5px)
        creative.paste(logo_resized, (15, 10), logo_resized)
        print("✅ Логотип добавлен")
    else:
        print(f"⚠️ Логотип {logo_path} не найден")
    
    # 6. Добавляем изображение собаки в нижний левый угол
    dog_path = "images/dog.png"
    if os.path.exists(dog_path):
        dog = Image.open(dog_path)
        
        # Определяем размер собаки (увеличиваем до 180x180)
        dog_size = 180
        dog_resized = dog.resize((dog_size, dog_size), Image.Resampling.LANCZOS)
        
        # Позиция: нижний левый угол с отступом 5px от левого края (x=5, y=600-180=420)
        creative.paste(dog_resized, (5, 420), dog_resized)
        print("✅ Изображение собаки добавлено")
    else:
        print(f"⚠️ Изображение собаки {dog_path} не найден")
    
    # 7. Добавляем тексты
    draw = ImageDraw.Draw(creative)
    
    # 7.1. Название товара - "Sirius сухой корм для взрослых собак (Ягненок и рис 2 кг)"
    # С отступом 10 пикселов от верхней зеленой полосы, слева, текст отцентрирован
    product_name = "Sirius сухой корм для взрослых собак (Ягненок и рис 2 кг)"
    name_y = 80 + 10  # Отступ 10px от верхней зеленой полосы
    name_x = 300 // 2  # Центр левой половины (150px)
    max_width = 280  # Максимальная ширина для левой половины (с отступами)
    
    # Добавляем название с переносом строк (шрифт увеличен в 2 раза)
    lines_count = add_text_to_creative(draw, product_name, (name_x, name_y), 36, (0, 0, 0), "center", max_width)
    print("✅ Название товара добавлено")
    
    # 7.2. Цена - "827 Р"
    # Под названием товара
    price = "827 Р"
    # Вычисляем позицию под названием (учитываем количество строк)
    font = get_font(36)
    bbox = draw.textbbox((0, 0), "Test", font=font)  # Примерная высота строки
    line_height = bbox[3] - bbox[1]
    name_total_height = lines_count * (line_height + 8)  # Увеличенный интервал между строками (8px вместо 2px)
    price_y = name_y + name_total_height + 60  # 60px отступ от названия (увеличен с 40px)
    price_x = 300 // 2  # Центр левой половины
    
    # Создаем плавную зеленую обводку вокруг блока цены в виде капсулы
    # Сначала получаем размеры текста
    font = get_font(50, bold=True)  # Уменьшаем размер шрифта с 60 до 50
    bbox = draw.textbbox((0, 0), price, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    
    # Размеры капсулы с отступами
    capsule_width = text_width + 40  # 20px отступ с каждой стороны
    capsule_height = text_height + 20  # 10px отступ сверху и снизу
    
    # Позиция капсулы (центрируем относительно текста)
    capsule_x = price_x - capsule_width // 2
    capsule_y = price_y - 10  # 10px отступ сверху от текста
    
    # Создаем капсулу точно по размеру цены
    # Сначала создаем временное изображение для точного расчета размера текста
    temp_img = Image.new('RGBA', (text_width + 50, text_height + 50), (0, 0, 0, 0))
    temp_draw = ImageDraw.Draw(temp_img)
    
    # Рисуем текст на временном изображении для точного расчета
    temp_draw.text((25, 25), price, font=font, fill=(0, 0, 0, 255))
    
    # Получаем точные границы текста
    bbox = temp_draw.textbbox((25, 25), price, font=font)
    text_left = bbox[0]
    text_top = bbox[1]
    text_right = bbox[2]
    text_bottom = bbox[3]
    
    # Размеры капсулы с отступами
    capsule_padding = 15  # Отступ от текста
    capsule_width = (text_right - text_left) + (capsule_padding * 2)
    capsule_height = (text_bottom - text_top) + (capsule_padding * 2)
    
    # Позиция капсулы (центрируем относительно текста)
    capsule_x = price_x - capsule_width // 2
    capsule_y = price_y - capsule_padding + 10  # Опускаем капсулу еще ниже
    
    # Создаем капсулу (округленный прямоугольник)
    radius = capsule_height // 2  # Радиус скругления
    
    # Рисуем капсулу с зеленой обводкой (5 пикселей) с размытием
    for i in range(5):
        # Уменьшаем прозрачность для создания градиента
        alpha = 255 - (i * 20)
        green_color = (0, 150, 0, alpha)
        
        # Рисуем капсулу с разными размерами для создания обводки
        outline_width = capsule_width + (i * 2)
        outline_height = capsule_height + (i * 2)
        outline_x = capsule_x - i
        outline_y = capsule_y - i
        
        # Радиус скругления
        outline_radius = outline_height // 2
        
        # Создаем временное изображение для размытия
        temp_img = Image.new('RGBA', (outline_width + 10, outline_height + 10), (0, 0, 0, 0))
        temp_draw = ImageDraw.Draw(temp_img)
        
        # Рисуем капсулу (округленный прямоугольник) только как контур
        temp_draw.rounded_rectangle([5, 5, outline_width + 5, outline_height + 5], 
                                   radius=outline_radius, outline=green_color, width=1, fill=None)
        
        # Применяем размытие для устранения пикселизации
        from PIL import ImageFilter
        temp_img = temp_img.filter(ImageFilter.GaussianBlur(radius=0.5))
        
        # Накладываем на основной креатив
        creative.paste(temp_img, (outline_x - 5, outline_y - 5), temp_img)
    
    # Теперь добавляем текст цены поверх капсулы
    add_text_to_creative(draw, price, (price_x, price_y), 50, (0, 0, 0), "center", bold=True)
    print("✅ Цена с капсульной обводкой добавлена")
    
    # 7.3. Акция - "БЕСПЛАТНАЯ доставка от 799"
    # В правой половине изображения на зеленой полосе
    promo_text1 = "БЕСПЛАТНАЯ"
    promo_text2 = "доставка от 799"
    
    # Позиция в правой половине (от 300px до 600px)
    # Центр правой половины
    promo_x = 300 + (300 // 2)  # 450px (центр правой половины)
    promo_y = 520 + 20  # 20px отступ от верхнего края зеленой полосы
    
    # Максимальная ширина для правой половины (с отступами)
    right_max_width = 280  # 300px - 20px отступы
    
    # Добавляем первую строку (черный цвет, жирный шрифт, размер 26)
    add_text_to_creative(draw, promo_text1, (promo_x, promo_y), 26, (0, 0, 0), "center", bold=True)
    
    # Вычисляем позицию для второй строки
    font = get_font(26, bold=True)
    bbox = draw.textbbox((0, 0), promo_text1, font=font)
    line_height = bbox[3] - bbox[1]
    promo_y2 = promo_y + line_height + 8  # 8px отступ между строками
    
    # Добавляем вторую строку
    add_text_to_creative(draw, promo_text2, (promo_x, promo_y2), 26, (0, 0, 0), "center", bold=True)
    print("✅ Акция добавлена")
    
    # 8. Сохраняем результат
    output_path = "results/out.png"
    creative.save(output_path)
    
    print(f"🎯 Креатив создан: {output_path}")
    print(f"   - Размер: {creative.size}")
    print(f"   - Режим: {creative.mode}")
    
    return creative

if __name__ == "__main__":
    creative = create_creative()
    if creative:
        print("\n🎉 Креатив успешно создан!")
    else:
        print("\n❌ Ошибка при создании креатива")