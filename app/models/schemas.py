"""
Pydantic модели для API
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

# API Key модели
class APIKey(BaseModel):
    key: str
    department: str
    created_at: datetime
    last_used: Optional[datetime] = None
    requests_count: int = 0
    is_active: bool = True

class APIKeyResponse(BaseModel):
    key: str
    department: str
    created_at: datetime
    requests_count: int
    is_active: bool

# Конфигурация креатива
class CanvasSize(BaseModel):
    width: int = Field(600, ge=100, le=4000)
    height: int = Field(600, ge=100, le=4000)

class BrandStripes(BaseModel):
    color: str = Field("#00FF00", pattern="^#[0-9A-Fa-f]{6}$")
    height_percent: int = Field(10, ge=5, le=30)
    position: List[str] = ["top", "bottom"]

class LogoConfig(BaseModel):
    position: str = Field("top_left", pattern="^(top_left|top_right)$")
    size_percent: int = Field(15, ge=5, le=30)
    margin: Dict[str, int] = {"x": 20, "y": 5}

class ProductConfig(BaseModel):
    height_percent: int = Field(60, ge=40, le=80)
    alignment: str = Field("center", pattern="^(left|center|right)$")
    background_removal: bool = True

class TextConfig(BaseModel):
    text: str
    font_size: int = Field(36, ge=8, le=200)
    color: str = Field("#000000", pattern="^#[0-9A-Fa-f]{6}$")
    bold: bool = False
    alignment: str = Field("center", pattern="^(left|center|right)$")

class ProductNameConfig(TextConfig):
    max_lines: int = Field(2, ge=1, le=3)
    min_font_size: int = Field(16, ge=8, le=48)
    truncate_policy: str = Field("reduce_then_truncate", pattern="^(reduce_then_truncate|truncate_only)$")

class PriceConfig(TextConfig):
    font_size: int = Field(48, ge=24, le=200)
    bold: bool = True
    currency_format: str = Field("RUB", pattern="^(RUB|USD|EUR)$")

class ContrastConfig(BaseModel):
    min_threshold: float = Field(4.5, ge=1.0, le=21.0)
    background_fallback: bool = True

class CreativeConfig(BaseModel):
    canvas_size: CanvasSize = CanvasSize()
    background_color: str = Field("#FFFFFF", pattern="^#[0-9A-Fa-f]{6}$")
    brand_stripes: BrandStripes = BrandStripes()
    logo: LogoConfig = LogoConfig()
    product: ProductConfig = ProductConfig()
    text: Dict[str, Any] = {}
    contrast: ContrastConfig = ContrastConfig()

# Запросы и ответы
class CreativeGenerateRequest(BaseModel):
    product_image_url: str = Field(..., description="Прямая ссылка на изображение товара")
    logo_image_url: Optional[str] = Field(None, description="Прямая ссылка на логотип")
    config: CreativeConfig

class CreativeResponse(BaseModel):
    success: bool
    data: Dict[str, Any]

class ErrorResponse(BaseModel):
    success: bool = False
    error: Dict[str, Any]
