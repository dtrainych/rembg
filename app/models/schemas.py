from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from enum import Enum

class PositionEnum(str, Enum):
    TOP_LEFT = "top_left"
    TOP_RIGHT = "top_right"
    CENTER = "center"
    BOTTOM_LEFT = "bottom_left"
    BOTTOM_RIGHT = "bottom_right"

class AlignmentEnum(str, Enum):
    LEFT = "left"
    CENTER = "center"
    RIGHT = "right"

class CurrencyEnum(str, Enum):
    RUB = "RUB"
    USD = "USD"
    EUR = "EUR"

class CanvasSize(BaseModel):
    width: int = Field(600, ge=100, le=4000, description="Ширина канваса в пикселях")
    height: int = Field(600, ge=100, le=4000, description="Высота канваса в пикселях")

class BrandStripes(BaseModel):
    color: str = Field("#00FF00", pattern="^#[0-9A-Fa-f]{6}$", description="Цвет брендовых полос в HEX")
    height_percent: int = Field(10, ge=5, le=30, description="Высота полос в процентах от канваса")
    positions: List[str] = Field(["top", "bottom"], description="Позиции полос: top, bottom")

class LogoConfig(BaseModel):
    position: PositionEnum = Field(PositionEnum.TOP_LEFT, description="Позиция логотипа")
    size_percent: int = Field(40, ge=5, le=50, description="Размер логотипа в процентах от ширины канваса")
    margin_x: int = Field(20, ge=0, le=100, description="Отступ по X в пикселях")
    margin_y: int = Field(5, ge=0, le=100, description="Отступ по Y в пикселях")

class ProductConfig(BaseModel):
    height_percent: int = Field(60, ge=40, le=80, description="Высота товара в процентах от канваса")
    alignment: AlignmentEnum = Field(AlignmentEnum.CENTER, description="Выравнивание товара")
    background_removal: bool = Field(True, description="Удаление фона с товара")
    padding_top: int = Field(10, ge=0, le=50, description="Отступ сверху от зеленой полосы")
    padding_bottom: int = Field(10, ge=0, le=50, description="Отступ снизу от зеленой полосы")

class TextConfig(BaseModel):
    text: str = Field(..., description="Текст для отображения")
    font_size: int = Field(36, ge=8, le=200, description="Размер шрифта")
    color: str = Field("#000000", pattern="^#[0-9A-Fa-f]{6}$", description="Цвет текста в HEX")
    bold: bool = Field(False, description="Жирный шрифт")
    alignment: AlignmentEnum = Field(AlignmentEnum.CENTER, description="Выравнивание текста")

class ProductNameConfig(TextConfig):
    max_lines: int = Field(2, ge=1, le=3, description="Максимальное количество строк")
    min_font_size: int = Field(16, ge=8, le=48, description="Минимальный размер шрифта")
    truncate_policy: str = Field("reduce_then_truncate", pattern="^(reduce_then_truncate|truncate_only)$", description="Политика обрезки текста")
    margin_top: int = Field(10, ge=0, le=50, description="Отступ сверху от зеленой полосы")

class PriceConfig(TextConfig):
    font_size: int = Field(48, ge=24, le=200, description="Размер шрифта для цены")
    bold: bool = Field(True, description="Жирный шрифт для цены")
    currency_format: CurrencyEnum = Field(CurrencyEnum.RUB, description="Формат валюты")
    margin_top: int = Field(20, ge=0, le=100, description="Отступ сверху от названия товара")
    capsule: Optional[bool] = Field(False, description="Включить капсульную обводку (цвет берется из brand_stripes)")

class ContrastConfig(BaseModel):
    min_threshold: float = Field(4.5, ge=1.0, le=21.0, description="Минимальный порог контрастности (WCAG)")
    background_fallback: bool = Field(True, description="Автоматическая коррекция контраста")

class CreativeConfig(BaseModel):
    canvas_size: CanvasSize = Field(default_factory=CanvasSize, description="Размеры канваса")
    background_color: str = Field("#FFFFFF", pattern="^#[0-9A-Fa-f]{6}$", description="Цвет фона канваса")
    brand_stripes: BrandStripes = Field(default_factory=BrandStripes, description="Настройки брендовых полос")
    logo: LogoConfig = Field(default_factory=LogoConfig, description="Настройки логотипа")
    product: ProductConfig = Field(default_factory=ProductConfig, description="Настройки товара")
    product_name: Optional[ProductNameConfig] = Field(None, description="Настройки названия товара")
    price: Optional[PriceConfig] = Field(None, description="Настройки цены")
    contrast: ContrastConfig = Field(default_factory=ContrastConfig, description="Настройки контрастности")
    output_path: Optional[str] = Field(None, description="Путь для сохранения креатива")

class CreativeGenerateRequest(BaseModel):
    product_image_url: str = Field(..., description="Прямая ссылка на изображение товара")
    logo_image_base64: str = Field(..., description="Логотип в формате base64 (data:image/png;base64,...)")
    config: Optional[CreativeConfig] = Field(None, description="Конфигурация креатива (опционально)")
    product_name: Optional[str] = Field(None, description="Название товара")

class CreativePreviewRequest(BaseModel):
    logo_image_base64: str = Field(..., description="Логотип в формате base64 (data:image/png;base64,...)")
    config: Optional[CreativeConfig] = Field(None, description="Конфигурация креатива (опционально)")

class CreativeResponse(BaseModel):
    success: bool = Field(..., description="Статус успешности операции")
    message: str = Field(..., description="Сообщение о результате")
    file_url: str = Field(..., description="Прямая ссылка на файл для скачивания")
    product_nobg_url: Optional[str] = Field(None, description="Прямая ссылка на файл вырезки товара")
    task_id: Optional[str] = Field(None, description="ID задачи (null для синхронных запросов)")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Метаданные файла")
    logs: Optional[str] = Field(None, description="Логи генерации")
    config_used: Optional[CreativeConfig] = Field(None, description="Использованная конфигурация")

class SimpleCreativeResponse(BaseModel):
    success: bool = Field(..., description="Статус успешности операции")
    file_url: str = Field(..., description="Прямая ссылка на файл")
