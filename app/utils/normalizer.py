"""
Нормализация данных объявлений.
Приведение данных к единому формату независимо от источника.
"""
import re
from typing import Optional, Dict, Any, List
from datetime import datetime
from loguru import logger

from app.models.listing import (
    CarListing, 
    TransmissionType, 
    EngineType, 
    DriveType,
    SearchFilters
)


class DataNormalizer:
    """
    Нормализатор данных для приведения информации об автомобилях
    к единому формату независимо от источника (Avito, Auto.ru, Drom).
    """
    
    # Словари для нормализации
    TRANSMISSION_MAP = {
        'автомат': TransmissionType.AUTOMATIC,
        'automatic': TransmissionType.AUTOMATIC,
        'at': TransmissionType.AUTOMATIC,
        'механика': TransmissionType.MANUAL,
        'manual': TransmissionType.MANUAL,
        'mt': TransmissionType.MANUAL,
        'вариатор': TransmissionType.CVT,
        'cvt': TransmissionType.CVT,
        'робот': TransmissionType.ROBOT,
        'robot': TransmissionType.ROBOT,
        'dsg': TransmissionType.ROBOT,
    }
    
    ENGINE_TYPE_MAP = {
        'бензин': EngineType.PETROL,
        'petrol': EngineType.PETROL,
        'gasoline': EngineType.PETROL,
        'дизель': EngineType.DIESEL,
        'diesel': EngineType.DIESEL,
        'электро': EngineType.ELECTRIC,
        'electric': EngineType.ELECTRIC,
        'ev': EngineType.ELECTRIC,
        'гибрид': EngineType.HYBRID,
        'hybrid': EngineType.HYBRID,
        'газ': EngineType.GAS,
        'lpg': EngineType.GAS,
        'метан': EngineType.GAS,
    }
    
    DRIVE_TYPE_MAP = {
        'передний': DriveType.FWD,
        'fwd': DriveType.FWD,
        '4x2': DriveType.FWD,
        'задний': DriveType.RWD,
        'rwd': DriveType.RWD,
        'полный': DriveType.AWD,
        'awd': DriveType.AWD,
        '4x4': DriveType.AWD,
        '4wd': DriveType.AWD,
    }
    
    BODY_TYPE_MAP = {
        'седан': 'sedan',
        'внедорожник': 'suv',
        'джип': 'suv',
        'suv': 'suv',
        'хэтчбек': 'hatchback',
        'универсал': 'wagon',
        'купе': 'coupe',
        'кабриолет': 'convertible',
        'минивэн': 'minivan',
        'пикап': 'pickup',
        'фургон': 'van',
        'грузовик': 'truck',
    }
    
    @staticmethod
    def normalize_price(price_str: str) -> int:
        """
        Нормализация цены из строки в число.
        
        Примеры:
            "1 500 000 ₽" -> 1500000
            "$50,000" -> 50000 (с конвертацией)
            "1.5 млн" -> 1500000
        """
        if not price_str:
            return 0
        
        # Удаляем лишние символы
        price_str = str(price_str).strip()
        
        # Обработка "млн" и "тыс"
        multiplier = 1
        if 'млн' in price_str.lower():
            multiplier = 1_000_000
            price_str = price_str.lower().replace('млн', '')
        elif 'тыс' in price_str.lower():
            multiplier = 1_000
            price_str = price_str.lower().replace('тыс', '')
        
        # Удаляем валюты и пробелы
        price_str = re.sub(r'[^\d.,]', '', price_str)
        price_str = price_str.replace(',', '.')
        
        try:
            price = float(price_str) * multiplier
            return int(price)
        except (ValueError, TypeError):
            logger.warning(f"Cannot parse price: {price_str}")
            return 0
    
    @staticmethod
    def normalize_mileage(mileage_str: str) -> int:
        """
        Нормализация пробега из строки в число.
        
        Примеры:
            "150 000 км" -> 150000
            "150 тыс. км" -> 150000
        """
        if not mileage_str:
            return 0
        
        mileage_str = str(mileage_str).strip().lower()
        
        multiplier = 1
        if 'тыс' in mileage_str:
            multiplier = 1_000
            mileage_str = mileage_str.replace('тыс', '')
        
        # Удаляем лишние символы
        mileage_str = re.sub(r'[^\d.,]', '', mileage_str)
        mileage_str = mileage_str.replace(',', '.')
        
        try:
            return int(float(mileage_str) * multiplier)
        except (ValueError, TypeError):
            logger.warning(f"Cannot parse mileage: {mileage_str}")
            return 0
    
    @staticmethod
    def normalize_year(year_str: str) -> int:
        """
        Нормализация года выпуска.
        """
        if not year_str:
            return 0
        
        year_str = str(year_str).strip()
        
        # Извлекаем год из строки
        match = re.search(r'\b(19|20)\d{2}\b', year_str)
        if match:
            return int(match.group())
        
        try:
            year = int(year_str)
            if 1950 <= year <= datetime.now().year + 1:
                return year
        except (ValueError, TypeError):
            pass
        
        logger.warning(f"Cannot parse year: {year_str}")
        return 0
    
    @staticmethod
    def normalize_engine_volume(volume_str: str) -> Optional[float]:
        """
        Нормализация объема двигателя.
        
        Примеры:
            "2.0 л" -> 2.0
            "2000 см³" -> 2.0
        """
        if not volume_str:
            return None
        
        volume_str = str(volume_str).strip().lower()
        
        # Извлекаем число
        match = re.search(r'[\d.,]+', volume_str)
        if not match:
            return None
        
        try:
            volume = float(match.group().replace(',', '.'))
            
            # Если объем > 100, скорее всего это см³
            if volume > 100:
                volume = volume / 1000
            
            return round(volume, 1)
        except (ValueError, TypeError):
            return None
    
    def normalize_transmission(self, transmission_str: str) -> Optional[TransmissionType]:
        """Нормализация типа трансмиссии"""
        if not transmission_str:
            return None
        
        transmission_lower = str(transmission_str).strip().lower()
        
        for key, value in self.TRANSMISSION_MAP.items():
            if key in transmission_lower:
                return value
        
        logger.debug(f"Unknown transmission type: {transmission_str}")
        return None
    
    def normalize_engine_type(self, engine_str: str) -> Optional[EngineType]:
        """Нормализация типа двигателя"""
        if not engine_str:
            return None
        
        engine_lower = str(engine_str).strip().lower()
        
        for key, value in self.ENGINE_TYPE_MAP.items():
            if key in engine_lower:
                return value
        
        logger.debug(f"Unknown engine type: {engine_str}")
        return None
    
    def normalize_drive_type(self, drive_str: str) -> Optional[DriveType]:
        """Нормализация типа привода"""
        if not drive_str:
            return None
        
        drive_lower = str(drive_str).strip().lower()
        
        for key, value in self.DRIVE_TYPE_MAP.items():
            if key in drive_lower:
                return value
        
        logger.debug(f"Unknown drive type: {drive_str}")
        return None
    
    def normalize_body_type(self, body_str: str) -> Optional[str]:
        """Нормализация типа кузова"""
        if not body_str:
            return None
        
        body_lower = str(body_str).strip().lower()
        
        for key, value in self.BODY_TYPE_MAP.items():
            if key in body_lower:
                return value
        
        return body_str.strip() if body_str else None
    
    @staticmethod
    def normalize_vin(vin_str: str) -> Optional[str]:
        """
        Нормализация VIN номера.
        Проверяет длину и допустимые символы.
        """
        if not vin_str:
            return None
        
        vin = str(vin_str).strip().upper()
        
        # VIN должен быть 17 символов
        if len(vin) != 17:
            return None
        
        # Проверка допустимых символов (VIN не содержит I, O, Q)
        if not re.match(r'^[A-HJ-NPR-Z0-9]{17}$', vin):
            return None
        
        return vin
    
    @staticmethod
    def calculate_confidence(listing_data: Dict[str, Any]) -> float:
        """
        Расчет уверенности в достоверности данных.
        Основано на полноте заполненных полей.
        """
        required_fields = [
            'price', 'year', 'brand', 'model', 'mileage',
            'vin', 'engine_volume', 'transmission',
            'owners_count', 'description'
        ]
        
        filled_count = 0
        total_count = len(required_fields)
        
        for field in required_fields:
            value = listing_data.get(field)
            if value and value != 0:
                filled_count += 1
        
        confidence = filled_count / total_count
        
        # Бонус за наличие VIN
        if listing_data.get('vin'):
            confidence = min(1.0, confidence + 0.1)
        
        # Бонус за наличие фото
        images = listing_data.get('images', [])
        if len(images) > 5:
            confidence = min(1.0, confidence + 0.05)
        
        return round(confidence, 2)
    
    def create_listing(
        self,
        source: str,
        data: Dict[str, Any]
    ) -> CarListing:
        """
        Создание нормализованного объявления из сырых данных.
        
        Args:
            source: Источник данных (avito, autoru, drom)
            data: Сырые данные от парсера
            
        Returns:
            Нормализованный CarListing
        """
        # Нормализация основных полей
        normalized_data = {
            'external_id': data.get('external_id', data.get('id', '')),
            'source': source,
            'title': data.get('title', '').strip(),
            'brand': data.get('brand', '').strip(),
            'model': data.get('model', '').strip(),
            'generation': data.get('generation'),
            'price': self.normalize_price(str(data.get('price', 0))),
            'currency': data.get('currency', 'RUB'),
            'year': self.normalize_year(str(data.get('year', 0))),
            'mileage': self.normalize_mileage(str(data.get('mileage', 0))),
            'engine_volume': self.normalize_engine_volume(str(data.get('engine_volume', ''))),
            'engine_type': self.normalize_engine_type(str(data.get('engine_type', ''))),
            'transmission': self.normalize_transmission(str(data.get('transmission', ''))),
            'drive_type': self.normalize_drive_type(str(data.get('drive_type', ''))),
            'body_type': self.normalize_body_type(str(data.get('body_type', ''))),
            'color': data.get('color'),
            'vin': self.normalize_vin(str(data.get('vin', ''))),
            'owners_count': self._parse_int(data.get('owners_count')),
            'accidents_count': self._parse_int(data.get('accidents_count')),
            'location': data.get('location'),
            'dealer_name': data.get('dealer_name'),
            'url': data.get('url', ''),
            'images': data.get('images', []),
            'description': data.get('description', ''),
            'posted_date': self._parse_datetime(data.get('posted_date')),
        }
        
        # Расчет уверенности в данных
        normalized_data['data_confidence'] = self.calculate_confidence(normalized_data)
        
        return CarListing(**normalized_data)
    
    @staticmethod
    def _parse_int(value: Any) -> Optional[int]:
        """Парсинг целого числа из различных форматов"""
        if value is None:
            return None
        
        try:
            if isinstance(value, str):
                value = re.sub(r'[^\d]', '', value)
                return int(value) if value else None
            return int(value)
        except (ValueError, TypeError):
            return None
    
    @staticmethod
    def _parse_datetime(value: Any) -> Optional[datetime]:
        """Парсинг даты/времени из различных форматов"""
        if value is None:
            return None
        
        if isinstance(value, datetime):
            return value
        
        if isinstance(value, str):
            # Попытка распарсить различные форматы
            formats = [
                '%Y-%m-%d %H:%M:%S',
                '%Y-%m-%d',
                '%d.%m.%Y %H:%M',
                '%d.%m.%Y',
                '%d/%m/%Y',
            ]
            
            for fmt in formats:
                try:
                    return datetime.strptime(value, fmt)
                except ValueError:
                    continue
        
        return None


# Глобальный экземпляр нормализатора
normalizer = DataNormalizer()
