"""
Интеграционные тесты для полного пайплайна парсинга.
"""
import pytest
import asyncio

from app.models.listing import CarListing, SearchFilters
from app.utils.normalizer import DataNormalizer
from app.utils.scorer import CarScorer
from app.db.repository import Database


class TestIntegrationPipeline:
    """Интеграционные тесты полного пайплайна"""
    
    @pytest.fixture
    def test_db(self):
        """Создание тестовой базы данных"""
        db = Database(db_path="data/test_cars.db")
        yield db
        # Очистка после теста
        db.close()
    
    @pytest.fixture
    def sample_listing_data(self):
        """Тестовые данные для объявления"""
        return {
            'external_id': 'test_integration_001',
            'title': 'Toyota Camry 2020',
            'brand': 'Toyota',
            'model': 'Camry',
            'year': '2020',
            'price': '2 500 000 ₽',
            'mileage': '50 000 км',
            'vin': 'XTA21904050123456',
            'owners_count': '1',
            'url': 'https://avito.ru/test_integration_001',
            'images': ['img1.jpg', 'img2.jpg'],
            'description': 'Отличный автомобиль',
        }
    
    def test_normalization_pipeline(self, sample_listing_data):
        """Тест пайплайна нормализации"""
        normalizer = DataNormalizer()
        
        listing = normalizer.create_listing('avito', sample_listing_data)
        
        assert isinstance(listing, CarListing)
        assert listing.brand == 'Toyota'
        assert listing.model == 'Camry'
        assert listing.year == 2020
        assert listing.price == 2500000
        assert listing.mileage == 50000
        assert listing.vin == 'XTA21904050123456'
        assert listing.data_confidence > 0
    
    def test_scoring_pipeline(self, sample_listing_data):
        """Тест пайплайна скоринга"""
        normalizer = DataNormalizer()
        scorer = CarScorer()
        
        listing = normalizer.create_listing('avito', sample_listing_data)
        score = scorer.calculate(listing)
        
        assert isinstance(score, int)
        assert 0 <= score <= 100
        
        breakdown = scorer.get_score_breakdown(listing)
        assert 'total_score' in breakdown
        assert breakdown['total_score'] == score
    
    def test_database_save_pipeline(self, test_db, sample_listing_data):
        """Тест сохранения в базу данных"""
        normalizer = DataNormalizer()
        listing = normalizer.create_listing('avito', sample_listing_data)
        
        result = test_db.save_listing(listing)
        assert result is True
        
        retrieved = test_db.get_listing_by_url(listing.url)
        assert retrieved is not None
        assert retrieved.external_id == listing.external_id
        assert retrieved.brand == listing.brand
    
    def test_full_pipeline(self, test_db, sample_listing_data):
        """Тест полного пайплайна: нормализация -> скоринг -> сохранение"""
        # Нормализация
        normalizer = DataNormalizer()
        listing = normalizer.create_listing('avito', sample_listing_data)
        
        # Скоринг
        scorer = CarScorer()
        score = scorer.calculate(listing)
        listing.score = score
        
        # Сохранение
        result = test_db.save_listing(listing)
        assert result is True
        
        # Поиск
        found_listings = test_db.search_listings(
            brand='Toyota',
            model='Camry',
            score_min=0
        )
        
        assert len(found_listings) >= 1
        assert found_listings[0].score == score
    
    def test_search_filters(self, test_db, sample_listing_data):
        """Тест поиска с фильтрами"""
        normalizer = DataNormalizer()
        
        # Создаем несколько объявлений
        listings_data = [
            {**sample_listing_data, 'external_id': 'test_001', 'price': '2 000 000 ₽'},
            {**sample_listing_data, 'external_id': 'test_002', 'price': '2 500 000 ₽'},
            {**sample_listing_data, 'external_id': 'test_003', 'price': '3 000 000 ₽'},
        ]
        
        for data in listings_data:
            listing = normalizer.create_listing('avito', data)
            test_db.save_listing(listing)
        
        # Поиск по цене
        results = test_db.search_listings(price_min=2200000, price_max=2800000)
        
        assert len(results) == 1
        assert results[0].price == 2500000
    
    def test_stats_calculation(self, test_db, sample_listing_data):
        """Тест расчета статистики"""
        normalizer = DataNormalizer()
        
        # Создаем несколько объявлений
        for i in range(5):
            data = {
                **sample_listing_data,
                'external_id': f'stats_test_{i}',
                'price': f'{2000000 + i * 100000} ₽',
                'url': f'https://avito.ru/stats_test_{i}'
            }
            listing = normalizer.create_listing('avito', data)
            test_db.save_listing(listing)
        
        stats = test_db.get_stats()
        
        assert stats['total_count'] >= 5
        assert stats['avg_price'] > 0
        assert 'by_source' in stats
        assert 'top_brands' in stats
    
    def test_duplicate_prevention(self, test_db, sample_listing_data):
        """Тест предотвращения дубликатов"""
        normalizer = DataNormalizer()
        
        listing = normalizer.create_listing('avito', sample_listing_data)
        
        # Сохраняем дважды
        result1 = test_db.save_listing(listing)
        result2 = test_db.save_listing(listing)
        
        assert result1 is True
        assert result2 is True  # Должно обновить запись, а не создать новую
        
        # Проверяем что запись одна
        results = test_db.search_listings(brand='Toyota', model='Camry')
        count = len([r for r in results if r.external_id == 'test_integration_001'])
        assert count == 1


@pytest.mark.asyncio
class TestAsyncParserIntegration:
    """Асинхронные интеграционные тесты"""
    
    async def test_http_client_basic(self):
        """Тест HTTP клиента"""
        from app.utils.http_client import HTTPClient
        
        async with HTTPClient(
            base_url="https://httpbin.org",
            delay=0.5,
            max_retries=2
        ) as client:
            response = await client.get("/get")
            
            # Если сервис доступен, проверяем ответ
            if response:
                assert "httpbin" in response or response.startswith('{')
    
    async def test_filters_validation(self):
        """Тест валидации фильтров"""
        from app.models.listing import SearchFilters
        
        filters = SearchFilters(
            brand="toyota",
            price_min=1000000,
            price_max=3000000,
            year_min=2018,
            year_max=2022
        )
        
        assert filters.validate() is True
        
        # Невалидные фильтры
        invalid_filters = SearchFilters(
            price_min=3000000,
            price_max=1000000  # min > max
        )
        
        with pytest.raises(ValueError):
            invalid_filters.validate()
