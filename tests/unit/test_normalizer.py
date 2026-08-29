"""
Unit тесты для нормализатора данных.
"""
import pytest
from datetime import datetime

from app.utils.normalizer import DataNormalizer
from app.models.listing import TransmissionType, EngineType, DriveType


class TestPriceNormalization:
    """Тесты нормализации цены"""
    
    def test_simple_price(self):
        result = DataNormalizer.normalize_price("1500000")
        assert result == 1500000
    
    def test_price_with_spaces(self):
        result = DataNormalizer.normalize_price("1 500 000")
        assert result == 1500000
    
    def test_price_with_currency(self):
        result = DataNormalizer.normalize_price("1 500 000 ₽")
        assert result == 1500000
    
    def test_price_millions(self):
        result = DataNormalizer.normalize_price("1.5 млн")
        assert result == 1500000
    
    def test_price_thousands(self):
        result = DataNormalizer.normalize_price("1500 тыс")
        assert result == 1500000
    
    def test_invalid_price(self):
        result = DataNormalizer.normalize_price("invalid")
        assert result == 0
    
    def test_empty_price(self):
        result = DataNormalizer.normalize_price("")
        assert result == 0


class TestMileageNormalization:
    """Тесты нормализации пробега"""
    
    def test_simple_mileage(self):
        result = DataNormalizer.normalize_mileage("150000")
        assert result == 150000
    
    def test_mileage_with_km(self):
        result = DataNormalizer.normalize_mileage("150 000 км")
        assert result == 150000
    
    def test_mileage_thousands(self):
        result = DataNormalizer.normalize_mileage("150 тыс км")
        assert result == 150000
    
    def test_invalid_mileage(self):
        result = DataNormalizer.normalize_mileage("invalid")
        assert result == 0


class TestYearNormalization:
    """Тесты нормализации года"""
    
    def test_valid_year(self):
        result = DataNormalizer.normalize_year("2020")
        assert result == 2020
    
    def test_year_in_text(self):
        result = DataNormalizer.normalize_year("Автомобиль 2020 года")
        assert result == 2020
    
    def test_old_year(self):
        result = DataNormalizer.normalize_year("1995")
        assert result == 1995
    
    def test_invalid_year(self):
        result = DataNormalizer.normalize_year("next year")
        assert result == 0


class TestEngineVolumeNormalization:
    """Тесты нормализации объема двигателя"""
    
    def test_volume_liters(self):
        result = DataNormalizer.normalize_engine_volume("2.0 л")
        assert result == 2.0
    
    def test_volume_cc(self):
        result = DataNormalizer.normalize_engine_volume("2000 см³")
        assert result == 2.0
    
    def test_invalid_volume(self):
        result = DataNormalizer.normalize_engine_volume("invalid")
        assert result is None


class TestTransmissionNormalization:
    """Тесты нормализации трансмиссии"""
    
    def setup_method(self):
        self.normalizer = DataNormalizer()
    
    def test_automatic_russian(self):
        result = self.normalizer.normalize_transmission("автомат")
        assert result == TransmissionType.AUTOMATIC
    
    def test_automatic_english(self):
        result = self.normalizer.normalize_transmission("automatic")
        assert result == TransmissionType.AUTOMATIC
    
    def test_manual_russian(self):
        result = self.normalizer.normalize_transmission("механика")
        assert result == TransmissionType.MANUAL
    
    def test_cvt_russian(self):
        result = self.normalizer.normalize_transmission("вариатор")
        assert result == TransmissionType.CVT
    
    def test_robot_russian(self):
        result = self.normalizer.normalize_transmission("робот")
        assert result == TransmissionType.ROBOT
    
    def test_unknown_transmission(self):
        result = self.normalizer.normalize_transmission("unknown")
        assert result is None


class TestVINNormalization:
    """Тесты нормализации VIN"""
    
    def test_valid_vin(self):
        result = DataNormalizer.normalize_vin("XTA21904050123456")
        assert result == "XTA21904050123456"
    
    def test_vin_lowercase(self):
        result = DataNormalizer.normalize_vin("xta21904050123456")
        assert result == "XTA21904050123456"
    
    def test_invalid_vin_length(self):
        result = DataNormalizer.normalize_vin("XTA219")
        assert result is None
    
    def test_invalid_vin_chars(self):
        result = DataNormalizer.normalize_vin("XTA2190405012345I")  # I не допускается
        assert result is None
    
    def test_empty_vin(self):
        result = DataNormalizer.normalize_vin("")
        assert result is None


class TestConfidenceCalculation:
    """Тесты расчета уверенности в данных"""
    
    def test_full_data(self):
        data = {
            'price': 1500000,
            'year': 2020,
            'brand': 'Toyota',
            'model': 'Camry',
            'mileage': 50000,
            'vin': 'XTA21904050123456',
            'engine_volume': 2.0,
            'transmission': 'automatic',
            'owners_count': 1,
            'description': 'Подробное описание автомобиля...',
            'images': ['img1.jpg'] * 10,
        }
        confidence = DataNormalizer.calculate_confidence(data)
        assert confidence > 0.8
    
    def test_minimal_data(self):
        data = {
            'price': 1500000,
            'brand': 'Toyota',
            'model': 'Camry',
        }
        confidence = DataNormalizer.calculate_confidence(data)
        assert confidence < 0.5
    
    def test_empty_data(self):
        data = {}
        confidence = DataNormalizer.calculate_confidence(data)
        assert confidence == 0.0
