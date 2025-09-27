"""
Конфигурация приложения
"""
import os
from typing import List

class Settings:
    """Настройки приложения"""
    
    # API настройки
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "7000"))
    
    # Базовый URL для API
    BASE_URL: str = os.getenv("BASE_URL", "https://rembg.molinos.dev")
    
    # API ключи
    API_KEYS: List[str] = os.getenv("API_KEYS", "test-key-123,prod-key-456").split(",")
    
    # Пути к файлам
    RESULTS_DIR: str = "results"
    IMAGES_DIR: str = "images"
    AI_MODELS_DIR: str = "ai_models"
    
    # Настройки обработки изображений
    MAX_IMAGE_SIZE: int = 10 * 1024 * 1024  # 10MB
    ALLOWED_IMAGE_FORMATS: List[str] = ["jpg", "jpeg", "png", "webp", "gif", "bmp"]
    
    # Настройки логов
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    
    @classmethod
    def get_download_url(cls, filename: str) -> str:
        """Получить URL для скачивания файла"""
        return f"{cls.BASE_URL}/download/{filename}"
    
    @classmethod
    def get_valid_api_keys(cls) -> set:
        """Получить валидные API ключи"""
        return set(cls.API_KEYS)

# Создаем экземпляр настроек
settings = Settings()
