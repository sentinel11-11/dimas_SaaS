"""
HTTP клиент для выполнения запросов с обработкой ошибок и rate limiting.
"""
import asyncio
import aiohttp
from typing import Optional, Dict, Any
from loguru import logger
from app.config.settings import settings


class HTTPClient:
    """
    Асинхронный HTTP клиент с поддержкой:
    - Обработки ошибок (429, 500, 503)
    - Rate limiting
    - Retry logic
    - Custom headers
    """
    
    def __init__(
        self,
        base_url: str = "",
        delay: float = 1.0,
        max_retries: int = 3,
        timeout: int = 30,
        headers: Optional[Dict[str, str]] = None
    ):
        self.base_url = base_url.rstrip('/')
        self.delay = delay
        self.max_retries = max_retries
        self.timeout = timeout
        self.headers = headers or {}
        self._session: Optional[aiohttp.ClientSession] = None
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """Получение или создание сессии"""
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                headers=self.headers,
                timeout=aiohttp.ClientTimeout(total=self.timeout)
            )
        return self._session
    
    async def close(self):
        """Закрытие сессии"""
        if self._session and not self._session.closed:
            await self._session.close()
            self._session = None
    
    async def _delay(self):
        """Задержка между запросами"""
        if self.delay > 0:
            await asyncio.sleep(self.delay)
    
    async def get(
        self,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None
    ) -> Optional[str]:
        """
        Выполнение GET запроса.
        
        Args:
            url: URL запроса (абсолютный или относительный)
            params: Параметры запроса
            headers: Дополнительные заголовки
            
        Returns:
            Текст ответа или None при ошибке
        """
        full_url = url if url.startswith('http') else f"{self.base_url}{url}"
        request_headers = {**self.headers, **(headers or {})}
        
        for attempt in range(self.max_retries):
            try:
                await self._delay()
                session = await self._get_session()
                
                async with session.get(full_url, params=params, headers=request_headers) as response:
                    if response.status == 200:
                        return await response.text()
                    
                    elif response.status == 429:
                        retry_after = int(response.headers.get('Retry-After', 5))
                        logger.warning(f"Rate limited. Waiting {retry_after}s...")
                        await asyncio.sleep(retry_after)
                        continue
                    
                    elif response.status in [500, 502, 503, 504]:
                        wait_time = (attempt + 1) * 2
                        logger.warning(f"Server error {response.status}. Retry in {wait_time}s...")
                        await asyncio.sleep(wait_time)
                        continue
                    
                    else:
                        logger.error(f"HTTP error {response.status} for {full_url}")
                        return None
                        
            except asyncio.TimeoutError:
                logger.error(f"Timeout for {full_url} (attempt {attempt + 1})")
                if attempt < self.max_retries - 1:
                    await asyncio.sleep((attempt + 1) * 2)
                    continue
                    
            except aiohttp.ClientError as e:
                logger.error(f"Client error for {full_url}: {e}")
                return None
                
            except Exception as e:
                logger.error(f"Unexpected error for {full_url}: {e}")
                return None
        
        logger.error(f"Max retries exceeded for {full_url}")
        return None
    
    async def get_json(
        self,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Выполнение GET запроса с ожиданием JSON ответа.
        
        Returns:
            Словарь с данными или None при ошибке
        """
        full_url = url if url.startswith('http') else f"{self.base_url}{url}"
        request_headers = {**self.headers, **(headers or {})}
        
        for attempt in range(self.max_retries):
            try:
                await self._delay()
                session = await self._get_session()
                
                async with session.get(full_url, params=params, headers=request_headers) as response:
                    if response.status == 200:
                        return await response.json()
                    
                    elif response.status == 429:
                        retry_after = int(response.headers.get('Retry-After', 5))
                        logger.warning(f"Rate limited. Waiting {retry_after}s...")
                        await asyncio.sleep(retry_after)
                        continue
                    
                    elif response.status in [500, 502, 503, 504]:
                        wait_time = (attempt + 1) * 2
                        logger.warning(f"Server error {response.status}. Retry in {wait_time}s...")
                        await asyncio.sleep(wait_time)
                        continue
                    
                    else:
                        logger.error(f"HTTP error {response.status} for {full_url}")
                        return None
                        
            except asyncio.TimeoutError:
                logger.error(f"Timeout for {full_url} (attempt {attempt + 1})")
                if attempt < self.max_retries - 1:
                    await asyncio.sleep((attempt + 1) * 2)
                    continue
                    
            except aiohttp.ClientError as e:
                logger.error(f"Client error for {full_url}: {e}")
                return None
                
            except Exception as e:
                logger.error(f"Unexpected error for {full_url}: {e}")
                return None
        
        logger.error(f"Max retries exceeded for {full_url}")
        return None
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
