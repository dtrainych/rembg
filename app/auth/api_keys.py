"""
Управление API ключами
"""
from typing import Dict, Optional
from datetime import datetime
from app.models.schemas import APIKey
from app.config import settings

class APIKeyManager:
    """Менеджер API ключей"""
    
    def __init__(self):
        self.keys: Dict[str, APIKey] = {}
        self.load_keys_from_env()
    
    def load_keys_from_env(self):
        """Загрузка ключей из переменных окружения"""
        for i, key in enumerate(settings.ALLOWED_API_KEYS):
            if key.strip():
                department = settings.API_DEPARTMENTS[i] if i < len(settings.API_DEPARTMENTS) else f"department_{i+1}"
                self.keys[key.strip()] = APIKey(
                    key=key.strip(),
                    department=department,
                    created_at=datetime.utcnow(),
                    is_active=True
                )
    
    def validate_key(self, key: str) -> Optional[APIKey]:
        """Простая валидация ключа"""
        api_key = self.keys.get(key)
        if api_key and api_key.is_active:
            return api_key
        return None
    
    def update_usage(self, key: str):
        """Обновление статистики использования"""
        if key in self.keys:
            self.keys[key].requests_count += 1
            self.keys[key].last_used = datetime.utcnow()
    
    def get_all_keys(self) -> Dict[str, APIKey]:
        """Получение всех ключей"""
        return self.keys

# Глобальный экземпляр менеджера
api_key_manager = APIKeyManager()
