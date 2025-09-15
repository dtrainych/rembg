"""
Middleware для авторизации
"""
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.auth.api_keys import api_key_manager
from app.models.schemas import APIKey

# Настройка HTTP Bearer
security = HTTPBearer()

async def get_current_api_key(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> APIKey:
    """Получение текущего API ключа с валидацией"""
    api_key = api_key_manager.validate_key(credentials.credentials)
    if not api_key:
        raise HTTPException(
            status_code=401,
            detail="Invalid API key"
        )
    
    # Обновляем счетчик запросов и время последнего использования
    api_key_manager.update_usage(credentials.credentials)
    
    return api_key
