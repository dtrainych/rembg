"""
Кастомные исключения для Creative Generator API
"""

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

class ImageTooSmallError(ValidationError):
    """Изображение слишком маленькое"""
    pass

class InvalidURLError(ValidationError):
    """Неверный URL"""
    pass

class DownloadError(ImageProcessingError):
    """Ошибка скачивания изображения"""
    pass
