"""
Конфигурация приложения
"""
import os
from typing import List

class Settings:
    """Настройки приложения"""
    
    # API настройки
    API_SECRET_KEY: str = os.getenv("API_SECRET_KEY", "your-secret-key-change-in-production")
    API_TITLE: str = "Creative Generator API"
    API_VERSION: str = "1.0.0"
    API_DESCRIPTION: str = "Микросервис для генерации креативных изображений"
    
    # Разрешенные API ключи
    ALLOWED_API_KEYS: List[str] = os.getenv("ALLOWED_API_KEYS", "marketing_key,design_key,sales_key").split(",")
    API_DEPARTMENTS: List[str] = os.getenv("API_DEPARTMENTS", "marketing,design,sales").split(",")
    
    # Ограничения файлов
    MAX_FILE_SIZE: int = int(os.getenv("MAX_FILE_SIZE", "10485760"))  # 10MB
    MIN_IMAGE_SIZE: int = int(os.getenv("MIN_IMAGE_SIZE", "500"))
    MAX_IMAGE_SIZE: int = int(os.getenv("MAX_IMAGE_SIZE", "4000"))
    
    # Очистка файлов
    CLEANUP_INTERVAL: int = int(os.getenv("CLEANUP_INTERVAL", "3600"))  # 1 час
    FILE_EXPIRY_HOURS: int = int(os.getenv("FILE_EXPIRY_HOURS", "6"))
    
    # Логирование
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    
    # Директории
    UPLOAD_DIR: str = "uploads"
    OUTPUT_DIR: str = "outputs"
    TEMP_DIR: str = "temp"

# Глобальный экземпляр настроек
settings = Settings()
