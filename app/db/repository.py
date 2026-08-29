"""
Модуль работы с базой данных SQLite.
Сохранение и загрузка объявлений автомобилей.
"""
import sqlite3
from typing import Optional, List, Dict, Any
from pathlib import Path
from datetime import datetime
from loguru import logger

from app.models.listing import CarListing
from app.config.settings import settings


class Database:
    """
    Класс для работы с базой данных SQLite.
    Поддерживает сохранение, обновление и поиск объявлений.
    """
    
    def __init__(self, db_path: Optional[str] = None):
        """
        Инициализация подключения к базе данных.
        
        Args:
            db_path: Путь к файлу базы данных
        """
        self.db_path = db_path or settings.database.sync_database_url.replace("sqlite:///", "")
        self._ensure_db_directory()
        self._create_tables()
    
    def _ensure_db_directory(self):
        """Создание директории для базы данных если не существует"""
        db_path = Path(self.db_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
    
    def _get_connection(self) -> sqlite3.Connection:
        """Получение подключения к базе данных"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def _create_tables(self):
        """Создание таблиц базы данных"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Таблица объявлений
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS listings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                external_id TEXT NOT NULL,
                source TEXT NOT NULL,
                title TEXT NOT NULL,
                brand TEXT NOT NULL,
                model TEXT NOT NULL,
                generation TEXT,
                price INTEGER NOT NULL,
                currency TEXT DEFAULT 'RUB',
                year INTEGER NOT NULL,
                mileage INTEGER NOT NULL,
                engine_volume REAL,
                engine_type TEXT,
                transmission TEXT,
                drive_type TEXT,
                body_type TEXT,
                color TEXT,
                vin TEXT,
                owners_count INTEGER,
                accidents_count INTEGER,
                location TEXT,
                dealer_name TEXT,
                url TEXT NOT NULL UNIQUE,
                images TEXT,
                description TEXT,
                posted_date TIMESTAMP,
                updated_date TIMESTAMP,
                data_confidence REAL DEFAULT 0.5,
                score INTEGER,
                probability REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active BOOLEAN DEFAULT 1
            )
        """)
        
        # Индексы для ускорения поиска
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_listings_brand ON listings(brand)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_listings_model ON listings(model)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_listings_price ON listings(price)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_listings_year ON listings(year)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_listings_source ON listings(source)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_listings_vin ON listings(vin)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_listings_created_at ON listings(created_at)
        """)
        
        conn.commit()
        conn.close()
        logger.debug(f"Database tables created at {self.db_path}")
    
    def save_listing(self, listing: CarListing) -> bool:
        """
        Сохранение объявления в базу данных.
        Если объявление с таким URL уже существует, обновляет его.
        
        Args:
            listing: Объявление для сохранения
            
        Returns:
            True если успешно сохранено/обновлено
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                INSERT INTO listings (
                    external_id, source, title, brand, model, generation,
                    price, currency, year, mileage, engine_volume, engine_type,
                    transmission, drive_type, body_type, color, vin, owners_count,
                    accidents_count, location, dealer_name, url, images,
                    description, posted_date, data_confidence, score, probability,
                    updated_date
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 
                         ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(url) DO UPDATE SET
                    price = excluded.price,
                    updated_date = excluded.updated_date,
                    score = excluded.score,
                    is_active = 1
            """, (
                listing.external_id,
                listing.source,
                listing.title,
                listing.brand,
                listing.model,
                listing.generation,
                listing.price,
                listing.currency,
                listing.year,
                listing.mileage,
                listing.engine_volume,
                listing.engine_type.value if listing.engine_type else None,
                listing.transmission.value if listing.transmission else None,
                listing.drive_type.value if listing.drive_type else None,
                listing.body_type,
                listing.color,
                listing.vin,
                listing.owners_count,
                listing.accidents_count,
                listing.location,
                listing.dealer_name,
                listing.url,
                ','.join(listing.images),
                listing.description,
                listing.posted_date,
                listing.data_confidence,
                listing.score,
                listing.probability,
                datetime.now()
            ))
            
            conn.commit()
            logger.debug(f"Saved listing: {listing.brand} {listing.model} - {listing.price} ₽")
            return True
            
        except sqlite3.IntegrityError as e:
            logger.error(f"Integrity error saving listing: {e}")
            return False
        except Exception as e:
            logger.error(f"Error saving listing: {e}")
            return False
        finally:
            conn.close()
    
    def save_listings(self, listings: List[CarListing]) -> int:
        """
        Массовое сохранение объявлений.
        
        Args:
            listings: Список объявлений для сохранения
            
        Returns:
            Количество успешно сохраненных объявлений
        """
        saved_count = 0
        for listing in listings:
            if self.save_listing(listing):
                saved_count += 1
        
        logger.info(f"Saved {saved_count}/{len(listings)} listings")
        return saved_count
    
    def get_listing_by_url(self, url: str) -> Optional[CarListing]:
        """
        Получение объявления по URL.
        
        Args:
            url: URL объявления
            
        Returns:
            CarListing или None если не найдено
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM listings WHERE url = ?", (url,))
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            return None
        
        return self._row_to_listing(row)
    
    def get_listing_by_external_id(self, external_id: str, source: str) -> Optional[CarListing]:
        """
        Получение объявления по внешнему ID и источнику.
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT * FROM listings WHERE external_id = ? AND source = ?",
            (external_id, source)
        )
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            return None
        
        return self._row_to_listing(row)
    
    def search_listings(
        self,
        brand: Optional[str] = None,
        model: Optional[str] = None,
        price_min: Optional[int] = None,
        price_max: Optional[int] = None,
        year_min: Optional[int] = None,
        year_max: Optional[int] = None,
        score_min: Optional[int] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[CarListing]:
        """
        Поиск объявлений по фильтрам.
        
        Args:
            brand: Марка автомобиля
            model: Модель автомобиля
            price_min: Минимальная цена
            price_max: Максимальная цена
            year_min: Минимальный год выпуска
            year_max: Максимальный год выпуска
            score_min: Минимальный скоринг
            limit: Лимит результатов
            offset: Смещение
            
        Returns:
            Список объявлений
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        query = "SELECT * FROM listings WHERE is_active = 1"
        params = []
        
        if brand:
            query += " AND brand = ?"
            params.append(brand)
        
        if model:
            query += " AND model = ?"
            params.append(model)
        
        if price_min:
            query += " AND price >= ?"
            params.append(price_min)
        
        if price_max:
            query += " AND price <= ?"
            params.append(price_max)
        
        if year_min:
            query += " AND year >= ?"
            params.append(year_min)
        
        if year_max:
            query += " AND year <= ?"
            params.append(year_max)
        
        if score_min:
            query += " AND score >= ?"
            params.append(score_min)
        
        query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        
        return [self._row_to_listing(row) for row in rows]
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Получение статистики по базе данных.
        
        Returns:
            Словарь со статистикой
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        stats = {}
        
        # Общее количество
        cursor.execute("SELECT COUNT(*) FROM listings WHERE is_active = 1")
        stats['total_count'] = cursor.fetchone()[0]
        
        # Средняя цена
        cursor.execute("SELECT AVG(price) FROM listings WHERE is_active = 1")
        stats['avg_price'] = cursor.fetchone()[0] or 0
        
        # Минимальная цена
        cursor.execute("SELECT MIN(price) FROM listings WHERE is_active = 1")
        stats['min_price'] = cursor.fetchone()[0] or 0
        
        # Максимальная цена
        cursor.execute("SELECT MAX(price) FROM listings WHERE is_active = 1")
        stats['max_price'] = cursor.fetchone()[0] or 0
        
        # Распределение по источникам
        cursor.execute("""
            SELECT source, COUNT(*) as count 
            FROM listings 
            WHERE is_active = 1 
            GROUP BY source
        """)
        stats['by_source'] = {row['source']: row['count'] for row in cursor.fetchall()}
        
        # Распределение по брендам
        cursor.execute("""
            SELECT brand, COUNT(*) as count 
            FROM listings 
            WHERE is_active = 1 
            GROUP BY brand 
            ORDER BY count DESC 
            LIMIT 10
        """)
        stats['top_brands'] = {row['brand']: row['count'] for row in cursor.fetchall()}
        
        conn.close()
        return stats
    
    def _row_to_listing(self, row: sqlite3.Row) -> CarListing:
        """
        Конвертация строки результата запроса в CarListing.
        """
        images_str = row['images'] or ''
        images = images_str.split(',') if images_str else []
        
        return CarListing(
            external_id=row['external_id'],
            source=row['source'],
            title=row['title'],
            brand=row['brand'],
            model=row['model'],
            generation=row['generation'],
            price=row['price'],
            currency=row['currency'],
            year=row['year'],
            mileage=row['mileage'],
            engine_volume=row['engine_volume'],
            engine_type=row['engine_type'],
            transmission=row['transmission'],
            drive_type=row['drive_type'],
            body_type=row['body_type'],
            color=row['color'],
            vin=row['vin'],
            owners_count=row['owners_count'],
            accidents_count=row['accidents_count'],
            location=row['location'],
            dealer_name=row['dealer_name'],
            url=row['url'],
            images=images,
            description=row['description'] or '',
            posted_date=row['posted_date'],
            updated_date=row['updated_date'],
            data_confidence=row['data_confidence'] or 0.5,
            score=row['score'],
            probability=row['probability'],
        )
    
    def close(self):
        """Закрытие подключения к базе данных"""
        logger.info("Database connection closed")


# Глобальный экземпляр базы данных
db = Database()
