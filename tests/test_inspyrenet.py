"""
Тесты для InSPyReNet
"""

import unittest
import os
import sys
import numpy as np
import torch
from PIL import Image
from pathlib import Path
import tempfile
import shutil

# Добавляем путь к модулям проекта
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.inspyrenet_model import InSPyReNetModel
from src.utils import load_image, save_image, apply_mask, create_mask


class TestInSPyReNet(unittest.TestCase):
    """Тесты для InSPyReNet"""
    
    def setUp(self):
        """Настройка перед каждым тестом"""
        self.temp_dir = tempfile.mkdtemp()
        self.model = InSPyReNetModel(device='cpu', pretrained=True)
    
    def tearDown(self):
        """Очистка после каждого теста"""
        shutil.rmtree(self.temp_dir)
    
    def test_model_initialization(self):
        """Тест инициализации модели"""
        self.assertIsNotNone(self.model)
        self.assertIsNotNone(self.model.model)
        self.assertEqual(str(self.model.device), 'cpu')
    
    def test_model_info(self):
        """Тест получения информации о модели"""
        info = self.model.get_model_info()
        self.assertIsInstance(info, dict)
        self.assertIn('device', info)
        self.assertIn('model_type', info)
        self.assertIn('parameters', info)
    
    def test_preprocess_image(self):
        """Тест предобработки изображения"""
        # Создание тестового изображения
        image = Image.new('RGB', (100, 100), (255, 0, 0))
        
        # Предобработка
        tensor = self.model.preprocess_image(image)
        
        # Проверки
        self.assertIsInstance(tensor, torch.Tensor)
        self.assertEqual(tensor.shape, (1, 3, 512, 512))  # batch, channels, height, width
        self.assertTrue(torch.all(tensor >= 0) and torch.all(tensor <= 1))  # нормализация
    
    def test_postprocess_mask(self):
        """Тест постобработки маски"""
        # Создание тестовой маски
        mask_tensor = torch.rand(1, 1, 512, 512)
        original_size = (100, 100)
        
        # Постобработка
        mask = self.model.postprocess_mask(mask_tensor, original_size)
        
        # Проверки
        self.assertIsInstance(mask, np.ndarray)
        self.assertEqual(mask.shape, (100, 100))
        self.assertTrue(np.all(mask >= 0) and np.all(mask <= 255))
    
    def test_predict_single_image(self):
        """Тест предсказания для одного изображения"""
        # Создание тестового изображения
        image = Image.new('RGB', (100, 100), (255, 0, 0))
        
        # Предсказание
        mask = self.model.predict(image, threshold=0.5)
        
        # Проверки
        self.assertIsInstance(mask, np.ndarray)
        self.assertEqual(mask.shape, (100, 100))
        self.assertTrue(np.all(mask >= 0) and np.all(mask <= 255))
    
    def test_predict_batch(self):
        """Тест пакетного предсказания"""
        # Создание тестовых изображений
        images = [
            Image.new('RGB', (100, 100), (255, 0, 0)),
            Image.new('RGB', (100, 100), (0, 255, 0)),
            Image.new('RGB', (100, 100), (0, 0, 255))
        ]
        
        # Пакетное предсказание
        masks = self.model.predict_batch(images, threshold=0.5)
        
        # Проверки
        self.assertIsInstance(masks, list)
        self.assertEqual(len(masks), len(images))
        
        for mask in masks:
            self.assertIsInstance(mask, np.ndarray)
            self.assertEqual(mask.shape, (100, 100))
    
    def test_different_thresholds(self):
        """Тест различных порогов"""
        image = Image.new('RGB', (100, 100), (255, 0, 0))
        
        thresholds = [0.1, 0.5, 0.9]
        masks = []
        
        for threshold in thresholds:
            mask = self.model.predict(image, threshold=threshold)
            masks.append(mask)
        
        # Проверяем, что маски созданы
        self.assertEqual(len(masks), len(thresholds))
        for mask in masks:
            self.assertIsInstance(mask, np.ndarray)
            self.assertEqual(mask.shape, (100, 100))


class TestUtils(unittest.TestCase):
    """Тесты для утилит"""
    
    def setUp(self):
        """Настройка перед каждым тестом"""
        self.temp_dir = tempfile.mkdtemp()
    
    def tearDown(self):
        """Очистка после каждого теста"""
        shutil.rmtree(self.temp_dir)
    
    def test_load_image(self):
        """Тест загрузки изображения"""
        # Создание тестового изображения
        image = Image.new('RGB', (100, 100), (255, 0, 0))
        image_path = os.path.join(self.temp_dir, 'test.png')
        image.save(image_path)
        
        # Загрузка
        loaded_image = load_image(image_path)
        
        # Проверки
        self.assertIsNotNone(loaded_image)
        self.assertIsInstance(loaded_image, Image.Image)
        self.assertEqual(loaded_image.size, (100, 100))
    
    def test_load_nonexistent_image(self):
        """Тест загрузки несуществующего изображения"""
        loaded_image = load_image('nonexistent.png')
        self.assertIsNone(loaded_image)
    
    def test_save_image(self):
        """Тест сохранения изображения"""
        # Создание тестового изображения
        image = Image.new('RGB', (100, 100), (255, 0, 0))
        output_path = os.path.join(self.temp_dir, 'output.png')
        
        # Сохранение
        save_image(image, output_path)
        
        # Проверка
        self.assertTrue(os.path.exists(output_path))
        
        # Загрузка и проверка
        loaded_image = Image.open(output_path)
        self.assertEqual(loaded_image.size, (100, 100))
    
    def test_apply_mask(self):
        """Тест применения маски"""
        # Создание тестового изображения и маски
        image = Image.new('RGB', (100, 100), (255, 0, 0))
        mask = np.ones((100, 100), dtype=np.uint8) * 255
        
        # Применение маски
        result = apply_mask(image, mask)
        
        # Проверки
        self.assertIsInstance(result, Image.Image)
        self.assertEqual(result.size, (100, 100))
    
    def test_create_mask_overlay(self):
        """Тест создания наложения маски"""
        # Создание тестового изображения и маски
        image = Image.new('RGB', (100, 100), (255, 0, 0))
        mask = np.ones((100, 100), dtype=np.uint8) * 255
        
        # Создание наложения
        overlay = create_mask(image, mask, alpha=0.5, color=(0, 255, 0))
        
        # Проверки
        self.assertIsInstance(overlay, Image.Image)
        self.assertEqual(overlay.size, (100, 100))


class TestIntegration(unittest.TestCase):
    """Интеграционные тесты"""
    
    def setUp(self):
        """Настройка перед каждым тестом"""
        self.temp_dir = tempfile.mkdtemp()
        self.model = InSPyReNetModel(device='cpu', pretrained=True)
    
    def tearDown(self):
        """Очистка после каждого теста"""
        shutil.rmtree(self.temp_dir)
    
    def test_full_pipeline(self):
        """Тест полного пайплайна обработки"""
        # Создание тестового изображения
        image = Image.new('RGB', (100, 100), (255, 0, 0))
        image_path = os.path.join(self.temp_dir, 'input.png')
        image.save(image_path)
        
        # Загрузка изображения
        loaded_image = load_image(image_path)
        self.assertIsNotNone(loaded_image)
        
        # Получение маски
        mask = self.model.predict(loaded_image, threshold=0.5)
        self.assertIsNotNone(mask)
        
        # Применение маски
        result = apply_mask(loaded_image, mask)
        self.assertIsNotNone(result)
        
        # Сохранение результата
        output_path = os.path.join(self.temp_dir, 'output.png')
        save_image(result, output_path)
        self.assertTrue(os.path.exists(output_path))
    
    def test_different_image_formats(self):
        """Тест различных форматов изображений"""
        formats = ['PNG', 'JPEG', 'BMP']
        
        for format in formats:
            # Создание изображения
            image = Image.new('RGB', (50, 50), (255, 0, 0))
            image_path = os.path.join(self.temp_dir, f'test.{format.lower()}')
            image.save(image_path, format=format)
            
            # Загрузка
            loaded_image = load_image(image_path)
            self.assertIsNotNone(loaded_image)
            
            # Обработка
            mask = self.model.predict(loaded_image)
            self.assertIsNotNone(mask)
            
            # Применение маски
            result = apply_mask(loaded_image, mask)
            self.assertIsNotNone(result)


def run_tests():
    """Запуск всех тестов"""
    # Создание тестового набора
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Добавление тестов
    suite.addTests(loader.loadTestsFromTestCase(TestInSPyReNet))
    suite.addTests(loader.loadTestsFromTestCase(TestUtils))
    suite.addTests(loader.loadTestsFromTestCase(TestIntegration))
    
    # Запуск тестов
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result.wasSuccessful()


if __name__ == '__main__':
    success = run_tests()
    sys.exit(0 if success else 1)
