from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.responses import FileResponse
from app.models.schemas import CreativePreviewRequest, SimpleCreativeResponse
import os
import tempfile
import shutil
import subprocess
import sys
import json
import time
import requests

app = FastAPI(
    title="Creative Generator API",
    description="API для генерации креативных изображений",
    version="1.0.0"
)

# API Keys для авторизации
VALID_API_KEYS = {
    "test-key-123": "test-team",
    "prod-key-456": "production-team"
}

def verify_api_key(x_api_key: str = Header(...)):
    """Проверка API ключа"""
    if x_api_key not in VALID_API_KEYS:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return x_api_key

@app.get("/")
async def root():
    return {"message": "Creative Generator API", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.post("/preview-creative", response_model=SimpleCreativeResponse)
async def preview_creative(
    request: CreativePreviewRequest,
    api_key: str = Depends(verify_api_key)
):
    """Предварительный просмотр креатива с моковой картинкой товара"""
    temp_image_path = None
    temp_logo_path = None
    
    try:
        # Проверяем что моковая картинка существует
        mock_product_path = "images/image.jpeg"
        if not os.path.exists(mock_product_path):
            raise HTTPException(
                status_code=404,
                detail="Mock product image not found. Please ensure images/image.jpeg exists"
            )
        
        # Создаем временную директорию для работы
        with tempfile.TemporaryDirectory() as temp_dir:
            # Копируем моковую картинку товара
            temp_product_path = os.path.join(temp_dir, "product.jpg")
            shutil.copy2(mock_product_path, temp_product_path)
            
            # Обрабатываем логотип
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
            
            # Создаем временные файлы
            images_dir = "images"
            os.makedirs(images_dir, exist_ok=True)
            
            temp_image_path = os.path.join(images_dir, f"temp_image_{int(time.time())}.jpeg")
            temp_logo_path = os.path.join(images_dir, f"temp_logo_{int(time.time())}.png")
            
            shutil.copy2(temp_product_path, temp_image_path)
            shutil.copy2(logo_path, temp_logo_path)
            
            # Подготавливаем конфигурацию
            if request.config:
                config_dict = request.config.model_dump(mode='python')
            else:
                config_dict = {}
            
            config_dict["output_path"] = "results/preview.png"
            config_dict["temp_product_path"] = temp_image_path
            config_dict["temp_logo_path"] = temp_logo_path
            
            # Сохраняем конфигурацию
            config_file = os.path.join(temp_dir, "config.json")
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(config_dict, f, ensure_ascii=False, indent=2, default=str)
            
            # Запускаем create_creative.py
            result = subprocess.run([
                sys.executable, "app/core/image_processing/create_creative.py", config_file
            ], capture_output=True, text=True, cwd=".")
            
            if result.returncode != 0:
                raise HTTPException(
                    status_code=500,
                    detail=f"Creative generation failed: {result.stderr}"
                )
            
            # Проверяем что файл создался
            if not os.path.exists("results/preview.png"):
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
        raise HTTPException(
            status_code=500,
            detail=f"Preview generation failed: {str(e)}"
        )
    finally:
        # Очищаем временные файлы
        try:
            if temp_image_path and os.path.exists(temp_image_path):
                os.remove(temp_image_path)
            if temp_logo_path and os.path.exists(temp_logo_path):
                os.remove(temp_logo_path)
        except Exception:
            pass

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