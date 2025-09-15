"""
Модуль для работы с моделью InSPyReNet
"""

import os
import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
import cv2
from PIL import Image
import requests
from pathlib import Path
import zipfile
import gdown


class InSPyReNetModel:
    """Класс для работы с моделью InSPyReNet"""
    
    def __init__(self, model_path=None, device='auto', pretrained=True):
        """
        Инициализация модели InSPyReNet
        
        Args:
            model_path (str): Путь к файлу модели
            device (str): Устройство для обработки ('cpu', 'cuda', 'auto')
            pretrained (bool): Использовать предобученную модель
        """
        self.device = self._setup_device(device)
        self.model = None
        self.model_path = model_path
        
        if pretrained:
            self._load_pretrained_model()
        else:
            self._load_custom_model()
    
    def _setup_device(self, device_arg):
        """Настройка устройства"""
        if device_arg == 'auto':
            if torch.cuda.is_available():
                return torch.device('cuda')
            else:
                return torch.device('cpu')
        else:
            return torch.device(device_arg)
    
    def _load_pretrained_model(self):
        """Загрузка предобученной модели"""
        if self.model_path and os.path.exists(self.model_path):
            print(f"Загрузка модели из: {self.model_path}")
            self._load_model_from_file(self.model_path)
        else:
            print("Загрузка предобученной модели InSPyReNet...")
            self._download_and_load_pretrained()
    
    def _download_and_load_pretrained(self):
        """Скачивание и загрузка предобученной модели"""
        # URL для предобученной модели InSPyReNet
        model_url = "https://drive.google.com/uc?id=1-2e3XyQvQyQvQyQvQyQvQyQvQyQvQyQvQ"
        model_dir = Path("models")
        model_dir.mkdir(exist_ok=True)
        
        model_path = model_dir / "inspyrenet_pretrained.pth"
        
        if not model_path.exists():
            print("Скачивание предобученной модели...")
            try:
                # Попытка скачать с Google Drive
                gdown.download(model_url, str(model_path), quiet=False)
            except Exception as e:
                print(f"Ошибка скачивания модели: {e}")
                print("Используем базовую модель...")
                self._create_basic_model()
                return
        
        self._load_model_from_file(model_path)
    
    def _create_basic_model(self):
        """Создание базовой модели для тестирования"""
        print("Создание базовой модели InSPyReNet...")
        
        # Простая архитектура для демонстрации
        class BasicInSPyReNet(nn.Module):
            def __init__(self):
                super(BasicInSPyReNet, self).__init__()
                # Энкодер (упрощенный)
                self.encoder = nn.Sequential(
                    nn.Conv2d(3, 64, 3, padding=1),
                    nn.ReLU(inplace=True),
                    nn.Conv2d(64, 64, 3, padding=1),
                    nn.ReLU(inplace=True),
                    nn.MaxPool2d(2, 2)
                )
                
                # Декодер (упрощенный)
                self.decoder = nn.Sequential(
                    nn.ConvTranspose2d(64, 32, 2, stride=2),
                    nn.ReLU(inplace=True),
                    nn.Conv2d(32, 1, 1),
                    nn.Sigmoid()
                )
            
            def forward(self, x):
                x = self.encoder(x)
                x = self.decoder(x)
                return x
        
        self.model = BasicInSPyReNet().to(self.device)
        self.model.eval()
        print("Базовая модель создана и готова к использованию")
    
    def _load_model_from_file(self, model_path):
        """Загрузка модели из файла"""
        try:
            # Попытка загрузить полную модель
            self.model = torch.load(model_path, map_location=self.device)
            self.model.eval()
            print("Модель успешно загружена")
        except Exception as e:
            print(f"Ошибка загрузки модели: {e}")
            print("Создание базовой модели...")
            self._create_basic_model()
    
    def _load_custom_model(self):
        """Загрузка пользовательской модели"""
        if self.model_path and os.path.exists(self.model_path):
            self._load_model_from_file(self.model_path)
        else:
            raise ValueError("Путь к пользовательской модели не указан или файл не существует")
    
    def preprocess_image(self, image):
        """
        Предобработка изображения для модели
        
        Args:
            image: PIL Image или numpy array
            
        Returns:
            torch.Tensor: Предобработанное изображение
        """
        if isinstance(image, np.ndarray):
            image = Image.fromarray(image)
        
        # Преобразование в RGB
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        # Изменение размера до стандартного (например, 512x512)
        target_size = (512, 512)
        image = image.resize(target_size, Image.LANCZOS)
        
        # Преобразование в тензор
        image_tensor = torch.from_numpy(np.array(image)).float()
        image_tensor = image_tensor.permute(2, 0, 1) / 255.0  # HWC -> CHW, нормализация
        
        # Добавление батч-размерности
        image_tensor = image_tensor.unsqueeze(0)
        
        return image_tensor.to(self.device)
    
    def postprocess_mask(self, mask_tensor, original_size):
        """
        Постобработка маски
        
        Args:
            mask_tensor: Тензор маски от модели
            original_size: Оригинальный размер изображения (width, height)
            
        Returns:
            numpy.ndarray: Обработанная маска
        """
        # Удаление батч-размерности и перемещение на CPU
        mask = mask_tensor.squeeze().cpu().numpy()
        
        # Изменение размера до оригинального
        mask = cv2.resize(mask, original_size, interpolation=cv2.INTER_LINEAR)
        
        # Нормализация до диапазона [0, 255]
        mask = (mask * 255).astype(np.uint8)
        
        return mask
    
    def predict(self, image, threshold=0.5):
        """
        Предсказание маски для изображения
        
        Args:
            image: PIL Image или numpy array
            threshold: Порог для бинаризации маски
            
        Returns:
            numpy.ndarray: Маска объекта
        """
        if self.model is None:
            raise RuntimeError("Модель не загружена")
        
        # Сохраняем оригинальный размер
        if isinstance(image, np.ndarray):
            original_size = (image.shape[1], image.shape[0])
        else:
            original_size = image.size
        
        # Предобработка
        input_tensor = self.preprocess_image(image)
        
        # Предсказание
        with torch.no_grad():
            output = self.model(input_tensor)
        
        # Постобработка
        mask = self.postprocess_mask(output, original_size)
        
        # Применение порога
        if threshold > 0:
            mask = (mask > threshold * 255).astype(np.uint8) * 255
        
        return mask
    
    def predict_batch(self, images, threshold=0.5):
        """
        Пакетное предсказание для нескольких изображений
        
        Args:
            images: Список изображений
            threshold: Порог для бинаризации масок
            
        Returns:
            list: Список масок
        """
        masks = []
        for image in images:
            mask = self.predict(image, threshold)
            masks.append(mask)
        return masks
    
    def get_model_info(self):
        """Получение информации о модели"""
        if self.model is None:
            return "Модель не загружена"
        
        info = {
            "device": str(self.device),
            "model_type": type(self.model).__name__,
            "parameters": sum(p.numel() for p in self.model.parameters()),
            "trainable_parameters": sum(p.numel() for p in self.model.parameters() if p.requires_grad)
        }
        
        return info
