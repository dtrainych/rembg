#!/usr/bin/env python3
"""
Основной скрипт для тестирования InSPyReNet
Автоматическое удаление фона с изображений товаров
"""

import os
import sys
import argparse
import cv2
import numpy as np
from PIL import Image
import torch
import torch.nn.functional as F
from pathlib import Path
import time
from tqdm import tqdm

# Добавляем путь к модулям проекта
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.inspyrenet_model import InSPyReNetModel
from src.utils import load_image, save_image, create_mask, apply_mask


def parse_args():
    """Парсинг аргументов командной строки"""
    parser = argparse.ArgumentParser(description='Тестирование InSPyReNet для вырезки товаров')
    parser.add_argument('--input', '-i', type=str, default='data/', 
                       help='Путь к входному изображению или папке с изображениями')
    parser.add_argument('--output', '-o', type=str, default='results/',
                       help='Путь для сохранения результатов')
    parser.add_argument('--model', '-m', type=str, default='models/inspyrenet.pth',
                       help='Путь к модели InSPyReNet')
    parser.add_argument('--device', '-d', type=str, default='auto',
                       help='Устройство для обработки (cpu, cuda, auto)')
    parser.add_argument('--threshold', '-t', type=float, default=0.5,
                       help='Порог для создания маски (0.0-1.0)')
    parser.add_argument('--format', '-f', type=str, default='png',
                       help='Формат сохранения (png, jpg, webp)')
    parser.add_argument('--batch-size', '-b', type=int, default=1,
                       help='Размер батча для обработки')
    parser.add_argument('--save-mask', action='store_true',
                       help='Сохранять маску отдельно')
    parser.add_argument('--save-overlay', action='store_true',
                       help='Сохранять наложение маски на оригинал')
    
    return parser.parse_args()


def setup_device(device_arg):
    """Настройка устройства для обработки"""
    if device_arg == 'auto':
        if torch.cuda.is_available():
            return torch.device('cuda')
        else:
            return torch.device('cpu')
    else:
        return torch.device(device_arg)


def process_single_image(model, image_path, output_path, args):
    """Обработка одного изображения"""
    try:
        # Загрузка изображения
        image = load_image(image_path)
        if image is None:
            print(f"Ошибка загрузки изображения: {image_path}")
            return False
        
        # Получение предсказания маски
        mask = model.predict(image, threshold=args.threshold)
        
        # Применение маски к изображению
        result = apply_mask(image, mask)
        
        # Сохранение результата
        output_file = output_path / f"{Path(image_path).stem}_nobg.{args.format}"
        save_image(result, output_file)
        
        # Дополнительные сохранения
        if args.save_mask:
            mask_file = output_path / f"{Path(image_path).stem}_mask.{args.format}"
            save_image(mask, mask_file)
        
        if args.save_overlay:
            overlay = create_mask(image, mask, alpha=0.7)
            overlay_file = output_path / f"{Path(image_path).stem}_overlay.{args.format}"
            save_image(overlay, overlay_file)
        
        return True
        
    except Exception as e:
        print(f"Ошибка обработки {image_path}: {str(e)}")
        return False


def main():
    """Основная функция"""
    args = parse_args()
    
    # Настройка устройства
    device = setup_device(args.device)
    print(f"Используется устройство: {device}")
    
    # Создание папок для результатов
    output_path = Path(args.output)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Инициализация модели
    print("Загрузка модели InSPyReNet...")
    model = InSPyReNetModel(
        model_path=args.model,
        device=device
    )
    
    # Определение входных файлов
    input_path = Path(args.input)
    if input_path.is_file():
        # Обработка одного файла
        image_files = [input_path]
    elif input_path.is_dir():
        # Обработка всех изображений в папке
        image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.webp'}
        image_files = [
            f for f in input_path.iterdir() 
            if f.is_file() and f.suffix.lower() in image_extensions
        ]
    else:
        print(f"Ошибка: {input_path} не является файлом или папкой")
        return
    
    if not image_files:
        print("Не найдено изображений для обработки")
        return
    
    print(f"Найдено {len(image_files)} изображений для обработки")
    
    # Обработка изображений
    successful = 0
    start_time = time.time()
    
    for image_file in tqdm(image_files, desc="Обработка изображений"):
        if process_single_image(model, image_file, output_path, args):
            successful += 1
    
    end_time = time.time()
    
    # Вывод статистики
    print(f"\nОбработка завершена!")
    print(f"Успешно обработано: {successful}/{len(image_files)}")
    print(f"Время обработки: {end_time - start_time:.2f} секунд")
    print(f"Среднее время на изображение: {(end_time - start_time) / len(image_files):.2f} секунд")
    print(f"Результаты сохранены в: {output_path}")


if __name__ == "__main__":
    main()
