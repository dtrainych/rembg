#!/usr/bin/env python3
"""
Гибридный алгоритм удаления фона
Сначала находит края товара, затем применяет rembg с защитой краев
"""

from rembg import remove, new_session
from PIL import Image
import numpy as np
import cv2
import os
import io
import sys
from scipy import ndimage

def find_product_edges(image_array):
    """
    Находит края товара для защиты от удаления (щадящий подход)
    """
    print("🔍 Анализируем края товара (щадящий режим)...")
    
    # Конвертируем в оттенки серого
    gray = cv2.cvtColor(image_array, cv2.COLOR_RGB2GRAY)
    
    # Более мягкие параметры Canny для щадящей детекции
    edges = cv2.Canny(gray, 30, 100)  # Более низкие пороги
    
    # Морфологические операции для соединения разрывов
    kernel = np.ones((2,2), np.uint8)  # Меньший kernel
    edges = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, kernel)
    
    # Меньше расширяем края - только 1 итерация
    edges = cv2.dilate(edges, kernel, iterations=1)
    
    # Дополнительно: находим области с низкой вариацией (внутренние части товара)
    from scipy.ndimage import uniform_filter
    local_variance = uniform_filter(gray**2, size=5) - uniform_filter(gray, size=5)**2
    
    # Области с низкой вариацией = внутренние части товара
    low_variance_mask = local_variance < np.percentile(local_variance, 25)
    
    # Объединяем края и внутренние области
    combined_edges = edges | (low_variance_mask * 255).astype(np.uint8)
    
    return combined_edges

def create_protection_mask(image_array, edge_mask):
    """
    Создает щадящую защитную маску на основе краев товара
    """
    print("🛡️ Создаем щадящую защитную маску...")
    
    # Находим контуры
    contours, _ = cv2.findContours(edge_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    if not contours:
        print("⚠️ Контуры не найдены, используем полную защиту")
        return np.ones(image_array.shape[:2], dtype=bool)
    
    # Находим самый большой контур (основной товар)
    largest_contour = max(contours, key=cv2.contourArea)
    
    # Создаем маску для самого большого контура
    mask = np.zeros(image_array.shape[:2], dtype=np.uint8)
    cv2.fillPoly(mask, [largest_contour], 255)
    
    # Более щадящее расширение - меньший kernel и меньше эрозии
    kernel = np.ones((10, 10), np.uint8)  # Уменьшил с 20x20 до 10x10
    protection_mask = cv2.erode(mask, kernel, iterations=1)
    
    # Дополнительно: расширяем маску наружу для защиты краев
    expand_kernel = np.ones((5, 5), np.uint8)
    protection_mask = cv2.dilate(protection_mask, expand_kernel, iterations=1)
    
    return protection_mask > 0

def remove_background_hybrid(input_path, output_path=None):
    """
    Гибридный алгоритм удаления фона с защитой краев
    """
    try:
        print(f"🔄 Обрабатываем изображение: {input_path}")
        
        # Загружаем изображение
        image = Image.open(input_path)
        image_array = np.array(image)
        
        print(f"📷 Размер: {image.size}")
        print(f"🎨 Режим: {image.mode}")
        
        # 1. Находим края товара
        edge_mask = find_product_edges(image_array)
        
        # 2. Создаем защитную маску
        protection_mask = create_protection_mask(image_array, edge_mask)
        
        # 3. Применяем rembg
        print("🤖 Применяем AI для удаления фона...")
        
        with open(input_path, 'rb') as input_file:
            input_data = input_file.read()
        
        session = new_session('u2net')
        output_data = remove(input_data, session=session)
        
        # Создаем результат
        result_image = Image.open(io.BytesIO(output_data))
        result_array = np.array(result_image)
        
        # 4. Защищаем края товара
        print("🛡️ Защищаем края товара...")
        
        if result_image.mode == 'RGBA':
            # Применяем защитную маску к альфа-каналу
            alpha_channel = result_array[:, :, 3]
            
            # В защищенных областях сохраняем оригинальные пиксели
            protected_pixels = protection_mask & (alpha_channel < 255)
            
            # Заменяем защищенные пиксели на оригинальные (только RGB)
            if image_array.shape[2] == 3:  # RGB
                result_array[protected_pixels, :3] = image_array[protected_pixels]
            else:  # RGBA
                result_array[protected_pixels, :3] = image_array[protected_pixels, :3]
            
            result_array[protected_pixels, 3] = 255  # Полная непрозрачность
            
            result_image = Image.fromarray(result_array, 'RGBA')
        
        print(f"✅ Фон удален с защитой краев!")
        print(f"   - Размер: {result_image.size}")
        print(f"   - Режим: {result_image.mode}")
        
        # Сохраняем результат
        if output_path:
            result_image.save(output_path)
            print(f"💾 Результат сохранен: {output_path}")
        
        return result_image
        
    except Exception as e:
        print(f"❌ Ошибка при удалении фона: {str(e)}")
        return None

def create_white_background_test(image_path, output_path):
    """Создает изображение с белым фоном для тестирования"""
    try:
        # Загружаем изображение
        img = Image.open(image_path)
        
        # Конвертируем в RGBA если нужно
        if img.mode != 'RGBA':
            img = img.convert('RGBA')
        
        # Создаем белый фон
        white_bg = Image.new('RGB', img.size, (255, 255, 255))  # Белый фон
        
        # Вставляем изображение на белый фон
        white_bg.paste(img, (0, 0), img)
        
        # Сохраняем результат
        white_bg.save(output_path)
        print(f"✅ Создан тест с белым фоном: {output_path}")
        
    except Exception as e:
        print(f"❌ Ошибка: {e}")

def main():
    """Основная функция для запуска из командной строки"""
    if len(sys.argv) < 2:
        print("Использование: python remove_bg_hybrid.py <input_image> [output_image]")
        print("Пример: python remove_bg_hybrid.py image.jpg result.png")
        return
    
    input_image = sys.argv[1]
    output_image = sys.argv[2] if len(sys.argv) > 2 else "result_hybrid.png"
    
    print("🎨 Гибридное удаление фона с защитой краев...")
    print(f"📥 Исходный файл: {input_image}")
    print(f"📤 Результат: {output_image}")
    print("-" * 50)
    
    # Удаляем фон
    result = remove_background_hybrid(input_image, output_image)
    
    if result:
        print("-" * 50)
        print("🎉 Готово! Фон удален с защитой краев.")
        print(f"📁 Результат сохранен в: {output_image}")
        
        # Создаем тест с белым фоном
        white_test_path = output_image.replace('.png', '_white_bg.png')
        create_white_background_test(output_image, white_test_path)
    else:
        print("❌ Не удалось удалить фон")

if __name__ == "__main__":
    main()
