"""
Утилиты для работы с изображениями
"""

import os
import cv2
import numpy as np
from PIL import Image, ImageDraw
from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.patches as patches


def load_image(image_path):
    """
    Загрузка изображения из файла
    
    Args:
        image_path: Путь к файлу изображения
        
    Returns:
        PIL.Image: Загруженное изображение или None при ошибке
    """
    try:
        if isinstance(image_path, str):
            image_path = Path(image_path)
        
        if not image_path.exists():
            print(f"Файл не найден: {image_path}")
            return None
        
        # Загрузка с помощью PIL
        image = Image.open(image_path)
        
        # Конвертация в RGB если необходимо
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        return image
        
    except Exception as e:
        print(f"Ошибка загрузки изображения {image_path}: {e}")
        return None


def save_image(image, output_path, quality=95):
    """
    Сохранение изображения в файл
    
    Args:
        image: PIL.Image или numpy.ndarray
        output_path: Путь для сохранения
        quality: Качество сохранения (для JPEG)
    """
    try:
        if isinstance(output_path, str):
            output_path = Path(output_path)
        
        # Создание директории если не существует
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Конвертация numpy array в PIL Image если необходимо
        if isinstance(image, np.ndarray):
            if image.dtype != np.uint8:
                image = (image * 255).astype(np.uint8)
            image = Image.fromarray(image)
        
        # Определение формата по расширению
        format_map = {
            '.png': 'PNG',
            '.jpg': 'JPEG',
            '.jpeg': 'JPEG',
            '.webp': 'WEBP',
            '.bmp': 'BMP',
            '.tiff': 'TIFF'
        }
        
        file_format = format_map.get(output_path.suffix.lower(), 'PNG')
        
        # Сохранение
        if file_format == 'JPEG':
            image.save(output_path, format=file_format, quality=quality, optimize=True)
        else:
            image.save(output_path, format=file_format, optimize=True)
        
        print(f"Изображение сохранено: {output_path}")
        
    except Exception as e:
        print(f"Ошибка сохранения изображения {output_path}: {e}")


def apply_mask(image, mask, background_color=(255, 255, 255), transparent_background=False):
    """
    Применение маски к изображению для удаления фона
    
    Args:
        image: PIL.Image или numpy.ndarray
        mask: numpy.ndarray - маска (0-255)
        background_color: Цвет фона (R, G, B)
        transparent_background: Создавать прозрачный фон
        
    Returns:
        PIL.Image: Изображение с примененной маской
    """
    # Конвертация в numpy array
    if isinstance(image, Image.Image):
        image_array = np.array(image)
    else:
        image_array = image.copy()
    
    # Нормализация маски
    if mask.max() > 1:
        mask_normalized = mask.astype(np.float32) / 255.0
    else:
        mask_normalized = mask.astype(np.float32)
    
    # Если маска полностью белая, создаем простую маску по краям
    if mask_normalized.max() == 1.0 and mask_normalized.min() == 1.0:
        print("Предупреждение: Маска полностью белая, создаем простую маску...")
        # Создаем простую маску, исключающую края
        h, w = mask_normalized.shape[:2]
        margin = min(h, w) // 10  # 10% от размера
        mask_normalized = np.zeros_like(mask_normalized)
        mask_normalized[margin:h-margin, margin:w-margin] = 1.0
    
    if transparent_background:
        # Создание RGBA изображения
        rgba = np.zeros((image_array.shape[0], image_array.shape[1], 4), dtype=np.uint8)
        
        # Копируем RGB каналы
        rgba[:, :, :3] = image_array
        
        # Применяем маску к альфа-каналу
        if len(mask_normalized.shape) == 2:
            rgba[:, :, 3] = (mask_normalized * 255).astype(np.uint8)
        else:
            rgba[:, :, 3] = (mask_normalized[:, :, 0] * 255).astype(np.uint8)
        
        # КРИТИЧНО: Обнуляем RGB каналы в прозрачных областях
        transparent_mask = mask_normalized == 0
        if len(transparent_mask.shape) == 2:
            rgba[transparent_mask, 0] = 0  # R
            rgba[transparent_mask, 1] = 0  # G
            rgba[transparent_mask, 2] = 0  # B
        
        return Image.fromarray(rgba, 'RGBA')
    else:
        # Создание маски для RGB
        if len(mask_normalized.shape) == 2:
            mask_normalized = np.stack([mask_normalized] * 3, axis=-1)
        
        # Применение маски
        result = image_array * mask_normalized
        
        # Добавление фона
        background = np.array(background_color, dtype=np.uint8)
        background_mask = 1.0 - mask_normalized
        result = result + (background * background_mask).astype(np.uint8)
        
        return Image.fromarray(result.astype(np.uint8))


def create_mask(image, mask, alpha=0.7, color=(0, 255, 0)):
    """
    Создание наложения маски на изображение
    
    Args:
        image: PIL.Image или numpy.ndarray
        mask: numpy.ndarray - маска
        alpha: Прозрачность наложения (0.0-1.0)
        color: Цвет наложения (R, G, B)
        
    Returns:
        PIL.Image: Изображение с наложенной маской
    """
    # Конвертация в numpy array
    if isinstance(image, Image.Image):
        image_array = np.array(image)
    else:
        image_array = image.copy()
    
    # Нормализация маски
    if mask.max() > 1:
        mask_normalized = mask.astype(np.float32) / 255.0
    else:
        mask_normalized = mask.astype(np.float32)
    
    # Создание цветного наложения
    overlay = np.zeros_like(image_array)
    overlay[:, :, 0] = color[0]  # R
    overlay[:, :, 1] = color[1]  # G
    overlay[:, :, 2] = color[2]  # B
    
    # Применение наложения
    # Убеждаемся, что маска имеет правильную форму для broadcasting
    if len(mask_normalized.shape) == 2:
        mask_normalized = np.stack([mask_normalized] * 3, axis=-1)
    
    result = image_array * (1 - alpha * mask_normalized) + overlay * alpha * mask_normalized
    
    return Image.fromarray(result.astype(np.uint8))


def resize_image(image, target_size, keep_aspect_ratio=True):
    """
    Изменение размера изображения
    
    Args:
        image: PIL.Image или numpy.ndarray
        target_size: (width, height) или максимальный размер
        keep_aspect_ratio: Сохранять пропорции
        
    Returns:
        PIL.Image: Измененное изображение
    """
    if isinstance(image, np.ndarray):
        image = Image.fromarray(image)
    
    if keep_aspect_ratio:
        # Сохранение пропорций
        image.thumbnail(target_size, Image.LANCZOS)
    else:
        # Изменение до точного размера
        image = image.resize(target_size, Image.LANCZOS)
    
    return image


def create_comparison(original, result, mask=None, save_path=None):
    """
    Создание сравнения оригинального изображения и результата
    
    Args:
        original: Оригинальное изображение
        result: Результат обработки
        mask: Маска (опционально)
        save_path: Путь для сохранения (опционально)
        
    Returns:
        PIL.Image: Изображение сравнения
    """
    # Конвертация в PIL Image
    if isinstance(original, np.ndarray):
        original = Image.fromarray(original)
    if isinstance(result, np.ndarray):
        result = Image.fromarray(result)
    if mask is not None and isinstance(mask, np.ndarray):
        mask = Image.fromarray(mask)
    
    # Определение размера
    width = max(original.width, result.width)
    height = original.height + result.height
    
    if mask is not None:
        height += mask.height
        width = max(width, mask.width)
    
    # Создание холста
    comparison = Image.new('RGB', (width, height), (255, 255, 255))
    
    # Размещение изображений
    y_offset = 0
    
    # Оригинал
    comparison.paste(original, (0, y_offset))
    y_offset += original.height
    
    # Результат
    comparison.paste(result, (0, y_offset))
    y_offset += result.height
    
    # Маска (если есть)
    if mask is not None:
        comparison.paste(mask, (0, y_offset))
    
    # Сохранение если указан путь
    if save_path:
        save_image(comparison, save_path)
    
    return comparison


def calculate_metrics(original, result, mask):
    """
    Вычисление метрик качества сегментации
    
    Args:
        original: Оригинальное изображение
        result: Результат обработки
        mask: Маска
        
    Returns:
        dict: Словарь с метриками
    """
    # Конвертация в numpy array
    if isinstance(original, Image.Image):
        original_array = np.array(original)
    else:
        original_array = original
    
    if isinstance(result, Image.Image):
        result_array = np.array(result)
    else:
        result_array = result
    
    if isinstance(mask, Image.Image):
        mask_array = np.array(mask)
    else:
        mask_array = mask
    
    # Нормализация маски
    if mask_array.max() > 1:
        mask_normalized = mask_array.astype(np.float32) / 255.0
    else:
        mask_normalized = mask_array.astype(np.float32)
    
    # Базовые метрики
    metrics = {
        'mask_area': np.sum(mask_normalized > 0.5),
        'total_pixels': mask_normalized.size,
        'mask_ratio': np.sum(mask_normalized > 0.5) / mask_normalized.size,
        'mask_mean': np.mean(mask_normalized),
        'mask_std': np.std(mask_normalized)
    }
    
    return metrics


def visualize_results(image_paths, results_path, model):
    """
    Визуализация результатов обработки
    
    Args:
        image_paths: Список путей к изображениям
        results_path: Путь к результатам
        model: Модель InSPyReNet
    """
    fig, axes = plt.subplots(len(image_paths), 3, figsize=(15, 5 * len(image_paths)))
    
    if len(image_paths) == 1:
        axes = axes.reshape(1, -1)
    
    for i, image_path in enumerate(image_paths):
        # Загрузка изображения
        image = load_image(image_path)
        if image is None:
            continue
        
        # Получение маски
        mask = model.predict(image)
        
        # Применение маски
        result = apply_mask(image, mask)
        
        # Отображение
        axes[i, 0].imshow(image)
        axes[i, 0].set_title('Оригинал')
        axes[i, 0].axis('off')
        
        axes[i, 1].imshow(mask, cmap='gray')
        axes[i, 1].set_title('Маска')
        axes[i, 1].axis('off')
        
        axes[i, 2].imshow(result)
        axes[i, 2].set_title('Результат')
        axes[i, 2].axis('off')
    
    plt.tight_layout()
    plt.savefig(Path(results_path) / 'visualization.png', dpi=300, bbox_inches='tight')
    plt.show()


def remove_background_with_transparency(image, mask):
    """
    Удаление фона с созданием прозрачности
    
    Args:
        image: PIL.Image - исходное изображение
        mask: numpy.ndarray - маска (0-255)
        
    Returns:
        PIL.Image: Изображение с прозрачным фоном
    """
    # Конвертация в numpy array
    image_array = np.array(image)
    
    # Нормализация маски
    if mask.max() > 1:
        mask_normalized = mask.astype(np.float32) / 255.0
    else:
        mask_normalized = mask.astype(np.float32)
    
    # Если маска полностью белая или черная, создаем умную маску
    if mask_normalized.max() == mask_normalized.min():
        print("Создаем умную маску на основе содержимого изображения...")
        mask_normalized = create_smart_mask(image_array)
    
    # Создание RGBA изображения
    rgba = np.zeros((image_array.shape[0], image_array.shape[1], 4), dtype=np.uint8)
    
    # Копируем RGB каналы
    rgba[:, :, :3] = image_array
    
    # Применяем маску к альфа-каналу
    if len(mask_normalized.shape) == 2:
        rgba[:, :, 3] = (mask_normalized * 255).astype(np.uint8)
    else:
        rgba[:, :, 3] = (mask_normalized[:, :, 0] * 255).astype(np.uint8)
    
    # ОБЯЗАТЕЛЬНО: Обнуляем RGB в прозрачных областях
    # Создаем маску прозрачности на основе альфа-канала
    alpha_mask = rgba[:, :, 3] < 255
    rgba[alpha_mask, 0] = 0  # R
    rgba[alpha_mask, 1] = 0  # G
    rgba[alpha_mask, 2] = 0  # B
    
    return Image.fromarray(rgba, 'RGBA')


def create_smart_mask(image_array):
    """
    Создание умной маски на основе содержимого изображения
    
    Args:
        image_array: numpy.ndarray - изображение
        
    Returns:
        numpy.ndarray: маска (0-1)
    """
    h, w = image_array.shape[:2]
    
    # Создаем очень простую маску - сохраняем почти всю картинку
    # Только небольшая рамка по краям (2% от размера)
    margin = min(h, w) // 50  # 2% от размера
    
    mask = np.ones((h, w), dtype=np.float32)
    
    # Создаем градиентную рамку по краям
    for i in range(margin):
        # Верхний и нижний края
        alpha = i / margin
        mask[i, :] = alpha
        mask[h-1-i, :] = alpha
        
        # Левый и правый края
        mask[:, i] = alpha
        mask[:, w-1-i] = alpha
    
    # Применяем легкое сглаживание
    from scipy import ndimage
    mask = ndimage.gaussian_filter(mask, sigma=2)
    
    return mask.astype(np.float32)


def batch_process(image_paths, output_dir, model, threshold=0.5, save_mask=False):
    """
    Пакетная обработка изображений
    
    Args:
        image_paths: Список путей к изображениям
        output_dir: Папка для результатов
        model: Модель InSPyReNet
        threshold: Порог для маски
        save_mask: Сохранять маски отдельно
        
    Returns:
        list: Список путей к результатам
    """
    results = []
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    for image_path in image_paths:
        try:
            # Загрузка изображения
            image = load_image(image_path)
            if image is None:
                continue
            
            # Получение маски
            mask = model.predict(image, threshold=threshold)
            
            # Применение маски
            result = apply_mask(image, mask)
            
            # Сохранение результата
            output_path = output_dir / f"{Path(image_path).stem}_nobg.png"
            save_image(result, output_path)
            results.append(output_path)
            
            # Сохранение маски если нужно
            if save_mask:
                mask_path = output_dir / f"{Path(image_path).stem}_mask.png"
                save_image(mask, mask_path)
            
        except Exception as e:
            print(f"Ошибка обработки {image_path}: {e}")
    
    return results
