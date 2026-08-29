"""
Базовый класс для всех парсеров.
Определяет общий интерфейс и базовую функциональность.
"""
from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from loguru import logger

from app.models.listing import CarListing, SearchFilters
from app.utils.normalizer import DataNormalizer


class BaseParser(ABC):
    """
    Абстрактный базовый класс для парсеров автомобильных объявлений.
    
    Все парсеры (Avito, Auto.ru, Drom) должны наследовать этот класс
    и реализовать абстрактные методы.
    """
    
    def __init__(self, name: str):
        """
        Инициализация парсера.
        
        Args:
            name: Название парсера (avito, autoru, drom)
        """
        self.name = name
        self.normalizer = DataNormalizer()
        self._seen_urls: set = set()
        logger.info(f"{name} parser initialized")
    
    @abstractmethod
    async def search(self, filters: SearchFilters) -> List[CarListing]:
        """
        Поиск объявлений по заданным фильтрам.
        
        Args:
            filters: Фильтры для поиска
            
        Returns:
            Список найденных объявлений
        """
        pass
    
    @abstractmethod
    async def parse_listing(self, url: str) -> Optional[CarListing]:
        """
        Парсинг конкретного объявления по URL.
        
        Args:
            url: URL объявления
            
        Returns:
            CarListing или None если не удалось распарсить
        """
        pass
    
    @abstractmethod
    def build_search_url(self, filters: SearchFilters, page: int = 1) -> str:
        """
        Построение URL для поиска с заданными фильтрами.
        
        Args:
            filters: Фильтры для поиска
            page: Номер страницы
            
        Returns:
            URL для запроса
        """
        pass
    
    def _is_duplicate(self, url: str) -> bool:
        """
        Проверка объявления на дубликат.
        
        Args:
            url: URL объявления
            
        Returns:
            True если объявление уже обрабатывалось
        """
        if url in self._seen_urls:
            logger.debug(f"Duplicate listing detected: {url}")
            return True
        
        self._seen_urls.add(url)
        return False
    
    def _clear_seen_urls(self):
        """Очистка кэша просмотренных URL"""
        self._seen_urls.clear()
        logger.debug(f"Cleared seen URLs cache for {self.name} parser")
    
    def _normalize_listing(
        self, 
        raw_data: Dict[str, Any]
    ) -> CarListing:
        """
        Нормализация сырых данных в CarListing.
        
        Args:
            raw_data: Сырые данные от парсера
            
        Returns:
            Нормализованный CarListing
        """
        return self.normalizer.create_listing(self.name, raw_data)
    
    def _extract_id_from_url(self, url: str) -> str:
        """
        Извлечение ID объявления из URL.
        
        Args:
            url: URL объявления
            
        Returns:
            Внешний ID объявления
        """
        # Реализация по умолчанию - последний сегмент URL
        parts = url.rstrip('/').split('/')
        return parts[-1] if parts else url
    
    async def close(self):
        """Закрытие ресурсов парсера"""
        self._clear_seen_urls()
        logger.info(f"{self.name} parser closed")
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
