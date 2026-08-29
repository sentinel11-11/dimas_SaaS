"""
Логгер приложения с использованием Loguru.
Настройка ротации файлов и форматирования.
"""
import sys
from pathlib import Path
from loguru import logger
from app.config.settings import settings


def setup_logger(
    log_level: str = None,
    log_file: str = None,
    log_rotation: str = None,
    log_retention: str = None,
) -> None:
    """
    Настройка логгера приложения.
    
    Args:
        log_level: Уровень логирования (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Путь к файлу логов
        log_rotation: Размер ротации (например, "10 MB")
        log_retention: Срок хранения (например, "7 days")
    """
    # Получаем настройки из конфига если не переданы
    log_level = log_level or settings.logging.log_level
    log_file = log_file or settings.logging.log_file
    log_rotation = log_rotation or settings.logging.log_rotation
    log_retention = log_retention or settings.logging.log_retention
    
    # Удаляем стандартный handler
    logger.remove()
    
    # Добавляем консольный handler
    logger.add(
        sys.stderr,
        level=log_level,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        colorize=True,
    )
    
    # Создаем директорию для логов если не существует
    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Добавляем файловый handler с ротацией
    logger.add(
        log_file,
        level=log_level,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        rotation=log_rotation,
        retention=log_retention,
        compression="zip",
        enqueue=True,  # Асинхронная запись
        backtrace=True,
        diagnose=True,
    )
    
    logger.info(f"Logger initialized with level={log_level}, file={log_file}")


def get_logger(name: str = __name__):
    """
    Получение экземпляра логгера для модуля.
    
    Args:
        name: Имя модуля
        
    Returns:
        Logger instance
    """
    return logger.bind(name=name)


# Инициализация логгера при импорте
setup_logger()
