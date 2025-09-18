#!/usr/bin/env python3
"""
Тестирование конфигурируемых параметров API
"""

import requests
import json
import time
import os

# Базовый URL API
BASE_URL = "http://localhost:8000"
API_KEY = "test-key-123"

# URL для тестовых изображений
PRODUCT_URL = "http://localhost:8080/image.jpeg"
LOGO_URL = "http://localhost:8080/logo.png"

def test_api_health():
    """Проверка здоровья API"""
    print("🔍 Проверка здоровья API...")
    try:
        response = requests.get(f"{BASE_URL}/health")
        if response.status_code == 200:
            print("✅ API работает")
            return True
        else:
            print(f"❌ API недоступен: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Ошибка подключения к API: {e}")
        return False

def test_default_configuration():
    """Тест с дефолтной конфигурацией"""
    print("\n🎨 Тест 1: Дефолтная конфигурация")
    
    payload = {
        "product_image_url": PRODUCT_URL,
        "logo_image_url": LOGO_URL
    }
    
    headers = {"X-API-Key": API_KEY}
    
    try:
        response = requests.post(f"{BASE_URL}/generate-creative", 
                               json=payload, 
                               headers=headers)
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Дефолтная конфигурация работает")
            print(f"   Файл: {result['output_file']}")
            return True
        else:
            print(f"❌ Ошибка: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        print(f"❌ Ошибка запроса: {e}")
        return False

def test_small_canvas():
    """Тест с маленьким канвасом"""
    print("\n🎨 Тест 2: Маленький канвас (400x400)")
    
    config = {
        "canvas_size": {
            "width": 400,
            "height": 400
        },
        "brand_stripes": {
            "color": "#FF0000",
            "height_percent": 15,
            "positions": ["top"]
        },
        "logo": {
            "position": "top_right",
            "size_percent": 25,
            "margin_x": 10,
            "margin_y": 10
        }
    }
    
    payload = {
        "product_image_url": PRODUCT_URL,
        "logo_image_url": LOGO_URL,
        "config": config
    }
    
    headers = {"X-API-Key": API_KEY}
    
    try:
        response = requests.post(f"{BASE_URL}/generate-creative", 
                               json=payload, 
                               headers=headers)
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Маленький канвас работает")
            print(f"   Файл: {result['output_file']}")
            return True
        else:
            print(f"❌ Ошибка: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        print(f"❌ Ошибка запроса: {e}")
        return False

def test_large_canvas():
    """Тест с большим канвасом"""
    print("\n🎨 Тест 3: Большой канвас (800x600)")
    
    config = {
        "canvas_size": {
            "width": 800,
            "height": 600
        },
        "brand_stripes": {
            "color": "#0000FF",
            "height_percent": 8,
            "positions": ["top", "bottom"]
        },
        "logo": {
            "position": "center",
            "size_percent": 20,
            "margin_x": 0,
            "margin_y": 20
        },
        "product": {
            "height_percent": 70,
            "alignment": "right",
            "background_removal": True,
            "padding_top": 20,
            "padding_bottom": 20
        }
    }
    
    payload = {
        "product_image_url": PRODUCT_URL,
        "logo_image_url": LOGO_URL,
        "config": config
    }
    
    headers = {"X-API-Key": API_KEY}
    
    try:
        response = requests.post(f"{BASE_URL}/generate-creative", 
                               json=payload, 
                               headers=headers)
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Большой канвас работает")
            print(f"   Файл: {result['output_file']}")
            return True
        else:
            print(f"❌ Ошибка: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        print(f"❌ Ошибка запроса: {e}")
        return False

def test_custom_text():
    """Тест с кастомным текстом"""
    print("\n🎨 Тест 4: Кастомный текст и стили")
    
    config = {
        "canvas_size": {
            "width": 600,
            "height": 600
        },
        "product_name": {
            "text": "Тестовый товар с очень длинным названием для проверки переноса строк",
            "font_size": 28,
            "color": "#FF6600",
            "bold": True,
            "alignment": "center",
            "max_lines": 3,
            "min_font_size": 18,
            "truncate_policy": "reduce_then_truncate",
            "margin_top": 15
        },
        "price": {
            "text": "1299",
            "font_size": 56,
            "color": "#00AA00",
            "bold": True,
            "alignment": "center",
            "currency_format": "RUB",
            "margin_top": 25,
            "capsule": {
                "enabled": True,
                "color": "#FF0000",
                "thickness": 8,
                "blur": 3
            }
        }
    }
    
    payload = {
        "product_image_url": PRODUCT_URL,
        "logo_image_url": LOGO_URL,
        "config": config
    }
    
    headers = {"X-API-Key": API_KEY}
    
    try:
        response = requests.post(f"{BASE_URL}/generate-creative", 
                               json=payload, 
                               headers=headers)
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Кастомный текст работает")
            print(f"   Файл: {result['output_file']}")
            return True
        else:
            print(f"❌ Ошибка: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        print(f"❌ Ошибка запроса: {e}")
        return False

def test_validation():
    """Тест валидации параметров"""
    print("\n🎨 Тест 5: Валидация параметров")
    
    # Тест с невалидными размерами
    config = {
        "canvas_size": {
            "width": 50,  # Слишком маленький
            "height": 50
        }
    }
    
    payload = {
        "product_image_url": PRODUCT_URL,
        "logo_image_url": LOGO_URL,
        "config": config
    }
    
    headers = {"X-API-Key": API_KEY}
    
    try:
        response = requests.post(f"{BASE_URL}/generate-creative", 
                               json=payload, 
                               headers=headers)
        
        if response.status_code == 422:  # Validation Error
            print(f"✅ Валидация работает - отклонен невалидный размер")
            return True
        else:
            print(f"❌ Валидация не сработала: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Ошибка запроса: {e}")
        return False

def main():
    """Основная функция тестирования"""
    print("🚀 Тестирование конфигурируемых параметров API")
    print("=" * 50)
    
    # Проверяем здоровье API
    if not test_api_health():
        print("❌ API недоступен, завершаем тестирование")
        return
    
    # Запускаем HTTP сервер для изображений
    print("\n📁 Запуск HTTP сервера для изображений...")
    os.system("python3 -m http.server 8080 --directory images &")
    time.sleep(2)
    
    # Запускаем тесты
    tests = [
        test_default_configuration,
        test_small_canvas,
        test_large_canvas,
        test_custom_text,
        test_validation
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
        time.sleep(1)  # Пауза между тестами
    
    print(f"\n📊 Результаты тестирования:")
    print(f"✅ Пройдено: {passed}/{total}")
    print(f"❌ Провалено: {total - passed}/{total}")
    
    if passed == total:
        print("🎉 Все тесты пройдены успешно!")
    else:
        print("⚠️ Некоторые тесты провалились")

if __name__ == "__main__":
    main()
