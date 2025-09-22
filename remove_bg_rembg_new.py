#!/usr/bin/env python3
"""
Скрипт для удаления фона с помощью rembg
Использует AI-модель для точного удаления фона
"""

from rembg import remove, new_session
from PIL import Image
import os
import io
import sys
import numpy as np

def remove_background_rembg(input_path, output_path=None, model_name='u2net'):
    """
    Удаляет фон с изображения используя rembg с разными моделями
    
    Args:
        input_path (str): Путь к исходному изображению
        output_path (str): Путь для сохранения результата (опционально)
        model_name (str): Модель для использования ('u2net', 'u2netp', 'silueta', 'u2net_human_seg')
        
    Returns:
        PIL.Image: Изображение без фона
    """
    try:
        print(f"🔄 Обрабатываем изображение: {input_path}")
        print(f"🤖 Используем модель: {model_name}")

        # Читаем исходное изображение
        with open(input_path, 'rb') as input_file:
            input_data = input_file.read()

        # Используем выбранную модель
        session = new_session(model_name)
        output_data = remove(input_data, session=session)

        # Создаем PIL изображение из результата
        result_image = Image.open(io.BytesIO(output_data))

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

def test_all_models(input_path):
    """Тестирует все доступные модели rembg"""
    models = ['u2net', 'u2netp', 'silueta', 'u2net_human_seg']
    
    print("🧪 Тестируем все модели rembg...")
    print(f"📥 Исходный файл: {input_path}")
    print("-" * 50)
    
    for model in models:
        try:
            output_path = f"results/test_{model}.png"
            print(f"\n🔄 Тестируем модель: {model}")
            
            result = remove_background_rembg(input_path, output_path, model)
            
            if result:
                # Создаем тест с белым фоном
                white_test_path = output_path.replace('.png', '_white_bg.png')
                create_white_background_test(output_path, white_test_path)
                print(f"✅ Модель {model} - успешно")
            else:
                print(f"❌ Модель {model} - ошибка")
                
        except Exception as e:
            print(f"❌ Модель {model} - ошибка: {e}")

def main():
    """Основная функция для запуска из командной строки"""
    if len(sys.argv) < 2:
        print("Использование: python remove_bg_rembg_new.py <input_image> [output_image] [model]")
        print("Пример: python remove_bg_rembg_new.py image.jpg result.png u2netp")
        print("Модели: u2net, u2netp, silueta, u2net_human_seg")
        print("Для тестирования всех моделей: python remove_bg_rembg_new.py image.jpg --test-all")
        return
    
    input_image = sys.argv[1]
    
    # Проверяем режим тестирования всех моделей
    if len(sys.argv) > 2 and sys.argv[2] == '--test-all':
        test_all_models(input_image)
        return
    
    output_image = sys.argv[2] if len(sys.argv) > 2 else "result_no_bg.png"
    model_name = sys.argv[3] if len(sys.argv) > 3 else 'u2net'
    
    print("🎨 Удаление фона с помощью rembg...")
    print(f"📥 Исходный файл: {input_image}")
    print(f"📤 Результат: {output_image}")
    print(f"🤖 Модель: {model_name}")
    print("-" * 50)
    
    # Удаляем фон
    result = remove_background_rembg(input_image, output_image, model_name)
    
    if result:
        print("-" * 50)
        print("🎉 Готово! Фон удален с помощью AI.")
        print(f"📁 Результат сохранен в: {output_image}")
        
        # Создаем тест с белым фоном
        white_test_path = output_image.replace('.png', '_white_bg.png')
        create_white_background_test(output_image, white_test_path)
    else:
        print("❌ Не удалось удалить фон")

if __name__ == "__main__":
    main()
