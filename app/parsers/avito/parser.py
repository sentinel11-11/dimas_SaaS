"""
Парсер объявлений Avito.
Извлечение данных о автомобилях с avito.ru
"""
import asyncio
import re
from typing import List, Optional, Dict, Any
from bs4 import BeautifulSoup
from loguru import logger

from app.parsers.base import BaseParser
from app.models.listing import CarListing, SearchFilters
from app.utils.http_client import HTTPClient
from app.config.settings import settings


class AvitoParser(BaseParser):
    """
    Парсер для Avito.ru
    
    Поддерживает:
    - Поиск объявлений по фильтрам
    - Пагинацию
    - Извлечение данных из карточек объявлений
    - Обработку ошибок и rate limiting
    """
    
    # CSS селекторы для Avito
    SELECTORS = {
        'card': 'div[data-testid="ad-card"]',
        'title': 'h3 a[data-testid="item-title"]',
        'price': 'span[data-testid="item-price"]',
        'link': 'a[data-testid="item-title"]',
        'location': 'div[data-testid="item-location"]',
        'image': 'img[data-testid="item-image"]',
    }
    
    def __init__(self):
        super().__init__('avito')
        self.client = HTTPClient(
            base_url=settings.avito.base_url,
            delay=settings.avito.request_delay,
            max_retries=3,
            headers={
                'User-Agent': settings.avito.user_agent,
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7',
            }
        )
    
    def build_search_url(self, filters: SearchFilters, page: int = 1) -> str:
        """
        Построение URL поиска Avito с параметрами.
        
        Args:
            filters: Фильтры поиска
            page: Номер страницы
            
        Returns:
            URL для запроса
        """
        # Базовый URL для раздела автомобилей
        url = f"{settings.avito.base_url}/all/autos"
        
        params = []
        
        # Параметры бренда и модели
        if filters.brand:
            params.append(f"make={filters.brand.lower()}")
        
        if filters.model:
            params.append(f"model={filters.model.lower()}")
        
        # Параметры цены
        if filters.price_min:
            params.append(f"price_from={filters.price_min}")
        
        if filters.price_max:
            params.append(f"price_to={filters.price_max}")
        
        # Параметры года
        if filters.year_min:
            params.append(f"year_from={filters.year_min}")
        
        if filters.year_max:
            params.append(f"year_to={filters.year_max}")
        
        # Регион (упрощенно)
        if filters.region:
            params.append(f"region={filters.region}")
        
        # Пагинация
        if page > 1:
            params.append(f"p={page}")
        
        if params:
            url += "?" + "&".join(params)
        
        logger.debug(f"Built Avito search URL: {url}")
        return url
    
    async def search(self, filters: SearchFilters) -> List[CarListing]:
        """
        Поиск объявлений на Avito по заданным фильтрам.
        
        Args:
            filters: Фильтры для поиска
            
        Returns:
            Список найденных объявлений
        """
        listings = []
        max_pages = min(settings.avito.max_pages, 10)
        
        for page in range(1, max_pages + 1):
            url = self.build_search_url(filters, page)
            
            html = await self.client.get(url)
            if not html:
                logger.warning(f"Failed to fetch page {page} from Avito")
                continue
            
            page_listings = self._parse_search_results(html, url)
            
            if not page_listings:
                logger.info(f"No more listings found on page {page}")
                break
            
            listings.extend(page_listings)
            logger.info(f"Found {len(page_listings)} listings on page {page}")
            
            # Если на странице меньше чем ожидаемое количество, дальше нет смысла идти
            if len(page_listings) < 30:
                break
        
        logger.info(f"Total found {len(listings)} listings from Avito")
        return listings
    
    def _parse_search_results(self, html: str, base_url: str) -> List[CarListing]:
        """
        Парсинг HTML страницы поиска в список объявлений.
        
        Args:
            html: HTML контент страницы
            base_url: Базовый URL для построения полных ссылок
            
        Returns:
            Список CarListing
        """
        soup = BeautifulSoup(html, 'lxml')
        listings = []
        
        cards = soup.select(self.SELECTORS['card'])
        
        for card in cards:
            try:
                listing_data = self._extract_card_data(card, base_url)
                if listing_data and listing_data.get('url'):
                    # Проверка на дубликаты
                    if self._is_duplicate(listing_data['url']):
                        continue
                    
                    listing = self._normalize_listing(listing_data)
                    listings.append(listing)
                    
            except Exception as e:
                logger.error(f"Error parsing card: {e}")
                continue
        
        return listings
    
    def _extract_card_data(self, card, base_url: str) -> Optional[Dict[str, Any]]:
        """
        Извлечение данных из одной карточки объявления.
        
        Args:
            card: BeautifulSoup элемент карточки
            base_url: Базовый URL
            
        Returns:
            Словарь с данными объявления
        """
        try:
            # Заголовок
            title_elem = card.select_one(self.SELECTORS['title'])
            title = title_elem.get_text(strip=True) if title_elem else ""
            
            # Ссылка
            link_elem = card.select_one(self.SELECTORS['link'])
            link_href = link_elem.get('href') if link_elem else ""
            
            if not link_href:
                return None
            
            # Полная URL
            url = link_href if link_href.startswith('http') else f"{base_url}{link_href}"
            
            # Цена
            price_elem = card.select_one(self.SELECTORS['price'])
            price_str = price_elem.get_text(strip=True) if price_elem else "0"
            
            # Локация
            location_elem = card.select_one(self.SELECTORS['location'])
            location = location_elem.get_text(strip=True) if location_elem else None
            
            # Изображение
            img_elem = card.select_one(self.SELECTORS['image'])
            image_src = img_elem.get('src') if img_elem else None
            images = [image_src] if image_src else []
            
            # Извлечение ID из URL
            external_id = self._extract_id_from_url(url)
            
            # Парсинг заголовка для получения бренда и модели
            brand, model, year = self._parse_title(title)
            
            return {
                'external_id': external_id,
                'title': title,
                'brand': brand,
                'model': model,
                'year': year,
                'price': price_str,
                'location': location,
                'url': url,
                'images': images,
                'description': '',
            }
            
        except Exception as e:
            logger.error(f"Error extracting card data: {e}")
            return None
    
    def _parse_title(self, title: str) -> tuple:
        """
        Парсинг заголовка для извлечения бренда, модели и года.
        
        Пример: "Toyota Camry, 2020"
        
        Returns:
            (brand, model, year)
        """
        brand = ""
        model = ""
        year = 0
        
        # Попытка найти год в конце
        year_match = re.search(r'(\d{4})\s*$', title)
        if year_match:
            year = int(year_match.group(1))
            title = title[:year_match.start()].strip()
        
        # Разделение на бренд и модель
        parts = title.split(',')
        if parts:
            main_part = parts[0].strip()
            words = main_part.split()
            
            if len(words) >= 1:
                brand = words[0]
            
            if len(words) >= 2:
                model = ' '.join(words[1:])
        
        return brand, model, year
    
    async def parse_listing(self, url: str) -> Optional[CarListing]:
        """
        Парсинг полной страницы объявления.
        
        Args:
            url: URL объявления
            
        Returns:
            CarListing с полными данными или None
        """
        try:
            html = await self.client.get(url)
            if not html:
                return None
            
            soup = BeautifulSoup(html, 'lxml')
            
            # Здесь должен быть более детальный парсинг
            # Для MVP возвращаем базовую информацию
            
            return await self._parse_detail_page(soup, url)
            
        except Exception as e:
            logger.error(f"Error parsing listing detail {url}: {e}")
            return None
    
    async def _parse_detail_page(self, soup: BeautifulSoup, url: str) -> Optional[CarListing]:
        """
        Парсинг детальной страницы объявления.
        """
        # Упрощенная реализация для MVP
        # В production здесь нужно извлекать все доступные данные
        
        title = soup.find('h1')
        title_text = title.get_text(strip=True) if title else ""
        
        brand, model, year = self._parse_title(title_text)
        
        price_elem = soup.find('span', {'data-testid': 'item-price'})
        price_text = price_elem.get_text(strip=True) if price_elem else "0"
        
        description_elem = soup.find('div', {'data-testid': 'description'})
        description = description_elem.get_text(strip=True) if description_elem else ""
        
        raw_data = {
            'external_id': self._extract_id_from_url(url),
            'title': title_text,
            'brand': brand,
            'model': model,
            'year': year,
            'price': price_text,
            'url': url,
            'description': description,
        }
        
        return self._normalize_listing(raw_data)
    
    async def close(self):
        """Закрытие ресурсов"""
        await self.client.close()
        await super().close()


# Фабричная функция
def create_avito_parser() -> AvitoParser:
    """Создание экземпляра парсера Avito"""
    return AvitoParser()
