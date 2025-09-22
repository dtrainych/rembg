#!/usr/bin/env python3
"""
Оригинальный скрипт для аккуратного вырезания объекта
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
        bg_color: цвет фона для сравнения
        color_threshold: порог цветового различия
        
    Returns:
        numpy.ndarray: маска объекта
    """
    h, w = image_array.shape[:2]
    
    # Вычисляем цветовое расстояние от фона
    color_diff = np.sqrt(np.sum((image_array - bg_color)**2, axis=2))
    
    # Создаем маску на основе цветового различия
    color_mask = color_diff > color_threshold
    
    return color_mask

def remove_background_edge(input_path, output_path=None, edge_threshold=50, feather_margin=15, crop_transparent=True, background_color='transparent'):
    """
    Простой алгоритм удаления фона - только фильтр Собеля
    """
    try:
        print(f"🔄 Обрабатываем изображение: {input_path}")
        
        # Загружаем изображение
        image = Image.open(input_path)
        print(f"📷 Формат изображения: {image.format}")
        print(f"📏 Размер: {image.size}")
        print(f"🎨 Режим: {image.mode}")
        
        # Конвертируем в RGB если нужно
        if image.mode != 'RGB':
            if image.mode == 'RGBA':
                # Создаем белый фон для RGBA
                background = Image.new('RGB', image.size, (255, 255, 255))
                background.paste(image, mask=image.split()[-1])
                image = background
            else:
                image = image.convert('RGB')
        
        # Конвертируем в numpy array
        image_array = np.array(image)
        
        print("🔍 Анализ контраста - защита товара...")
        
        # Конвертируем в оттенки серого
        gray = np.mean(image_array, axis=2)
        
        # Анализ локального контраста
        from scipy.ndimage import uniform_filter
        local_mean = uniform_filter(gray, size=5)
        local_std = uniform_filter(gray**2, size=5) - local_mean**2
        local_std = np.sqrt(local_std)
        
        # Нормализуем контраст
        contrast = local_std / (local_mean + 1e-6)
        contrast = contrast / contrast.max()
        
        # Низкий порог контраста - только четкие границы
        edge_mask = contrast > 0.05
        
        # Минимальное расширение
        edge_mask = ndimage.binary_dilation(edge_mask, structure=np.ones((1, 1)))
        
        # НЕ заполняем - только края
        filled_mask = edge_mask
        
        print("🛡️ Защита товара - только контрастные границы")
        
        # Размытие краев
        if feather_margin > 0:
            print(f"🔄 Размываем края...")
            blurred_mask = ndimage.gaussian_filter(filled_mask.astype(float), sigma=feather_margin/3)
            alpha_channel = (blurred_mask * 255).astype(np.uint8)
        else:
            alpha_channel = (filled_mask * 255).astype(np.uint8)
        
        # Создаем RGBA изображение
        result_array = np.zeros((image_array.shape[0], image_array.shape[1], 4), dtype=np.uint8)
        result_array[:, :, :3] = image_array
        result_array[:, :, 3] = alpha_channel
        
        # Белая обводка
        transparent_pixels = alpha_channel < 128
        result_array[transparent_pixels, 0] = 255
        result_array[transparent_pixels, 1] = 255
        result_array[transparent_pixels, 2] = 255
        
        # Создаем PIL изображение
        result_image = Image.fromarray(result_array, 'RGBA')
        
        # Обрезка
        if crop_transparent:
            print("🔄 Обрезка прозрачного фона...")
            bbox = result_image.getbbox()
            if bbox:
                result_image = result_image.crop(bbox)
                print(f"   - Обрезано: {image.size} -> {result_image.size}")
        
        # Сохраняем
        if output_path:
            result_image.save(output_path)
            print(f"💾 Результат сохранен: {output_path}")
        
        print(f"✅ Фон удален: {output_path or 'в памяти'}")
        print(f"   - Размер: {result_image.size}")
        print(f"   - Режим: {result_image.mode}")
        
        return result_image
        
    except Exception as e:
        print(f"❌ Ошибка при удалении фона: {str(e)}")
        return None

def main():
    """Основная функция для запуска из командной строки"""
    if len(sys.argv) < 2:
        print("Использование: python remove_bg_edge_original.py <input_image> [output_image]")
        print("Пример: python remove_bg_edge_original.py image.jpg result.png")
        return
    
    input_image = sys.argv[1]
    output_image = sys.argv[2] if len(sys.argv) > 2 else "result_no_bg.png"
    
    print("🎨 Удаление фона с помощью анализа краев...")
    print(f"📥 Исходный файл: {input_image}")
    print(f"📤 Результат: {output_image}")
    print("-" * 50)
    
    # Удаляем фон
    result = remove_background_edge(
        input_image, 
        output_image,
        edge_threshold=50,
        feather_margin=15,
        crop_transparent=True,
        background_color='transparent'
    )
    
    if result:
        print("-" * 50)
        print("🎉 Готово! Фон удален с помощью анализа краев.")
        print(f"📁 Результат сохранен в: {output_image}")
    else:
        print("❌ Не удалось удалить фон")

if __name__ == "__main__":
    main()
