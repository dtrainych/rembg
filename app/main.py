from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.responses import FileResponse
from pydantic import BaseModel
import os
import tempfile
import shutil
from typing import Optional
import subprocess
import sys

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

class CreativeRequest(BaseModel):
    product_image_url: str
    logo_image_url: str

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

@app.post("/generate-creative")
async def generate_creative(
    request: CreativeRequest,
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
            
            # Запускаем create_creative.py
            result = subprocess.run([
                sys.executable, "app/core/image_processing/create_creative.py"
            ], capture_output=True, text=True, cwd=".")
            
            if result.returncode != 0:
                raise HTTPException(
                    status_code=500,
                    detail=f"Creative generation failed: {result.stderr}"
                )
            
            # Проверяем что файл создался
            output_path = "results/out.png"
            if not os.path.exists(output_path):
                raise HTTPException(
                    status_code=500,
                    detail="Creative file was not generated"
                )
            
            return {
                "success": True,
                "message": "Creative generated successfully",
                "output_file": output_path,
                "logs": result.stdout
            }
            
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