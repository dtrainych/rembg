"""
Эндпоинты авторизации
"""
from fastapi import APIRouter, Depends
from app.auth.middleware import get_current_api_key
from app.auth.api_keys import api_key_manager
from app.models.schemas import APIKey, APIKeyResponse

router = APIRouter(prefix="/auth", tags=["auth"])

@router.get("/keys", response_model=list[APIKeyResponse])
async def get_api_keys(
    current_api_key: APIKey = Depends(get_current_api_key)
):
    """Получение списка активных API ключей"""
    keys = api_key_manager.get_all_keys()
    return [
        APIKeyResponse(
            key=key.key,
            department=key.department,
            created_at=key.created_at,
            requests_count=key.requests_count,
            is_active=key.is_active
        )
        for key in keys.values()
    ]

@router.get("/me")
async def get_current_key_info(
    current_api_key: APIKey = Depends(get_current_api_key)
):
    """Информация о текущем API ключе"""
    return {
        "department": current_api_key.department,
        "requests_count": current_api_key.requests_count,
        "last_used": current_api_key.last_used,
        "is_active": current_api_key.is_active
    }
