#!/usr/bin/env python3
"""
Скрипт для аккуратного вырезания объекта
Находит только края объекта и создает маску вокруг них
"""

import sys
import numpy as np
from PIL import Image
from scipy import ndimage

def find_object_edges(image_array, edge_threshold=50):
    """
    Находит края объекта, не трогая внутренние белые области
    
    Args:
        image_array: numpy.ndarray - изображение
        edge_threshold: порог для определения краев
        
    Returns:
        numpy.ndarray: маска краев
    """
    h, w = image_array.shape[:2]
    
    # Конвертируем в оттенки серого
    if len(image_array.shape) == 3:
        gray = np.mean(image_array, axis=2)
    else:
        gray = image_array
    
    # Находим края с помощью фильтра Собеля
    edges_x = ndimage.sobel(gray, axis=1)
    edges_y = ndimage.sobel(gray, axis=0)
    edges = np.sqrt(edges_x**2 + edges_y**2)
    
    # Нормализуем края
    edges = edges / edges.max()
    
    # Создаем маску сильных краев
    edge_mask = edges > (edge_threshold / 255.0)
    
    # Расширяем края для создания маски вокруг объекта
    edge_mask = ndimage.binary_dilation(edge_mask, structure=np.ones((5, 5)))
    
    return edge_mask

def create_color_mask(image_array, bg_color=(255, 255, 255), color_threshold=30):
    """
    Создает маску на основе цветового различия от фона
    
    Args:
        image_array: numpy.ndarray - изображение
        bg_color: цвет фона (R, G, B)
        color_threshold: порог цветового различия
        
    Returns:
        numpy.ndarray: маска (0-1)
    """
    # Вычисляем цветовое различие от фона
    color_diff = np.sqrt(np.sum((image_array - bg_color)**2, axis=2))
    
    # Создаем маску объекта
    object_mask = color_diff > color_threshold
    
    # Заполняем отверстия
    filled_mask = ndimage.binary_fill_holes(object_mask)
    
    # Расширяем маску
    expanded_mask = ndimage.binary_dilation(filled_mask, structure=np.ones((15, 15)))
    
    # Сглаживаем края
    smooth_mask = ndimage.gaussian_filter(expanded_mask.astype(np.float32), sigma=5)
    
    # Нормализуем
    smooth_mask = np.clip(smooth_mask, 0, 1)
    
    return smooth_mask

def create_edge_mask(image_array, edge_threshold=50, feather_margin=15):
    """
    Создает маску вокруг краев объекта
    
    Args:
        image_array: numpy.ndarray - изображение
        edge_threshold: порог для определения краев
        feather_margin: размер размытия краев
        
    Returns:
        numpy.ndarray: маска (0-1)
    """
    h, w = image_array.shape[:2]
    
    # Находим края объекта
    edge_mask = find_object_edges(image_array, edge_threshold)
    
    # Создаем маску, которая включает область внутри краев
    # Заполняем отверстия внутри краев
    filled_mask = ndimage.binary_fill_holes(edge_mask)
    
    # Расширяем маску немного внутрь, чтобы захватить весь объект
    expanded_mask = ndimage.binary_dilation(filled_mask, structure=np.ones((10, 10)))
    
    # Сглаживаем края
    smooth_mask = ndimage.gaussian_filter(expanded_mask.astype(np.float32), sigma=feather_margin/3)
    
    # Нормализуем
    smooth_mask = np.clip(smooth_mask, 0, 1)
    
    return smooth_mask

def crop_transparent_background(image):
    """
    Обрезает прозрачный фон со всех сторон, оставляя только непрозрачные области
    
    Args:
        image: PIL.Image - изображение с альфа-каналом
        
    Returns:
        PIL.Image: обрезанное изображение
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

def remove_background_edge(input_path, output_path=None, edge_threshold=50, feather_margin=15, crop_transparent=True, background_color='transparent'):
    """
    Удаляет фон, сохраняя белые области внутри объекта
    
    Args:
        input_path: путь к входному изображению
        output_path: путь для сохранения результата
        edge_threshold: порог для определения краев
        feather_margin: размер размытия краев
        crop_transparent: обрезать прозрачный фон
        background_color: цвет фона ('transparent', 'white', 'black')
    """
    if output_path is None:
        # Создаем имя выходного файла
        name_parts = input_path.rsplit('.', 1)
        output_path = f"{name_parts[0]}_nobg_edge.png"
    
    print(f"Обработка изображения: {input_path}")
    
    # Загружаем изображение
    input_image = Image.open(input_path)
    print(f"Размер изображения: {input_image.size}")
    
    # Конвертируем в RGB если нужно
    if input_image.mode != 'RGB':
        input_image = input_image.convert('RGB')
    
    # Конвертируем в numpy array
    img_array = np.array(input_image)
    
    # Создаем маску краев
    print(f"Создание маски краев (порог: {edge_threshold}, размытие: {feather_margin}px)...")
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
    
    # Сохраняем результат
    result_image.save(output_path)
    print(f"Результат сохранен: {output_path}")
    
    # Выводим статистику
    alpha = rgba[:, :, 3]
    print(f"Прозрачных пикселей: {np.sum(alpha == 0)}")
    print(f"Непрозрачных пикселей: {np.sum(alpha == 255)}")
    print(f"Полупрозрачных пикселей: {np.sum((alpha > 0) & (alpha < 255))}")
    
    return output_path

def main():
    if len(sys.argv) < 2:
        print("Использование: python3 remove_bg_edge.py <путь_к_изображению> [путь_для_сохранения] [порог_краев] [размытие]")
        sys.exit(1)
    
    input_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else None
    edge_threshold = int(sys.argv[3]) if len(sys.argv) > 3 else 50
    feather_margin = int(sys.argv[4]) if len(sys.argv) > 4 else 15
    
    try:
        result_path = remove_background_edge(input_path, output_path, edge_threshold, feather_margin)
        print("✅ Фон успешно удален (маска краев)!")
        print(f"📁 Результат: {result_path}")
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
