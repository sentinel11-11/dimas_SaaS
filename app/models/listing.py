"""
Модели данных для объявлений автомобилей.
Использует Pydantic для валидации и сериализации.
"""
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from datetime import datetime
from dataclasses import dataclass, asdict
from enum import Enum


class TransmissionType(str, Enum):
    """Типы трансмиссии"""
    AUTOMATIC = "automatic"
    MANUAL = "manual"
    CVT = "cvt"
    ROBOT = "robot"
    UNKNOWN = "unknown"


class EngineType(str, Enum):
    """Типы двигателя"""
    PETROL = "petrol"
    DIESEL = "diesel"
    ELECTRIC = "electric"
    HYBRID = "hybrid"
    GAS = "gas"
    UNKNOWN = "unknown"


class DriveType(str, Enum):
    """Типы привода"""
    FWD = "fwd"  # Передний
    RWD = "rwd"  # Задний
    AWD = "awd"  # Полный
    UNKNOWN = "unknown"


class CarListing(BaseModel):
    """
    Основная модель объявления автомобиля.
    Используется для нормализации данных со всех площадок.
    """
    # Идентификаторы
    external_id: str = Field(..., description="Внешний ID объявления")
    source: str = Field(..., description="Источник (avito, autoru, drom)")
    
    # Основная информация
    title: str = Field(..., min_length=5, max_length=200)
    brand: str = Field(..., min_length=2, max_length=50)
    model: str = Field(..., min_length=2, max_length=100)
    generation: Optional[str] = Field(None, max_length=100)
    
    # Цена
    price: int = Field(..., gt=0, description="Цена в рублях")
    currency: str = Field(default="RUB", pattern="^(RUB|USD|EUR)$")
    
    # Технические характеристики
    year: int = Field(..., ge=1950, le=datetime.now().year + 1)
    mileage: int = Field(..., ge=0, description="Пробег в км")
    engine_volume: Optional[float] = Field(None, gt=0, le=10.0)
    engine_type: Optional[EngineType] = None
    transmission: Optional[TransmissionType] = None
    drive_type: Optional[DriveType] = None
    
    # Кузов
    body_type: Optional[str] = Field(None, max_length=50)
    color: Optional[str] = Field(None, max_length=30)
    
    # История
    vin: Optional[str] = Field(None, min_length=17, max_length=17)
    owners_count: Optional[int] = Field(None, ge=0, le=10)
    accidents_count: Optional[int] = Field(None, ge=0)
    
    # Местоположение и продавец
    location: Optional[str] = Field(None, max_length=200)
    dealer_name: Optional[str] = Field(None, max_length=200)
    
    # URL и медиа
    url: str = Field(..., pattern="^https?://")
    images: List[str] = Field(default_factory=list)
    description: str = Field(default="", max_length=10000)
    
    # Метаданные
    posted_date: Optional[datetime] = None
    updated_date: Optional[datetime] = None
    data_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    
    # Поля для аналитики
    score: Optional[int] = Field(None, ge=0, le=100)
    probability: Optional[float] = Field(None, ge=0.0, le=1.0)
    
    @field_validator('data_confidence')
    @classmethod
    def set_default_confidence(cls, v: float) -> float:
        return v if v > 0 else 0.5
    
    def to_dict(self) -> dict:
        """Конвертация в словарь"""
        return self.model_dump()
    
    def to_json(self) -> str:
        """Конвертация в JSON строку"""
        return self.model_dump_json()
    
    @classmethod
    def from_dict(cls, data: dict) -> 'CarListing':
        """Создание из словаря"""
        return cls(**data)


@dataclass
class SearchFilters:
    """
    Фильтры для поиска объявлений.
    Используется как dataclass для простоты.
    """
    brand: Optional[str] = None
    model: Optional[str] = None
    region: Optional[str] = None
    price_min: Optional[int] = None
    price_max: Optional[int] = None
    year_min: Optional[int] = None
    year_max: Optional[int] = None
    mileage_max: Optional[int] = None
    body_types: Optional[List[str]] = None
    transmission: Optional[TransmissionType] = None
    drive_type: Optional[DriveType] = None
    engine_type: Optional[EngineType] = None
    owners_max: Optional[int] = None
    with_vin: bool = False
    
    def validate(self) -> bool:
        """Валидация фильтров"""
        if self.price_min and self.price_max:
            if self.price_min > self.price_max:
                raise ValueError("price_min cannot be greater than price_max")
        
        if self.year_min and self.year_max:
            if self.year_min > self.year_max:
                raise ValueError("year_min cannot be greater than year_max")
        
        current_year = datetime.now().year
        if self.year_min and self.year_min < 1950:
            raise ValueError("year_min must be >= 1950")
        if self.year_max and self.year_max > current_year + 1:
            raise ValueError(f"year_max cannot be greater than {current_year + 1}")
        
        return True
    
    def to_dict(self) -> dict:
        """Конвертация в словарь, исключая None значения"""
        return {k: v for k, v in asdict(self).items() if v is not None}


class ListingStats(BaseModel):
    """Статистика по объявлениям"""
    total_count: int = 0
    avg_price: float = 0.0
    min_price: int = 0
    max_price: int = 0
    avg_year: float = 0.0
    avg_mileage: float = 0.0
    brands_distribution: dict = Field(default_factory=dict)
    models_distribution: dict = Field(default_factory=dict)
    
    def update(self, listings: List[CarListing]) -> 'ListingStats':
        """Обновление статистики на основе списка объявлений"""
        if not listings:
            return self
        
        self.total_count = len(listings)
        prices = [l.price for l in listings]
        years = [l.year for l in listings]
        mileages = [l.mileage for l in listings]
        
        self.avg_price = sum(prices) / len(prices)
        self.min_price = min(prices)
        self.max_price = max(prices)
        self.avg_year = sum(years) / len(years)
        self.avg_mileage = sum(mileages) / len(mileages)
        
        # Распределение по брендам
        brands = {}
        models = {}
        for listing in listings:
            brands[listing.brand] = brands.get(listing.brand, 0) + 1
            model_key = f"{listing.brand} {listing.model}"
            models[model_key] = models.get(model_key, 0) + 1
        
        self.brands_distribution = brands
        self.models_distribution = models
        
        return self
