#!/usr/bin/env python3
"""
Скрипт для создания тестовых изображений с красным фоном
"""

from PIL import Image
import os

def create_red_background_test(image_path, output_path):
    """Создает изображение с красным фоном для тестирования"""
    try:
        # Загружаем изображение
        img = Image.open(image_path)
        
        # Конвертируем в RGBA если нужно
        if img.mode != 'RGBA':
            img = img.convert('RGBA')
        
        # Создаем красный фон
        red_bg = Image.new('RGB', img.size, (255, 0, 0))  # Красный фон
        
        # Вставляем изображение на красный фон
        red_bg.paste(img, (0, 0), img)
        
        # Сохраняем результат
        red_bg.save(output_path)
        print(f"✅ Создан тест с красным фоном: {output_path}")
        
    except Exception as e:
        print(f"❌ Ошибка: {e}")

def main():
    """Создаем тесты для всех товаров"""
    test_images = [
        ("images/image.jpeg", "results/test_image_red_bg.jpg"),
        ("images/1.webp", "results/test_1_red_bg.jpg"),
        ("images/2.png", "results/test_2_red_bg.jpg")
    ]
    
    for input_path, output_path in test_images:
        if os.path.exists(input_path):
            create_red_background_test(input_path, output_path)
        else:
            print(f"❌ Файл не найден: {input_path}")

if __name__ == "__main__":
    main()
