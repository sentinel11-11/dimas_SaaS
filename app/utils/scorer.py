"""
Скоринг объявлений автомобилей.
Расчет оценки выгодности сделки от 0 до 100.
"""
from typing import Optional, List
from datetime import datetime
from loguru import logger

from app.models.listing import CarListing, ListingStats


class CarScorer:
    """
    Калькулятор скоринга объявлений.
    Оценивает выгодность сделки на основе различных факторов.
    """
    
    # Веса факторов скоринга
    WEIGHTS = {
        'price_below_market': 35,      # Цена ниже рыночной
        'year_bonus': 15,              # Свежий год выпуска
        'mileage_bonus': 15,           # Низкий пробег
        'owners_bonus': 10,            # Мало владельцев
        'vin_present': 10,             # Есть VIN
        'photo_count': 10,             # Много фото
        'description_quality': 5,      # Качественное описание
    }
    
    def __init__(self, market_stats: Optional[ListingStats] = None):
        """
        Инициализация скорера.
        
        Args:
            market_stats: Статистика по рынку для сравнения
        """
        self.market_stats = market_stats
    
    def set_market_stats(self, stats: ListingStats):
        """Установка статистики рынка"""
        self.market_stats = stats
    
    def calculate(self, listing: CarListing) -> int:
        """
        Расчет общего скоринга объявления.
        
        Args:
            listing: Объявление для оценки
            
        Returns:
            Score от 0 до 100
        """
        scores = {
            'price_below_market': self._score_price(listing),
            'year_bonus': self._score_year(listing),
            'mileage_bonus': self._score_mileage(listing),
            'owners_bonus': self._score_owners(listing),
            'vin_present': self._score_vin(listing),
            'photo_count': self._score_photos(listing),
            'description_quality': self._score_description(listing),
        }
        
        total_score = sum(
            scores[key] * weight / 100
            for key, weight in self.WEIGHTS.items()
        )
        
        return min(100, max(0, int(total_score)))
    
    def _score_price(self, listing: CarListing) -> int:
        """
        Оценка цены относительно рынка.
        Максимум 100 баллов за цену значительно ниже рынка.
        """
        if not self.market_stats or self.market_stats.avg_price == 0:
            # Если нет статистики рынка, используем эвристики
            return self._score_price_heuristic(listing)
        
        market_price = self.market_stats.avg_price
        if market_price == 0:
            return 50
        
        discount_ratio = (market_price - listing.price) / market_price
        
        if discount_ratio > 0.3:
            # Цена на 30%+ ниже рынка (подозрительно низкая)
            return 40
        elif discount_ratio > 0.2:
            # Цена на 20-30% ниже рынка (очень выгодно)
            return 100
        elif discount_ratio > 0.1:
            # Цена на 10-20% ниже рынка (выгодно)
            return 85
        elif discount_ratio > 0.05:
            # Цена на 5-10% ниже рынка (немного выгодно)
            return 70
        elif discount_ratio >= 0:
            # Цена в пределах рынка
            return 50
        elif discount_ratio > -0.1:
            # Цена на 0-10% выше рынка
            return 35
        else:
            # Цена значительно выше рынка
            return 20
    
    def _score_price_heuristic(self, listing: CarListing) -> int:
        """
        Эвристическая оценка цены без статистики рынка.
        Основана на возрасте и пробеге автомобиля.
        """
        current_year = datetime.now().year
        age = current_year - listing.year
        
        # Ожидаемая цена基于 возрасту (упрощенно)
        # Новые автомобили дороже, старые дешевле
        if age < 3:
            expected_depreciation = 0.15  # 15% в год для новых
        elif age < 7:
            expected_depreciation = 0.10  # 10% в год
        else:
            expected_depreciation = 0.07  # 7% в год для старых
        
        # Ожидаемый пробег (15000 км/год)
        expected_mileage = age * 15000
        
        # Корректировка на пробег
        mileage_factor = 1.0
        if listing.mileage > expected_mileage * 1.5:
            mileage_factor = 0.85
        elif listing.mileage < expected_mileage * 0.5:
            mileage_factor = 1.15
        
        # Базовая оценка
        base_score = 60
        
        if mileage_factor > 1.0:
            base_score += 15
        elif mileage_factor < 1.0:
            base_score -= 10
        
        return min(100, max(0, base_score))
    
    def _score_year(self, listing: CarListing) -> int:
        """
        Оценка года выпуска.
        Чем свежее автомобиль, тем выше балл.
        """
        current_year = datetime.now().year
        age = current_year - listing.year
        
        if age <= 1:
            return 100
        elif age <= 3:
            return 90
        elif age <= 5:
            return 80
        elif age <= 7:
            return 70
        elif age <= 10:
            return 60
        elif age <= 15:
            return 50
        elif age <= 20:
            return 40
        else:
            return 30
    
    def _score_mileage(self, listing: CarListing) -> int:
        """
        Оценка пробега.
        Чем меньше пробег, тем выше балл.
        """
        current_year = datetime.now().year
        age = current_year - listing.year
        
        # Ожидаемый средний пробег: 15000 км/год
        expected_mileage = age * 15000
        
        if expected_mileage == 0:
            expected_mileage = 15000
        
        mileage_ratio = listing.mileage / expected_mileage
        
        if mileage_ratio < 0.3:
            # Пробег менее 30% от ожидаемого (очень низкий)
            return 100
        elif mileage_ratio < 0.5:
            # Пробег 30-50% от ожидаемого (низкий)
            return 90
        elif mileage_ratio < 0.7:
            # Пробег 50-70% от ожидаемого (ниже среднего)
            return 80
        elif mileage_ratio < 1.0:
            # Пробег ниже среднего
            return 70
        elif mileage_ratio < 1.3:
            # Пробег в пределах нормы
            return 60
        elif mileage_ratio < 1.5:
            # Пробег выше среднего
            return 50
        elif mileage_ratio < 2.0:
            # Высокий пробег
            return 40
        else:
            # Очень высокий пробег
            return 30
    
    def _score_owners(self, listing: CarListing) -> int:
        """
        Оценка количества владельцев.
        Чем меньше владельцев, тем лучше.
        """
        owners = listing.owners_count
        
        if owners is None:
            return 50  # Нет данных
        
        if owners == 0 or owners == 1:
            return 100
        elif owners == 2:
            return 80
        elif owners == 3:
            return 60
        elif owners == 4:
            return 40
        else:
            return 20
    
    def _score_vin(self, listing: CarListing) -> int:
        """
        Оценка наличия VIN номера.
        Наличие VIN повышает доверие к объявлению.
        """
        if listing.vin:
            return 100
        else:
            return 0
    
    def _score_photos(self, listing: CarListing) -> int:
        """
        Оценка количества фотографий.
        """
        photo_count = len(listing.images)
        
        if photo_count >= 20:
            return 100
        elif photo_count >= 15:
            return 90
        elif photo_count >= 10:
            return 80
        elif photo_count >= 7:
            return 70
        elif photo_count >= 5:
            return 60
        elif photo_count >= 3:
            return 50
        elif photo_count >= 1:
            return 40
        else:
            return 10
    
    def _score_description(self, listing: CarListing) -> int:
        """
        Оценка качества описания.
        Основана на длине и наличии ключевых слов.
        """
        description = listing.description.strip()
        
        if not description:
            return 10
        
        word_count = len(description.split())
        
        if word_count >= 200:
            return 100
        elif word_count >= 100:
            return 85
        elif word_count >= 50:
            return 70
        elif word_count >= 20:
            return 55
        else:
            return 40
    
    def get_score_breakdown(self, listing: CarListing) -> dict:
        """
        Получение детальной разбивки скоринга по факторам.
        
        Returns:
            Словарь с оценками по каждому фактору
        """
        return {
            'price_score': self._score_price(listing),
            'price_weight': self.WEIGHTS['price_below_market'],
            'year_score': self._score_year(listing),
            'year_weight': self.WEIGHTS['year_bonus'],
            'mileage_score': self._score_mileage(listing),
            'mileage_weight': self.WEIGHTS['mileage_bonus'],
            'owners_score': self._score_owners(listing),
            'owners_weight': self.WEIGHTS['owners_bonus'],
            'vin_score': self._score_vin(listing),
            'vin_weight': self.WEIGHTS['vin_present'],
            'photos_score': self._score_photos(listing),
            'photos_weight': self.WEIGHTS['photo_count'],
            'description_score': self._score_description(listing),
            'description_weight': self.WEIGHTS['description_quality'],
            'total_score': self.calculate(listing),
        }


# Глобальный экземпляр скорера
scorer = CarScorer()
