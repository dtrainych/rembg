#!/usr/bin/env python3
"""
Демонстрационный скрипт для тестирования InSPyReNet
"""

import os
import sys
import numpy as np
from PIL import Image, ImageDraw
from pathlib import Path
import time

# Добавляем путь к модулям проекта
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.inspyrenet_model import InSPyReNetModel
from src.utils import load_image, save_image, apply_mask, create_mask, create_comparison


def create_test_image(output_path="data/test_image.png", size=(512, 512)):
    """
    Создание тестового изображения с простым объектом на фоне
    
    Args:
        output_path: Путь для сохранения тестового изображения
        size: Размер изображения (width, height)
    """
    # Создание белого фона
    image = Image.new('RGB', size, (255, 255, 255))
    draw = ImageDraw.Draw(image)
    
    # Рисование простого объекта (круг)
    center_x, center_y = size[0] // 2, size[1] // 2
    radius = min(size) // 4
    
    # Рисование круга
    draw.ellipse([
        center_x - radius, center_y - radius,
        center_x + radius, center_y + radius
    ], fill=(255, 0, 0), outline=(0, 0, 0), width=3)
    
    # Добавление текста
    draw.text((center_x - 30, center_y + radius + 20), "TEST", fill=(0, 0, 0))
    
    # Сохранение
    save_image(image, output_path)
    print(f"Тестовое изображение создано: {output_path}")
    
    return output_path


def create_complex_test_image(output_path="data/complex_test.png", size=(512, 512)):
    """
    Создание более сложного тестового изображения
    """
    # Создание градиентного фона
    image = Image.new('RGB', size, (200, 200, 200))
    draw = ImageDraw.Draw(image)
    
    # Рисование нескольких объектов
    colors = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0)]
    
    for i, color in enumerate(colors):
        x = size[0] * (i + 1) // (len(colors) + 1)
        y = size[1] // 2
        radius = 50
        
        # Рисование круга
        draw.ellipse([
            x - radius, y - radius,
            x + radius, y + radius
        ], fill=color, outline=(0, 0, 0), width=2)
        
        # Добавление номера
        draw.text((x - 5, y - 5), str(i + 1), fill=(0, 0, 0))
    
    # Добавление фоновых элементов
    for i in range(10):
        x = np.random.randint(0, size[0])
        y = np.random.randint(0, size[1])
        draw.rectangle([x, y, x + 20, y + 20], fill=(100, 100, 100))
    
    # Сохранение
    save_image(image, output_path)
    print(f"Сложное тестовое изображение создано: {output_path}")
    
    return output_path


def test_model_performance(model, image_path, iterations=5):
    """
    Тестирование производительности модели
    
    Args:
        model: Модель InSPyReNet
        image_path: Путь к тестовому изображению
        iterations: Количество итераций для тестирования
    """
    print(f"\nТестирование производительности ({iterations} итераций)...")
    
    # Загрузка изображения
    image = load_image(image_path)
    if image is None:
        print("Ошибка загрузки изображения для тестирования")
        return
    
    # Тестирование времени выполнения
    times = []
    for i in range(iterations):
        start_time = time.time()
        mask = model.predict(image)
        end_time = time.time()
        times.append(end_time - start_time)
        print(f"Итерация {i + 1}: {times[-1]:.3f} сек")
    
    # Статистика
    avg_time = np.mean(times)
    std_time = np.std(times)
    min_time = np.min(times)
    max_time = np.max(times)
    
    print(f"\nРезультаты тестирования производительности:")
    print(f"Среднее время: {avg_time:.3f} ± {std_time:.3f} сек")
    print(f"Минимальное время: {min_time:.3f} сек")
    print(f"Максимальное время: {max_time:.3f} сек")
    print(f"FPS: {1.0 / avg_time:.1f}")


def run_demo():
    """Запуск демонстрации"""
    print("=== Демонстрация InSPyReNet для вырезки товаров ===\n")
    
    # Создание папок
    Path("data").mkdir(exist_ok=True)
    Path("results").mkdir(exist_ok=True)
    
    # Создание тестовых изображений
    print("1. Создание тестовых изображений...")
    simple_image = create_test_image()
    complex_image = create_complex_test_image()
    
    # Инициализация модели
    print("\n2. Инициализация модели InSPyReNet...")
    model = InSPyReNetModel(device='auto')
    
    # Информация о модели
    model_info = model.get_model_info()
    print(f"Информация о модели: {model_info}")
    
    # Тестирование производительности
    test_model_performance(model, simple_image)
    
    # Обработка простого изображения
    print("\n3. Обработка простого изображения...")
    simple_result = process_single_image_demo(model, simple_image, "results/simple")
    
    # Обработка сложного изображения
    print("\n4. Обработка сложного изображения...")
    complex_result = process_single_image_demo(model, complex_image, "results/complex")
    
    # Создание сравнения
    print("\n5. Создание сравнения результатов...")
    create_demo_comparison(simple_image, complex_image, model)
    
    print("\n=== Демонстрация завершена ===")
    print("Результаты сохранены в папке 'results/'")
    print("Для просмотра результатов откройте папку 'results/'")


def process_single_image_demo(model, image_path, output_dir):
    """
    Обработка одного изображения с демонстрацией
    
    Args:
        model: Модель InSPyReNet
        image_path: Путь к изображению
        output_dir: Папка для результатов
    """
    # Создание папки
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    # Загрузка изображения
    image = load_image(image_path)
    if image is None:
        return None
    
    # Получение маски
    print(f"  Получение маски для {Path(image_path).name}...")
    mask = model.predict(image, threshold=0.5)
    
    # Применение маски
    result = apply_mask(image, mask)
    
    # Создание наложения
    overlay = create_mask(image, mask, alpha=0.7, color=(0, 255, 0))
    
    # Сохранение результатов
    base_name = Path(image_path).stem
    
    save_image(result, f"{output_dir}/{base_name}_nobg.png")
    save_image(mask, f"{output_dir}/{base_name}_mask.png")
    save_image(overlay, f"{output_dir}/{base_name}_overlay.png")
    
    # Создание сравнения
    comparison = create_comparison(image, result, mask)
    save_image(comparison, f"{output_dir}/{base_name}_comparison.png")
    
    print(f"  Результаты сохранены в {output_dir}/")
    
    return result


def create_demo_comparison(image1_path, image2_path, model):
    """Создание демонстрационного сравнения"""
    # Загрузка изображений
    image1 = load_image(image1_path)
    image2 = load_image(image2_path)
    
    if image1 is None or image2 is None:
        return
    
    # Получение масок
    mask1 = model.predict(image1)
    mask2 = model.predict(image2)
    
    # Применение масок
    result1 = apply_mask(image1, mask1)
    result2 = apply_mask(image2, mask2)
    
    # Создание большого сравнения
    # Определение размеров
    width = max(image1.width, image2.width) * 2
    height = max(image1.height, image2.height) * 2
    
    # Создание холста
    comparison = Image.new('RGB', (width, height), (255, 255, 255))
    
    # Размещение изображений
    # Верхний ряд: оригиналы
    comparison.paste(image1, (0, 0))
    comparison.paste(image2, (image1.width, 0))
    
    # Нижний ряд: результаты
    comparison.paste(result1, (0, image1.height))
    comparison.paste(result2, (image1.width, image1.height))
    
    # Сохранение
    save_image(comparison, "results/demo_comparison.png")
    print("  Демонстрационное сравнение сохранено: results/demo_comparison.png")


if __name__ == "__main__":
    run_demo()
