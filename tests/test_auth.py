"""
Тесты системы авторизации
"""
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.auth.api_keys import api_key_manager

client = TestClient(app)

def test_root_endpoint():
    """Тест корневого эндпоинта"""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "Creative Generator API"
    assert "version" in data

def test_health_check():
    """Тест проверки здоровья"""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"

def test_auth_without_key():
    """Тест доступа без API ключа"""
    response = client.get("/api/v1/auth/keys")
    assert response.status_code == 401

def test_auth_with_invalid_key():
    """Тест доступа с неверным API ключом"""
    headers = {"Authorization": "Bearer invalid_key"}
    response = client.get("/api/v1/auth/keys", headers=headers)
    assert response.status_code == 401

def test_auth_with_valid_key():
    """Тест доступа с валидным API ключом"""
    # Получаем первый валидный ключ
    keys = api_key_manager.get_all_keys()
    valid_key = list(keys.keys())[0]
    
    headers = {"Authorization": f"Bearer {valid_key}"}
    response = client.get("/api/v1/auth/keys", headers=headers)
    assert response.status_code == 200
    
    data = response.json()
    assert isinstance(data, list)
    assert len(data) > 0

def test_get_current_key_info():
    """Тест получения информации о текущем ключе"""
    keys = api_key_manager.get_all_keys()
    valid_key = list(keys.keys())[0]
    
    headers = {"Authorization": f"Bearer {valid_key}"}
    response = client.get("/api/v1/auth/me", headers=headers)
    assert response.status_code == 200
    
    data = response.json()
    assert "department" in data
    assert "requests_count" in data
    assert "is_active" in data
