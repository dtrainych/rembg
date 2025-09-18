from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.responses import FileResponse
from pydantic import BaseModel
from app.models.schemas import CreativeGenerateRequest, CreativeResponse, CreativeConfig
import os
import tempfile
import shutil
from typing import Optional
import subprocess
import sys
import json

app = FastAPI(
    title="Creative Generator API",
    description="API для генерации креативных изображений",
    version="1.0.0"
)

# API Keys для авторизации (в реальном проекте из .env)
VALID_API_KEYS = {
    "test-key-123": "test-team",
    "prod-key-456": "production-team"
}


def verify_api_key(x_api_key: str = Header(...)):
    """Проверка API ключа"""
    if x_api_key not in VALID_API_KEYS:
        raise HTTPException(
            status_code=401,
            detail="Invalid API key"
        )
    return x_api_key

@app.get("/")
async def root():
    return {"message": "Creative Generator API", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.post("/generate-creative", response_model=CreativeResponse)
async def generate_creative(
    request: CreativeGenerateRequest,
    api_key: str = Depends(verify_api_key)
):
    """
    Генерация креатива на основе URL изображений
    """
    try:
        # Создаем временную директорию для работы
        with tempfile.TemporaryDirectory() as temp_dir:
            # Скачиваем изображения
            product_path = os.path.join(temp_dir, "product.jpg")
            logo_path = os.path.join(temp_dir, "logo.png")
            
            # Скачиваем изображения (упрощенная версия)
            import requests
            
            # Скачиваем товар
            product_response = requests.get(request.product_image_url)
            product_response.raise_for_status()
            with open(product_path, 'wb') as f:
                f.write(product_response.content)
            
            # Скачиваем логотип
            logo_response = requests.get(request.logo_image_url)
            logo_response.raise_for_status()
            with open(logo_path, 'wb') as f:
                f.write(logo_response.content)
            
            # Копируем в images/ директорию для create_creative.py
            images_dir = "images"
            os.makedirs(images_dir, exist_ok=True)
            
            shutil.copy2(product_path, os.path.join(images_dir, "image.jpeg"))
            shutil.copy2(logo_path, os.path.join(images_dir, "logo.png"))
            
            # Подготавливаем конфигурацию
            config = request.config or CreativeConfig()
            
            # Добавляем дефолтные значения для product_name и price, если они не указаны
            if not config.product_name:
                from app.models.schemas import ProductNameConfig, AlignmentEnum
                config.product_name = ProductNameConfig(
                    text="Sirius сухой корм для взрослых собак (Ягненок и рис 2 кг)",
                    font_size=36,
                    color="#000000",
                    bold=False,
                    alignment=AlignmentEnum.CENTER,
                    max_lines=2,
                    min_font_size=16,
                    truncate_policy="reduce_then_truncate",
                    margin_top=10
                )
            
            if not config.price:
                from app.models.schemas import PriceConfig, CurrencyEnum
                config.price = PriceConfig(
                    text="827",
                    font_size=48,
                    color="#000000",
                    bold=True,
                    alignment=AlignmentEnum.CENTER,
                    currency_format=CurrencyEnum.RUB,
                    margin_top=20,
                    capsule={
                        "enabled": True,
                        "color": "#00FF00",
                        "thickness": 5,
                        "blur": 2
                    }
                )
            
            config_file = os.path.join(temp_dir, "config.json")
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(config.dict(), f, ensure_ascii=False, indent=2)
            
            # Запускаем create_creative.py с конфигурацией
            result = subprocess.run([
                sys.executable, "app/core/image_processing/create_creative.py", config_file
            ], capture_output=True, text=True, cwd=".")
            
            if result.returncode != 0:
                error_msg = f"Creative generation failed: {result.stderr}"
                if result.stdout:
                    error_msg += f"\nStdout: {result.stdout}"
                raise HTTPException(
                    status_code=500,
                    detail=error_msg
                )
            
            # Проверяем что файл создался
            output_path = getattr(config, 'output_path', None) or "results/out.png"
            if not os.path.exists(output_path):
                raise HTTPException(
                    status_code=500,
                    detail="Creative file was not generated"
                )
            
            return CreativeResponse(
                success=True,
                message="Creative generated successfully",
                output_file=output_path,
                logs=result.stdout,
                config_used=config
            )
            
    except requests.RequestException as e:
        raise HTTPException(
            status_code=400,
            detail=f"Failed to download image: {str(e)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Creative generation failed: {str(e)}"
        )

@app.get("/download/{filename}")
async def download_file(filename: str, api_key: str = Depends(verify_api_key)):
    """Скачивание сгенерированного файла"""
    file_path = f"results/{filename}"
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(
        path=file_path,
        filename=filename,
        media_type="image/png"
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)