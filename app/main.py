from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.responses import FileResponse
from pydantic import BaseModel
from app.models.schemas import CreativeGenerateRequest, CreativePreviewRequest, CreativeResponse, CreativeConfig, SimpleCreativeResponse
import os
import tempfile
import shutil
from typing import Optional
import subprocess
import sys
import json
import time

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

@app.get("/test-preview")
async def test_preview(api_key: str = Depends(verify_api_key)):
    """Тестовый endpoint для проверки preview"""
    try:
        print("🔧 Тестовый endpoint вызван")
        return {"status": "test_ok", "message": "Preview endpoint is accessible"}
    except Exception as e:
        print(f"❌ Тестовая ошибка: {e}")
        return {"status": "error", "message": str(e)}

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
                from app.models.schemas import ProductNameConfig, AlignmentEnum, CurrencyEnum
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
                # Используем mode='python' для правильной сериализации Enum значений
                config_dict = config.model_dump(mode='python')
                json.dump(config_dict, f, ensure_ascii=False, indent=2, default=str)
            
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

@app.post("/preview-creative", response_model=SimpleCreativeResponse)
async def preview_creative(
    request: CreativePreviewRequest,
    api_key: str = Depends(verify_api_key)
):
    """
    Предварительный просмотр креатива с моковой картинкой товара
    Использует images/image.jpeg как товар
    """
    temp_image_path = None
    temp_logo_path = None
    try:
        print(f"🔧 Начинаем preview_creative с logo_url: {request.logo_image_url}")
        print(f"🔧 Request object: {request}")
        print(f"🔧 Request type: {type(request)}")
        
        # Проверяем что моковая картинка существует
        mock_product_path = "images/image.jpeg"
        if not os.path.exists(mock_product_path):
            raise HTTPException(
                status_code=404,
                detail="Mock product image not found. Please ensure images/image.jpeg exists"
            )
        print(f"🔧 Mock product найден: {mock_product_path}")
        
        # Создаем временную директорию для работы
        with tempfile.TemporaryDirectory() as temp_dir:
            # Копируем моковую картинку товара
            temp_product_path = os.path.join(temp_dir, "product.jpg")
            shutil.copy2(mock_product_path, temp_product_path)
            
            # Обрабатываем логотип (может быть URL или локальный файл)
            import requests
            logo_path = os.path.join(temp_dir, "logo.png")
            
            if request.logo_image_url.startswith('file://'):
                # Локальный файл
                local_path = request.logo_image_url.replace('file://', '')
                if os.path.exists(local_path):
                    shutil.copy2(local_path, logo_path)
                else:
                    raise HTTPException(
                        status_code=404,
                        detail=f"Local logo file not found: {local_path}"
                    )
            else:
                # URL - скачиваем
                logo_response = requests.get(request.logo_image_url)
                logo_response.raise_for_status()
                with open(logo_path, 'wb') as f:
                    f.write(logo_response.content)
            
            # Копируем в images/ директорию для create_creative.py
            # НЕ перезаписываем оригинальные файлы!
            images_dir = "images"
            os.makedirs(images_dir, exist_ok=True)
            
            # Используем временные имена файлов, чтобы не перезаписать оригиналы
            temp_image_path = os.path.join(images_dir, f"temp_image_{int(time.time())}.jpeg")
            temp_logo_path = os.path.join(images_dir, f"temp_logo_{int(time.time())}.png")
            
            shutil.copy2(temp_product_path, temp_image_path)
            shutil.copy2(logo_path, temp_logo_path)
            
            # Подготавливаем конфигурацию
            config = request.config or CreativeConfig()
            
            # Импорты для создания дефолтных значений
            from app.models.schemas import ProductNameConfig, PriceConfig, AlignmentEnum, CurrencyEnum
            
            
            # Добавляем дефолтные значения для product_name и price, если они не указаны
            if not config.product_name:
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
            
            # Устанавливаем фиксированный путь для предварительного просмотра
            config.output_path = "results/preview.png"
            
            # Добавляем пути к временным файлам в конфигурацию
            config_dict = config.model_dump(mode='python')
            config_dict["temp_product_path"] = temp_image_path
            config_dict["temp_logo_path"] = temp_logo_path
            
            config_file = os.path.join(temp_dir, "config.json")
            with open(config_file, 'w', encoding='utf-8') as f:
                # Используем mode='python' для правильной сериализации Enum значений
                json.dump(config_dict, f, ensure_ascii=False, indent=2, default=str)
            
            # Запускаем create_creative.py с конфигурацией
            print(f"🔧 Запускаем create_creative.py с конфигом: {config_file}")
            result = subprocess.run([
                sys.executable, "app/core/image_processing/create_creative.py", config_file
            ], capture_output=True, text=True, cwd=".")
            
            print(f"🔧 Return code: {result.returncode}")
            print(f"🔧 STDOUT: {result.stdout}")
            print(f"🔧 STDERR: {result.stderr}")
            
            if result.returncode != 0:
                error_msg = f"Creative generation failed: {result.stderr}"
                if result.stdout:
                    error_msg += f"\nStdout: {result.stdout}"
                raise HTTPException(
                    status_code=500,
                    detail=error_msg
                )
            
            # Проверяем что файл создался
            output_path = config.output_path
            if not os.path.exists(output_path):
                raise HTTPException(
                    status_code=500,
                    detail="Creative file was not generated"
                )
            
            return SimpleCreativeResponse(
                success=True,
                file_url="http://localhost:7000/download/preview.png"
            )
            
    except requests.RequestException as e:
        raise HTTPException(
            status_code=400,
            detail=f"Failed to download logo: {str(e)}"
        )
    except Exception as e:
        import traceback
        error_details = str(e) if str(e) else "Unknown error"
        traceback_str = traceback.format_exc()
        print(f"❌ Preview generation error: {error_details}")
        print(f"❌ Traceback: {traceback_str}")
        raise HTTPException(
            status_code=500,
            detail=f"Preview generation failed: {error_details}"
        )
    finally:
        # Очищаем временные файлы
        try:
            if 'temp_image_path' in locals() and os.path.exists(temp_image_path):
                os.remove(temp_image_path)
            if 'temp_logo_path' in locals() and os.path.exists(temp_logo_path):
                os.remove(temp_logo_path)
        except Exception as e:
            print(f"⚠️ Ошибка при удалении временных файлов: {e}")

@app.get("/download/{filename}")
async def download_file(filename: str):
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