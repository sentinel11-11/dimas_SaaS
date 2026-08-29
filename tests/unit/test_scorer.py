"""
Unit тесты для скоринга объявлений.
"""
import pytest
from datetime import datetime

from app.utils.scorer import CarScorer
from app.models.listing import CarListing, ListingStats


@pytest.fixture
def sample_listing():
    """Создание тестового объявления"""
    return CarListing(
        external_id="test123",
        source="avito",
        title="Toyota Camry 2020",
        brand="Toyota",
        model="Camry",
        price=2500000,
        year=2020,
        mileage=50000,
        vin="XTA21904050123456",
        owners_count=1,
        url="https://avito.ru/test123",
        images=["img1.jpg"] * 10,
        description="Отличный автомобиль в прекрасном состоянии. Один владелец. Полная сервисная история.",
    )


@pytest.fixture
def market_stats():
    """Создание тестовой статистики рынка"""
    stats = ListingStats()
    stats.avg_price = 2800000
    stats.min_price = 2200000
    stats.max_price = 3500000
    return stats


class TestCarScorer:
    """Тесты для CarScorer"""
    
    def test_scorer_initialization(self):
        scorer = CarScorer()
        assert scorer is not None
    
    def test_scorer_with_market_stats(self, market_stats):
        scorer = CarScorer(market_stats)
        assert scorer.market_stats == market_stats
    
    def test_score_calculation(self, sample_listing, market_stats):
        scorer = CarScorer(market_stats)
        score = scorer.calculate(sample_listing)
        
        assert isinstance(score, int)
        assert 0 <= score <= 100
    
    def test_score_breakdown(self, sample_listing, market_stats):
        scorer = CarScorer(market_stats)
        breakdown = scorer.get_score_breakdown(sample_listing)
        
        assert 'total_score' in breakdown
        assert 'price_score' in breakdown
        assert 'year_score' in breakdown
        assert 'mileage_score' in breakdown
    
    def test_price_score_below_market(self, sample_listing, market_stats):
        """Тест: цена ниже рынка должна давать высокий балл"""
        scorer = CarScorer(market_stats)
        score = scorer._score_price(sample_listing)
        
        # Цена 2.5M при средней 2.8M - это примерно 10% ниже
        assert score >= 70
    
    def test_price_score_above_market(self, market_stats):
        """Тест: цена выше рынка должна давать низкий балл"""
        listing = CarListing(
            external_id="test123",
            source="avito",
            title="Toyota Camry 2020",
            brand="Toyota",
            model="Camry",
            price=3500000,  # Значительно выше рынка
            year=2020,
            mileage=50000,
            url="https://avito.ru/test123",
        )
        
        scorer = CarScorer(market_stats)
        score = scorer._score_price(listing)
        
        assert score < 50
    
    def test_year_score_new_car(self, sample_listing):
        """Тест: новые автомобили получают высокий балл"""
        scorer = CarScorer()
        score = scorer._score_year(sample_listing)
        
        # 2020 год - должен быть достаточно высоким
        assert score >= 70
    
    def test_year_score_old_car(self):
        """Тест: старые автомобили получают низкий балл"""
        listing = CarListing(
            external_id="test123",
            source="avito",
            title="Old Car",
            brand="Lada",
            model="Vesta",
            price=500000,
            year=2000,  # Старый автомобиль
            mileage=200000,
            url="https://avito.ru/test123",
        )
        
        scorer = CarScorer()
        score = scorer._score_year(listing)
        
        assert score < 50
    
    def test_mileage_score_low(self, sample_listing):
        """Тест: низкий пробег получает высокий балл"""
        scorer = CarScorer()
        score = scorer._score_mileage(sample_listing)
        
        # 50000 км для 2020 года - это ниже среднего
        assert score >= 70
    
    def test_mileage_score_high(self):
        """Тест: высокий пробег получает низкий балл"""
        listing = CarListing(
            external_id="test123",
            source="avito",
            title="High Mileage Car",
            brand="Toyota",
            model="Camry",
            price=2000000,
            year=2020,
            mileage=200000,  # Высокий пробег
            url="https://avito.ru/test123",
        )
        
        scorer = CarScorer()
        score = scorer._score_mileage(listing)
        
        assert score < 60
    
    def test_owners_score_single(self, sample_listing):
        """Тест: один владелец - максимальный балл"""
        scorer = CarScorer()
        score = scorer._score_owners(sample_listing)
        
        assert score == 100
    
    def test_owners_score_multiple(self):
        """Тест: много владельцев - низкий балл"""
        listing = CarListing(
            external_id="test123",
            source="avito",
            title="Multi Owner Car",
            brand="Toyota",
            model="Camry",
            price=2000000,
            year=2020,
            mileage=50000,
            owners_count=5,  # Много владельцев
            url="https://avito.ru/test123",
        )
        
        scorer = CarScorer()
        score = scorer._score_owners(listing)
        
        assert score < 50
    
    def test_vin_score_present(self, sample_listing):
        """Тест: наличие VIN дает максимальный балл"""
        scorer = CarScorer()
        score = scorer._score_vin(sample_listing)
        
        assert score == 100
    
    def test_vin_score_absent(self):
        """Тест: отсутствие VIN дает 0 баллов"""
        listing = CarListing(
            external_id="test123",
            source="avito",
            title="No VIN Car",
            brand="Toyota",
            model="Camry",
            price=2000000,
            year=2020,
            mileage=50000,
            vin=None,  # Нет VIN
            url="https://avito.ru/test123",
        )
        
        scorer = CarScorer()
        score = scorer._score_vin(listing)
        
        assert score == 0
    
    def test_photo_score_many(self, sample_listing):
        """Тест: много фото - высокий балл"""
        scorer = CarScorer()
        score = scorer._score_photos(sample_listing)
        
        # 10 фото должно дать хороший балл
        assert score >= 70
    
    def test_photo_score_few(self):
        """Тест: мало фото - низкий балл"""
        listing = CarListing(
            external_id="test123",
            source="avito",
            title="Few Photos Car",
            brand="Toyota",
            model="Camry",
            price=2000000,
            year=2020,
            mileage=50000,
            url="https://avito.ru/test123",
            images=["img1.jpg"],  # Только одно фото
        )
        
        scorer = CarScorer()
        score = scorer._score_photos(listing)
        
        assert score < 50
    
    def test_description_score_long(self, sample_listing):
        """Тест: длинное описание - высокий балл"""
        scorer = CarScorer()
        score = scorer._score_description(sample_listing)
        
        assert score >= 50
    
    def test_description_score_empty(self):
        """Тест: пустое описание - низкий балл"""
        listing = CarListing(
            external_id="test123",
            source="avito",
            title="No Description Car",
            brand="Toyota",
            model="Camry",
            price=2000000,
            year=2020,
            mileage=50000,
            url="https://avito.ru/test123",
            description="",  # Пустое описание
        )
        
        scorer = CarScorer()
        score = scorer._score_description(listing)
        
        assert score < 20
    
    def test_total_score_bounds(self, sample_listing):
        """Тест: итоговый скоринг всегда в пределах 0-100"""
        scorer = CarScorer()
        
        for _ in range(10):
            score = scorer.calculate(sample_listing)
            assert 0 <= score <= 100
