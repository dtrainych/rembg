from fastapi import FastAPI, HTTPException, Depends, Header, Request
from fastapi.responses import FileResponse
from app.models.schemas import CreativePreviewRequest, SimpleCreativeResponse, CreativeGenerateRequest, CreativeResponse
import os
import tempfile
import shutil
import subprocess
import sys
import json
import time
import requests
import logging
import psutil

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Предварительная загрузка AI модели для ускорения работы
def preload_ai_model():
    """Загружает AI модель из локального файла"""
    try:
        import os
        from rembg import new_session
        
        # Проверяем, есть ли локальная модель
        local_model_path = "/app/ai_models/u2net.onnx"
        if os.path.exists(local_model_path):
            print("✅ Используем локальную AI модель")
            # Устанавливаем переменную окружения для использования локальной модели
            os.environ['U2NET_HOME'] = '/app/ai_models'
            session = new_session('u2net')
            print("✅ AI модель готова к работе (локальная)")
            return session
        else:
            print("⚠️ Локальная модель не найдена, используем стандартную загрузку")
            session = new_session('u2net')
            print("✅ AI модель готова к работе (стандартная)")
            return session
    except Exception as e:
        print(f"⚠️ Ошибка загрузки AI модели: {e}")
        return None

# Глобальная переменная для хранения сессии
ai_session = None

app = FastAPI(
    title="Creative Generator API",
    description="API для генерации креативных изображений",
    version="1.0.0"
)

# Middleware для увеличения лимитов
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    logger.info(f"Request processed in {process_time:.2f}s")
    return response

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

# Инициализация AI модели при старте приложения
@app.on_event("startup")
async def startup_event():
    """Инициализация при запуске приложения"""
    global ai_session
    ai_session = preload_ai_model()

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
    """Генерация креатива на основе URL изображений"""
    start_time = time.time()
    
    try:
        # Логирование начала обработки
        request_size = len(str(request))
        logger.info(f"Начало генерации креатива, размер запроса: {request_size} байт")
        
        # Валидация размера base64 данных
        if len(request.logo_image_base64) > 10 * 1024 * 1024:  # 10MB лимит
            raise HTTPException(
                status_code=400,
                detail="Logo image too large. Maximum size is 10MB"
            )
        with tempfile.TemporaryDirectory() as temp_dir:
            # Скачиваем изображения
            product_path = os.path.join(temp_dir, "product.jpg")
            logo_path = os.path.join(temp_dir, "logo.png")
            
            # Скачиваем изображение товара по URL
            logger.info(f"Скачиваем изображение товара: {request.product_image_url}")
            try:
                # Отключаем проверку SSL для проблемных сертификатов
                response = requests.get(request.product_image_url, timeout=30, verify=False)
                response.raise_for_status()
                with open(product_path, 'wb') as f:
                    f.write(response.content)
                logger.info("Изображение товара успешно скачано")
            except Exception as e:
                raise HTTPException(
                    status_code=400,
                    detail=f"Failed to download product image: {str(e)}"
                )
            
            # Обрабатываем base64 логотип
            import base64
            try:
                # Убираем префикс data:image/...;base64, если есть
                if ',' in request.logo_image_base64:
                    base64_data = request.logo_image_base64.split(',')[1]
                else:
                    base64_data = request.logo_image_base64
                
                logo_data = base64.b64decode(base64_data)
                with open(logo_path, 'wb') as f:
                    f.write(logo_data)
            except Exception as e:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid base64 logo data: {str(e)}"
                )
            
            # Копируем в images/ директорию
            images_dir = "images"
            os.makedirs(images_dir, exist_ok=True)
            
            shutil.copy2(product_path, os.path.join(images_dir, "image.jpeg"))
            shutil.copy2(logo_path, os.path.join(images_dir, "logo.png"))
            
            # Подготавливаем конфигурацию
            if request.config:
                config_dict = request.config.model_dump(mode='python')
            else:
                config_dict = {}
            
            # Добавляем title из запроса, если он есть
            if request.title:
                config_dict["title"] = request.title
            
            # Создаем уникальные имена файлов с timestamp
            timestamp = int(time.time() * 1000)  # миллисекунды для уникальности
            unique_id = f"{timestamp}_{hash(str(request)) % 10000:04d}"
            
            config_dict["output_path"] = f"results/creative_{unique_id}.png"
            config_dict["product_nobg_path"] = f"results/product_nobg_{unique_id}.png"
            config_dict["temp_product_path"] = os.path.abspath(product_path)
            config_dict["temp_logo_path"] = os.path.abspath(logo_path)
            
            # Сохраняем конфигурацию
            config_file = os.path.join(temp_dir, "config.json")
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(config_dict, f, ensure_ascii=False, indent=2, default=str)
            
            # Запускаем create_creative.py
            result = subprocess.run([
                sys.executable, "app/core/image_processing/create_creative.py", config_file
            ], capture_output=True, text=True, cwd=".")
            
            if result.returncode != 0:
                logger.error(f"create_creative.py failed with return code {result.returncode}")
                logger.error(f"STDOUT: {result.stdout}")
                logger.error(f"STDERR: {result.stderr}")
                raise HTTPException(
                    status_code=500,
                    detail=f"Creative generation failed: {result.stderr or result.stdout or 'Unknown error'}"
                )
            
            # Проверяем что файл создался
            creative_file_path = config_dict["output_path"]
            if not os.path.exists(creative_file_path):
                raise HTTPException(
                    status_code=500,
                    detail="Creative file was not generated"
                )
            
            # Получаем метаданные файла
            from PIL import Image
            
            file_path = creative_file_path
            metadata = {}
            try:
                with Image.open(file_path) as img:
                    metadata = {
                        "size": str(img.size),
                        "format": img.format,
                        "mode": img.mode
                    }
            except Exception:
                metadata = {"size": "unknown", "format": "PNG"}
            
            # Логирование успешного завершения
            processing_time = time.time() - start_time
            try:
                memory_usage = psutil.Process().memory_info().rss / 1024 / 1024  # MB
                logger.info(f"Креатив сгенерирован за {processing_time:.2f} сек, память: {memory_usage:.2f} MB")
            except:
                logger.info(f"Креатив сгенерирован за {processing_time:.2f} сек")
            
            # Создаем URL для скачивания с уникальным именем файла
            creative_filename = os.path.basename(creative_file_path)
            product_nobg_filename = os.path.basename(config_dict["product_nobg_path"])
            
            return CreativeResponse(
                success=True,
                message="Creative generated successfully",
                file_url=f"http://localhost:7000/download/{creative_filename}",
                task_id=None,
                metadata=metadata,
                logs=result.stdout,
                config_used=request.config,
                product_nobg_url=f"http://localhost:7000/download/{product_nobg_filename}"
            )
            
    except requests.RequestException as e:
        logger.error(f"Ошибка скачивания изображения: {str(e)}")
        raise HTTPException(
            status_code=400,
            detail=f"Failed to download image: {str(e)}"
        )
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        logger.error(f"Ошибка генерации креатива: {str(e)}")
        logger.error(f"Детали ошибки: {error_details}")
        raise HTTPException(
            status_code=500,
            detail=f"Creative generation failed: {str(e)}"
        )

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
            
            # Base64 логотип
            import base64
            try:
                # Убираем префикс data:image/...;base64, если есть
                if ',' in request.logo_image_base64:
                    base64_data = request.logo_image_base64.split(',')[1]
                else:
                    base64_data = request.logo_image_base64
                
                logo_data = base64.b64decode(base64_data)
                with open(logo_path, 'wb') as f:
                    f.write(logo_data)
            except Exception as e:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid base64 logo data: {str(e)}"
                )
            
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
            
            # Создаем уникальные имена файлов для превью
            preview_timestamp = int(time.time() * 1000)
            preview_unique_id = f"{preview_timestamp}_{hash(str(request)) % 10000:04d}"
            
            config_dict["output_path"] = f"results/preview_{preview_unique_id}.png"
            config_dict["product_nobg_path"] = f"results/preview_nobg_{preview_unique_id}.png"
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
                logger.error(f"create_creative.py failed with return code {result.returncode}")
                logger.error(f"STDOUT: {result.stdout}")
                logger.error(f"STDERR: {result.stderr}")
                raise HTTPException(
                    status_code=500,
                    detail=f"Creative generation failed: {result.stderr or result.stdout or 'Unknown error'}"
                )
            
            # Проверяем что файл создался
            preview_file_path = config_dict["output_path"]
            if not os.path.exists(preview_file_path):
                raise HTTPException(
                    status_code=500,
                    detail="Creative file was not generated"
                )
            
            preview_filename = os.path.basename(preview_file_path)
            return SimpleCreativeResponse(
                success=True,
                file_url=f"http://localhost:7000/download/{preview_filename}"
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
async def download_file(filename: str, api_key: str = Header(..., alias="X-API-Key")):
    """Скачивание сгенерированного файла"""
    # Проверка API ключа
    if api_key not in VALID_API_KEYS:
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    # Валидация имени файла для безопасности
    if ".." in filename or "/" in filename or "\\" in filename:
        raise HTTPException(status_code=400, detail="Invalid filename")
    
    file_path = f"results/{filename}"
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(
        path=file_path,
        filename=f"creative_{filename}",
        media_type="image/png"
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)