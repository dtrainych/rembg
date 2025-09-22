#!/usr/bin/env python3
"""
Скрипт для удаления фона с помощью библиотеки rembg
Использует AI-модель для более точного удаления фона
"""

from rembg import remove, new_session
from PIL import Image
import os

def remove_background_rembg(input_path, output_path=None):
    """
    Удаляет фон с изображения используя rembg
    
    Args:
        input_path (str): Путь к исходному изображению
        output_path (str): Путь для сохранения результата (опционально)
    
    Returns:
        PIL.Image: Изображение без фона
    """
    try:
        print(f"🔄 Обрабатываем изображение: {input_path}")
        
        # Читаем исходное изображение
        with open(input_path, 'rb') as input_file:
            input_data = input_file.read()
        
        print("🤖 Используем AI для удаления фона...")
        
        # Удаляем фон с помощью rembg с настройками
        # Используем модель u2net для лучшего качества
        from rembg import new_session
        
        # Создаем сессию с моделью u2net (более точная)
        session = new_session('u2net')
        output_data = remove(input_data, session=session)
        
        # Создаем PIL изображение из результата
        result_image = Image.open(io.BytesIO(output_data))
        
        # Убираем черную обводку - обрабатываем полупрозрачные пиксели
        if result_image.mode == 'RGBA':
            import numpy as np
            img_array = np.array(result_image)
            
            # Устанавливаем порог прозрачности для устранения полупрозрачных пикселей
            alpha_threshold = 200
            
            # Находим пиксели с низкой прозрачностью (полупрозрачные)
            low_alpha_mask = img_array[:, :, 3] < alpha_threshold
            
            # Делаем полупрозрачные пиксели полностью прозрачными
            img_array[low_alpha_mask, 3] = 0
            
            # Дополнительно убираем темные пиксели на границах
            dark_pixels = (img_array[:, :, 0] < 50) & (img_array[:, :, 1] < 50) & (img_array[:, :, 2] < 50)
            img_array[dark_pixels, 3] = 0
            
            result_image = Image.fromarray(img_array, 'RGBA')
        
        print(f"✅ Фон успешно удален!")
        print(f"   - Размер: {result_image.size}")
        print(f"   - Режим: {result_image.mode}")
        
        # Сохраняем результат если указан путь
        if output_path:
            result_image.save(output_path)
            print(f"💾 Результат сохранен: {output_path}")
        
        return result_image
        
    except Exception as e:
        print(f"❌ Ошибка при удалении фона: {str(e)}")
        return None

if __name__ == "__main__":
    import io
    import sys
    import os
    
    # Устанавливаем headless режим для OpenCV
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
    os.environ['DISPLAY'] = ':99'
    
    # Получаем аргументы командной строки
    if len(sys.argv) >= 3:
        input_image = sys.argv[1]
        output_image = sys.argv[2]
    else:
        # Путь к исходному изображению по умолчанию
        input_image = "images/product.png"
        output_image = "results/product_nobg_rembg.png"
    
    # Проверяем что исходный файл существует
    if not os.path.exists(input_image):
        print(f"❌ Файл не найден: {input_image}")
        print("📁 Доступные файлы в папке images:")
        if os.path.exists("images"):
            for file in os.listdir("images"):
                if file.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
                    print(f"   - {file}")
        exit(1)
    
    print("🎨 Удаление фона с помощью rembg...")
    print(f"📥 Исходный файл: {input_image}")
    print(f"📤 Результат: {output_image}")
    print("-" * 50)
    
    # Удаляем фон
    result = remove_background_rembg(input_image, output_image)
    
    if result:
        print("-" * 50)
        print("🎉 Готово! Фон удален с помощью AI.")
        print(f"📁 Результат сохранен в: {output_image}")
    else:
        print("❌ Не удалось удалить фон")
