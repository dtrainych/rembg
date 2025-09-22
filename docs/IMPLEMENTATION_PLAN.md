# План реализации Creative Generator API

## Алгоритм удаления фона

### Гибридный подход с защитой краев

Система использует гибридный алгоритм удаления фона, который сочетает AI-обработку с защитой краев товара:

#### 1. Детекция краев товара (щадящий режим)
```python
def find_product_edges(image_array):
    # Конвертация в оттенки серого
    gray = cv2.cvtColor(image_array, cv2.COLOR_RGB2GRAY)
    
    # Мягкие параметры Canny для щадящей детекции
    edges = cv2.Canny(gray, 30, 100)  # Низкие пороги
    
    # Морфологические операции для соединения разрывов
    kernel = np.ones((2,2), np.uint8)
    edges = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, kernel)
    
    # Минимальное расширение краев
    edges = cv2.dilate(edges, kernel, iterations=1)
    
    # Анализ локальной вариации для защиты внутренних областей
    local_variance = uniform_filter(gray**2, size=5) - uniform_filter(gray, size=5)**2
    low_variance_mask = local_variance < np.percentile(local_variance, 25)
    
    # Объединение краев и внутренних областей
    combined_edges = edges | (low_variance_mask * 255).astype(np.uint8)
    
    return combined_edges
```

#### 2. Создание защитной маски
```python
def create_protection_mask(image_array, edge_mask):
    # Поиск контуров товара
    contours, _ = cv2.findContours(edge_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    # Выбор самого большого контура (основной товар)
    largest_contour = max(contours, key=cv2.contourArea)
    
    # Создание маски для товара
    mask = np.zeros(image_array.shape[:2], dtype=np.uint8)
    cv2.fillPoly(mask, [largest_contour], 255)
    
    # Щадящее расширение маски
    kernel = np.ones((10, 10), np.uint8)
    protection_mask = cv2.erode(mask, kernel, iterations=1)
    
    # Расширение наружу для защиты краев
    expand_kernel = np.ones((5, 5), np.uint8)
    protection_mask = cv2.dilate(protection_mask, expand_kernel, iterations=1)
    
    return protection_mask > 0
```

#### 3. AI-обработка с rembg
```python
# Применение AI-модели u2net для удаления фона
session = new_session('u2net')
output_data = remove(input_data, session=session)
result_image = Image.open(io.BytesIO(output_data))
```

#### 4. Защита краев товара
```python
# Восстановление оригинальных пикселей в защищенных областях
if result_image.mode == 'RGBA':
    alpha_channel = result_array[:, :, 3]
    protected_pixels = protection_mask & (alpha_channel < 255)
    
    # Замена защищенных пикселей на оригинальные
    if image_array.shape[2] == 3:  # RGB
        result_array[protected_pixels, :3] = image_array[protected_pixels]
    else:  # RGBA
        result_array[protected_pixels, :3] = image_array[protected_pixels, :3]
    
    result_array[protected_pixels, 3] = 255  # Полная непрозрачность
```

#### Преимущества алгоритма:
- ✅ **Защита краев** - предотвращает обрезание товара
- ✅ **AI-точность** - использует rembg для качественного удаления фона
- ✅ **Щадящий режим** - мягкие параметры детекции краев
- ✅ **Защита внутренних областей** - сохраняет серые части товара
- ✅ **Восстановление пикселей** - восстанавливает оригинальные цвета в защищенных зонах

## Этап 1: Подготовка инфраструктуры (1-2 дня)

### 1.1 Создание структуры проекта
```
creative-generator-api/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI приложение
│   ├── config.py              # Конфигурация
│   ├── auth/
│   │   ├── __init__.py
│   │   ├── api_keys.py        # Управление API ключами
│   │   └── middleware.py      # Middleware авторизации
│   ├── api/
│   │   ├── __init__.py
│   │   ├── v1/
│   │   │   ├── __init__.py
│   │   │   ├── creative.py    # Эндпоинты креативов
│   │   │   └── auth.py        # Эндпоинты авторизации
│   ├── core/
│   │   ├── __init__.py
│   │   ├── image_processor.py # Обработка изображений
│   │   ├── creative_generator.py # Генерация креативов
│   │   └── file_manager.py    # Управление файлами
│   ├── models/
│   │   ├── __init__.py
│   │   ├── schemas.py         # Pydantic модели
│   │   └── database.py        # Модели БД (если нужна)
│   └── utils/
│       ├── __init__.py
│       ├── validators.py      # Валидация
│       └── exceptions.py      # Кастомные исключения
├── tests/
├── docker/
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
```

### 1.2 Настройка зависимостей
```python
# requirements.txt
fastapi==0.104.1
uvicorn[standard]==0.24.0
python-multipart==0.0.6
pydantic==2.5.0
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
Pillow==10.1.0
numpy==1.24.3
opencv-python==4.8.1.78
python-dotenv==1.0.0
aiohttp==3.9.1
aiofiles==23.2.1
```

## Этап 2: Система авторизации (1 день)

### 2.1 Модель API ключей
```python
# app/models/schemas.py
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class APIKey(BaseModel):
    key: str
    department: str
    created_at: datetime
    last_used: Optional[datetime]
    requests_count: int = 0
    is_active: bool = True

class APIKeyResponse(BaseModel):
    key: str
    department: str
    created_at: datetime
    requests_count: int
    is_active: bool
```

### 2.2 Генерация и валидация ключей
```python
# app/auth/api_keys.py
import secrets
import hashlib
from datetime import datetime, timedelta
from typing import Dict, Optional

class APIKeyManager:
    def __init__(self):
        self.keys: Dict[str, APIKey] = {}
        self.load_keys_from_env()
    
    def load_keys_from_env(self):
        """Загрузка ключей из переменных окружения"""
        import os
        allowed_keys = os.getenv('ALLOWED_API_KEYS', '').split(',')
        departments = os.getenv('API_DEPARTMENTS', 'marketing,design,sales').split(',')
        
        for i, key in enumerate(allowed_keys):
            if key.strip():
                department = departments[i] if i < len(departments) else f"department_{i+1}"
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
```

### 2.3 Middleware авторизации
```python
# app/auth/middleware.py
from fastapi import HTTPException, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.auth.api_keys import APIKeyManager

security = HTTPBearer()
api_key_manager = APIKeyManager()

async def get_current_api_key(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> APIKey:
    api_key = api_key_manager.validate_key(credentials.credentials)
    if not api_key:
        raise HTTPException(
            status_code=401,
            detail="Invalid API key"
        )
    
    # Обновляем счетчик запросов и время последнего использования
    api_key.requests_count += 1
    api_key.last_used = datetime.utcnow()
    
    return api_key
```

## Этап 3: API эндпоинты (2 дня)

### 3.1 Pydantic модели для запросов
```python
# app/models/schemas.py
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from fastapi import UploadFile

class CanvasSize(BaseModel):
    width: int = Field(600, ge=100, le=4000)
    height: int = Field(600, ge=100, le=4000)

class Position(BaseModel):
    x: int = 0
    y: int = 0

class Size(BaseModel):
    width: int
    height: int

class TextConfig(BaseModel):
    text: str
    font_size: int = Field(24, ge=8, le=200)
    color: str = Field("#000000", regex="^#[0-9A-Fa-f]{6}$")
    bold: bool = False
    alignment: str = Field("left", regex="^(left|center|right)$")

class PriceConfig(TextConfig):
    capsule: Optional[Dict[str, Any]] = None

class BrandStripes(BaseModel):
    color: str = Field("#00FF00", regex="^#[0-9A-Fa-f]{6}$")
    height_percent: int = Field(10, ge=5, le=30)
    position: List[str] = ["top", "bottom"]

class LogoConfig(BaseModel):
    position: str = Field("top_left", regex="^(top_left|top_right)$")
    size_percent: int = Field(15, ge=5, le=30)
    margin: Dict[str, int] = {"x": 20, "y": 5}

class ProductConfig(BaseModel):
    height_percent: int = Field(60, ge=40, le=80)
    alignment: str = Field("center", regex="^(left|center|right)$")
    background_removal: bool = True

class TextConfig(BaseModel):
    text: str
    font_size: int = Field(36, ge=8, le=200)
    color: str = Field("#000000", regex="^#[0-9A-Fa-f]{6}$")
    bold: bool = False
    alignment: str = Field("center", regex="^(left|center|right)$")

class ProductNameConfig(TextConfig):
    max_lines: int = Field(2, ge=1, le=3)
    min_font_size: int = Field(16, ge=8, le=48)
    truncate_policy: str = Field("reduce_then_truncate", regex="^(reduce_then_truncate|truncate_only)$")

class PriceConfig(TextConfig):
    font_size: int = Field(48, ge=24, le=200)
    bold: bool = True
    currency_format: str = Field("RUB", regex="^(RUB|USD|EUR)$")

class ContrastConfig(BaseModel):
    min_threshold: float = Field(4.5, ge=1.0, le=21.0)
    background_fallback: bool = True

class CreativeConfig(BaseModel):
    canvas_size: CanvasSize = CanvasSize()
    background_color: str = Field("#FFFFFF", regex="^#[0-9A-Fa-f]{6}$")
    brand_stripes: BrandStripes = BrandStripes()
    logo: LogoConfig = LogoConfig()
    product: ProductConfig = ProductConfig()
    text: Dict[str, Any] = {}
    contrast: ContrastConfig = ContrastConfig()

class CreativeGenerateRequest(BaseModel):
    product_image_url: str = Field(..., description="Прямая ссылка на изображение товара")
    logo_image_url: Optional[str] = Field(None, description="Прямая ссылка на логотип")
    config: CreativeConfig

class CreativeResponse(BaseModel):
    success: bool
    data: Dict[str, Any]
```

### 3.2 Эндпоинт генерации креатива
```python
# app/api/v1/creative.py
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from app.auth.middleware import get_current_api_key
from app.core.creative_generator import CreativeGenerator
from app.models.schemas import CreativeResponse, CreativeConfig
import json

router = APIRouter()

@router.post("/generate", response_model=CreativeResponse)
async def generate_creative(
    request: CreativeGenerateRequest,
    api_key = Depends(get_current_api_key)
):
    try:
        # Валидация URL
        if not request.product_image_url.startswith(('http://', 'https://')):
            raise HTTPException(status_code=400, detail="Invalid image URL")
        
        if request.logo_image_url and not request.logo_image_url.startswith(('http://', 'https://')):
            raise HTTPException(status_code=400, detail="Invalid logo URL")
        
        # Генерация креатива
        generator = CreativeGenerator()
        result = await generator.generate(
            product_image_url=request.product_image_url,
            logo_image_url=request.logo_image_url,
            config=request.config
        )
        
        return CreativeResponse(
            success=True,
            data=result
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")
```

## Этап 4: Адаптация обработки изображений (2 дня)

### 4.1 Рефакторинг существующего кода
```python
# app/core/image_processor.py
from PIL import Image
import numpy as np
from typing import Optional, Tuple
import io

class ImageProcessor:
    def __init__(self):
        self.max_file_size = 10 * 1024 * 1024  # 10MB
        self.supported_formats = ['JPEG', 'PNG', 'WEBP']
    
    async def validate_image(self, file: UploadFile) -> bool:
        """Валидация загруженного изображения"""
        if file.size > self.max_file_size:
            raise ValueError("File too large")
        
        if not file.content_type.startswith('image/'):
            raise ValueError("Invalid file type")
        
        return True
    
    async def process_uploaded_image(self, file: UploadFile) -> Image.Image:
        """Обработка загруженного файла"""
        await self.validate_image(file)
        
        # Чтение файла в память
        content = await file.read()
        image = Image.open(io.BytesIO(content))
        
        # Конвертация в RGB если нужно
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        return image
    
    async def download_image_from_url(self, url: str) -> Image.Image:
        """Скачивание изображения по прямой ссылке"""
        import aiohttp
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                if response.status != 200:
                    raise ValueError(f"Failed to download image: {response.status}")
                
                content = await response.read()
                image = Image.open(io.BytesIO(content))
                
                # Конвертация в RGB если нужно
                if image.mode != 'RGB':
                    image = image.convert('RGB')
                
                return image
    
    def validate_image_size(self, image: Image.Image) -> bool:
        """Проверка минимального размера изображения"""
        width, height = image.size
        min_size = 500
        
        if width < min_size and height < min_size:
            raise ValueError(f"Image too small. Minimum size: {min_size}px on one side")
        
        return True
    
    def calculate_contrast_ratio(self, color1: tuple, color2: tuple) -> float:
        """Расчет контрастности между двумя цветами (WCAG стандарт)"""
        def get_luminance(rgb):
            r, g, b = [c / 255.0 for c in rgb]
            r = r / 12.92 if r <= 0.03928 else ((r + 0.055) / 1.055) ** 2.4
            g = g / 12.92 if g <= 0.03928 else ((g + 0.055) / 1.055) ** 2.4
            b = b / 12.92 if b <= 0.03928 else ((b + 0.055) / 1.055) ** 2.4
            return 0.2126 * r + 0.7152 * g + 0.0722 * b
        
        l1 = get_luminance(color1)
        l2 = get_luminance(color2)
        
        lighter = max(l1, l2)
        darker = min(l1, l2)
        
        return (lighter + 0.05) / (darker + 0.05)
    
    def ensure_text_contrast(self, text_color: tuple, background_color: tuple, min_ratio: float = 4.5) -> tuple:
        """Обеспечение достаточного контраста для текста"""
        contrast = self.calculate_contrast_ratio(text_color, background_color)
        
        if contrast < min_ratio:
            # Если контраст недостаточный, возвращаем противоположный цвет
            return (255 - text_color[0], 255 - text_color[1], 255 - text_color[2])
        
        return text_color
    
    def remove_background(self, image: Image.Image, method: str = "edge_mask") -> Image.Image:
        """Удаление фона с изображения"""
        # Используем существующий алгоритм из remove_bg_edge.py
        from remove_bg_edge import remove_background_edge
        return remove_background_edge(image, background_color='transparent')
    
    def crop_transparent_background(self, image: Image.Image) -> Image.Image:
        """Обрезка прозрачного фона"""
        # Используем существующую функцию
        from remove_bg_edge import crop_transparent_background
        return crop_transparent_background(image)
```

### 4.2 Генератор креативов
```python
# app/core/creative_generator.py
from app.core.image_processor import ImageProcessor
from app.models.schemas import CreativeConfig
from typing import Optional
import uuid
from datetime import datetime, timedelta

class CreativeGenerator:
    def __init__(self):
        self.image_processor = ImageProcessor()
        self.file_manager = FileManager()
    
    async def generate(
        self,
        product_image_url: str,
        logo_image_url: Optional[str] = None,
        config: CreativeConfig = None
    ) -> dict:
        """Генерация креатива"""
        
        # Скачивание и обработка изображений
        product_img = await self.image_processor.download_image_from_url(product_image_url)
        logo_img = None
        
        if logo_image_url:
            logo_img = await self.image_processor.download_image_from_url(logo_image_url)
        
        # Удаление фона с товара
        product_nobg = self.image_processor.remove_background(product_img)
        product_cropped = self.image_processor.crop_transparent_background(product_nobg)
        
        # Генерация креатива (адаптируем существующий код)
        creative = self._create_creative(
            product_cropped, logo_img, config
        )
        
        # Сохранение результата
        creative_id = str(uuid.uuid4())
        file_path = await self.file_manager.save_creative(creative, creative_id)
        
        return {
            "creative_id": creative_id,
            "image_url": f"/api/v1/creative/download/{creative_id}",
            "created_at": datetime.utcnow().isoformat(),
            "expires_at": (datetime.utcnow() + timedelta(hours=6)).isoformat()
        }
    
    def _create_creative(self, product_img, logo_img, config):
        """Создание креатива по новым правилам ТЗ"""
        from PIL import Image, ImageDraw, ImageFont
        import textwrap
        
        # Создание канваса
        canvas = Image.new('RGB', (config.canvas_size.width, config.canvas_size.height), config.background_color)
        draw = ImageDraw.Draw(canvas)
        
        # 1. Добавление полос бренда
        stripe_height = int(config.canvas_size.height * config.brand_stripes.height_percent / 100)
        stripe_color = tuple(int(config.brand_stripes.color[i:i+2], 16) for i in (1, 3, 5))
        
        if "top" in config.brand_stripes.position:
            draw.rectangle([0, 0, config.canvas_size.width, stripe_height], fill=stripe_color)
        
        if "bottom" in config.brand_stripes.position:
            bottom_y = config.canvas_size.height - stripe_height
            draw.rectangle([0, bottom_y, config.canvas_size.width, config.canvas_size.height], fill=stripe_color)
        
        # 2. Размещение логотипа
        if logo_img:
            logo_size = int(config.canvas_size.width * config.logo.size_percent / 100)
            logo_img = logo_img.resize((logo_size, int(logo_size * logo_img.height / logo_img.width)), Image.Resampling.LANCZOS)
            
            if config.logo.position == "top_left":
                logo_x = config.logo.margin["x"]
                logo_y = config.logo.margin["y"]
            else:  # top_right
                logo_x = config.canvas_size.width - logo_size - config.logo.margin["x"]
                logo_y = config.logo.margin["y"]
            
            canvas.paste(logo_img, (logo_x, logo_y), logo_img if logo_img.mode == 'RGBA' else None)
        
        # 3. Размещение продукта (60% высоты, по центру)
        product_height = int(config.canvas_size.height * config.product.height_percent / 100)
        product_img = product_img.resize((int(product_height * product_img.width / product_img.height), product_height), Image.Resampling.LANCZOS)
        
        product_x = (config.canvas_size.width - product_img.width) // 2
        product_y = (config.canvas_size.height - product_img.height) // 2
        
        canvas.paste(product_img, (product_x, product_y), product_img if product_img.mode == 'RGBA' else None)
        
        # 4. Добавление текста с правилами переноса/обрезки
        self._add_text_with_rules(draw, config, canvas.size)
        
        return canvas
    
    def _add_text_with_rules(self, draw, config, canvas_size):
        """Добавление текста с правилами переноса и обрезки"""
        from PIL import ImageFont
        import textwrap
        
        # Название продукта
        if "product_name" in config.text:
            name_config = config.text["product_name"]
            self._add_product_name(draw, name_config, canvas_size, config.contrast)
        
        # Цена
        if "price" in config.text:
            price_config = config.text["price"]
            self._add_price(draw, price_config, canvas_size, config.contrast)
    
    def _add_product_name(self, draw, config, canvas_size, contrast_config):
        """Добавление названия продукта с правилами переноса"""
        from PIL import ImageFont
        import textwrap
        
        # Определяем область для текста (левая половина)
        text_area_width = canvas_size[0] // 2
        text_x = 20
        text_y = 50  # Отступ от верха
        
        # Пробуем разные размеры шрифта
        font_size = config.font_size
        while font_size >= config.min_font_size:
            try:
                font = ImageFont.truetype("arial.ttf", font_size)
            except:
                font = ImageFont.load_default()
            
            # Разбиваем текст на строки
            words = config.text.split()
            lines = []
            current_line = []
            
            for word in words:
                test_line = ' '.join(current_line + [word])
                bbox = draw.textbbox((0, 0), test_line, font=font)
                text_width = bbox[2] - bbox[0]
                
                if text_width <= text_area_width:
                    current_line.append(word)
                else:
                    if current_line:
                        lines.append(' '.join(current_line))
                        current_line = [word]
                    else:
                        # Слово не помещается даже одно
                        lines.append(word[:10] + "...")
                        break
            
            if current_line:
                lines.append(' '.join(current_line))
            
            # Проверяем количество строк
            if len(lines) <= config.max_lines:
                break
            
            font_size -= 2
        
        # Если не помещается, обрезаем
        if len(lines) > config.max_lines:
            lines = lines[:config.max_lines]
            if config.truncate_policy == "reduce_then_truncate":
                lines[-1] = lines[-1][:20] + "..."
        
        # Рисуем текст
        for i, line in enumerate(lines):
            y_pos = text_y + i * (font_size + 5)
            
            # Проверка контраста
            text_color = tuple(int(config.color[i:i+2], 16) for i in (1, 3, 5))
            background_color = (255, 255, 255)  # Белый фон
            
            if contrast_config.background_fallback:
                text_color = self.ensure_text_contrast(text_color, background_color, contrast_config.min_threshold)
            
            draw.text((text_x, y_pos), line, fill=text_color, font=font)
    
    def _add_price(self, draw, config, canvas_size, contrast_config):
        """Добавление цены с форматированием"""
        from PIL import ImageFont
        
        try:
            font = ImageFont.truetype("arial.ttf", config.font_size)
        except:
            font = ImageFont.load_default()
        
        # Позиция цены (под названием)
        price_x = 20
        price_y = 150  # Под названием
        
        # Форматирование валюты
        price_text = config.text
        if config.currency_format == "RUB":
            price_text = f"{price_text} ₽"
        elif config.currency_format == "USD":
            price_text = f"${price_text}"
        elif config.currency_format == "EUR":
            price_text = f"€{price_text}"
        
        # Проверка контраста
        text_color = tuple(int(config.color[i:i+2], 16) for i in (1, 3, 5))
        background_color = (255, 255, 255)
        
        if contrast_config.background_fallback:
            text_color = self.ensure_text_contrast(text_color, background_color, contrast_config.min_threshold)
        
        # Рисуем цену
        if config.bold:
            # Для жирного текста рисуем дважды со смещением
            draw.text((price_x + 1, price_y + 1), price_text, fill=text_color, font=font)
        
        draw.text((price_x, price_y), price_text, fill=text_color, font=font)
```

## Этап 5: Управление файлами (1 день)

### 5.1 Менеджер файлов
```python
# app/core/file_manager.py
import os
import shutil
from typing import Optional
from datetime import datetime, timedelta
import asyncio

class FileManager:
    def __init__(self):
        self.upload_dir = "uploads"
        self.output_dir = "outputs"
        self.temp_dir = "temp"
        self.cleanup_interval = 3600  # 1 час
        
        # Создание директорий
        for directory in [self.upload_dir, self.output_dir, self.temp_dir]:
            os.makedirs(directory, exist_ok=True)
    
    async def save_creative(self, image: Image.Image, creative_id: str) -> str:
        """Сохранение готового креатива"""
        file_path = os.path.join(self.output_dir, f"{creative_id}.png")
        image.save(file_path, "PNG")
        return file_path
    
    async def get_creative(self, creative_id: str) -> Optional[str]:
        """Получение пути к файлу креатива"""
        file_path = os.path.join(self.output_dir, f"{creative_id}.png")
        if os.path.exists(file_path):
            return file_path
        return None
    
    async def cleanup_expired_files(self):
        """Очистка устаревших файлов"""
        current_time = datetime.utcnow()
        for filename in os.listdir(self.output_dir):
            file_path = os.path.join(self.output_dir, filename)
            if os.path.isfile(file_path):
                file_time = datetime.fromtimestamp(os.path.getctime(file_path))
                if current_time - file_time > timedelta(hours=6):
                    os.remove(file_path)
    
    async def start_cleanup_task(self):
        """Запуск задачи очистки"""
        while True:
            await self.cleanup_expired_files()
            await asyncio.sleep(self.cleanup_interval)
```

## Этап 6: Валидация и обработка ошибок (1 день)

### 6.1 Кастомные исключения
```python
# app/utils/exceptions.py
class CreativeGeneratorException(Exception):
    """Базовое исключение для генератора креативов"""
    pass

class ImageProcessingError(CreativeGeneratorException):
    """Ошибка обработки изображения"""
    pass

class ValidationError(CreativeGeneratorException):
    """Ошибка валидации"""
    pass

class FileTooLargeError(ValidationError):
    """Файл слишком большой"""
    pass

class UnsupportedFormatError(ValidationError):
    """Неподдерживаемый формат"""
    pass
```

### 6.2 Глобальный обработчик ошибок
```python
# app/main.py
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from app.utils.exceptions import CreativeGeneratorException

app = FastAPI(title="Creative Generator API", version="1.0.0")

@app.exception_handler(CreativeGeneratorException)
async def creative_generator_exception_handler(request, exc):
    return JSONResponse(
        status_code=400,
        content={
            "success": False,
            "error": {
                "code": exc.__class__.__name__,
                "message": str(exc)
            }
        }
    )

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": {
                "code": "HTTP_ERROR",
                "message": exc.detail
            }
        }
    )
```

## Этап 7: Тестирование (1 день)

### 7.1 Unit тесты
```python
# tests/test_image_processor.py
import pytest
from app.core.image_processor import ImageProcessor
from PIL import Image

def test_validate_image():
    processor = ImageProcessor()
    # Тесты валидации

def test_remove_background():
    processor = ImageProcessor()
    # Тесты удаления фона
```

### 7.2 Integration тесты
```python
# tests/test_api.py
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_generate_creative():
    # Тест генерации креатива
    pass

def test_auth_middleware():
    # Тест авторизации
    pass
```

## Этап 8: Деплой и документация (1 день)

### 8.1 Docker конфигурация
```dockerfile
# Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Установка системных зависимостей
RUN apt-get update && apt-get install -y \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Копирование requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копирование кода
COPY . .

# Создание директорий
RUN mkdir -p uploads outputs temp

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### 8.2 Docker Compose
```yaml
# docker-compose.yml
version: '3.8'

services:
  creative-generator:
    build: .
    ports:
      - "8000:8000"
    environment:
      - API_SECRET_KEY=your-secret-key
      - MAX_FILE_SIZE=10485760
      - RATE_LIMIT_PER_MINUTE=60
    volumes:
      - ./uploads:/app/uploads
      - ./outputs:/app/outputs
      - ./temp:/app/temp
    restart: unless-stopped
```

## Временные рамки

| Этап | Время | Описание |
|------|-------|----------|
| 1 | 1-2 дня | Подготовка инфраструктуры |
| 2 | 1 день | Система авторизации |
| 3 | 2 дня | API эндпоинты |
| 4 | 2 дня | Адаптация обработки изображений |
| 5 | 1 день | Управление файлами |
| 6 | 1 день | Валидация и обработка ошибок |
| 7 | 1 день | Тестирование |
| 8 | 1 день | Деплой и документация |

**Общее время: 10-11 дней**

## Приоритеты

### MVP (Минимально жизнеспособный продукт)
1. ✅ Простая авторизация по API ключу (внутренний сервис)
2. ✅ Эндпоинт генерации креатива
3. ✅ Адаптация существующей логики обработки
4. ✅ Простое управление файлами
5. ✅ Базовая валидация

### Дополнительные функции
- Веб-интерфейс для управления
- Расширенная аналитика
- Webhook уведомления
- Интеграция с внешними сервисами
- Кэширование результатов
