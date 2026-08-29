# Car Parser SaaS - Парсер автомобильных объявлений

MVP SaaS-платформы для парсинга и анализа автомобильных объявлений с российских площадок: Avito, Auto.ru, Drom.ru.

## 🚀 Возможности

- **Парсинг объявлений** с Avito, Auto.ru, Drom.ru
- **Нормализация данных** к единому формату
- **Оценка выгодности сделок** (скоринг 0-100)
- **Расчет вероятности** выгодной покупки
- **Сохранение в базу данных** SQLite
- **Логирование** с ротацией файлов
- **Гибкая конфигурация** через .env и config.py

## 📁 Структура проекта

```
/workspace
├── app/
│   ├── parsers/          # Парсеры площадок
│   │   ├── avito/        # Avito parser
│   │   ├── autoru/       # Auto.ru parser
│   │   └── drom/         # Drom.ru parser
│   ├── models/           # Модели данных (Pydantic/dataclass)
│   ├── utils/            # Утилиты (нормализация, скоринг)
│   ├── db/               # Работа с базой данных
│   └── config/           # Конфигурация
├── tests/
│   ├── unit/             # Unit-тесты
│   └── integration/      # Интеграционные тесты
├── data/                 # Файлы данных (SQLite DB)
├── logs/                 # Логи приложения
├── .env                  # Переменные окружения
├── .env.example          # Пример переменных окружения
├── requirements.txt      # Зависимости Python
└── README.md             # Документация
```

## 🛠️ Установка

### 1. Клонирование репозитория

```bash
git clone <repository-url>
cd car-parser-saas
```

### 2. Создание виртуального окружения

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# или
venv\Scripts\activate     # Windows
```

### 3. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 4. Настройка окружения

```bash
cp .env.example .env
# Отредактируйте .env и укажите ваши настройки
```

### 5. Запуск Playwright (для Auto.ru)

```bash
playwright install
```

## ⚙️ Конфигурация

### Переменные окружения (.env)

```env
# База данных
DATABASE_URL=sqlite:///data/cars.db

# Логирование
LOG_LEVEL=INFO
LOG_FILE=logs/app.log

# Avito
AVITO_BASE_URL=https://www.avito.ru
AVITO_MAX_PAGES=3
AVITO_REQUEST_DELAY=1.0

# Auto.ru
AUTORU_BASE_URL=https://auto.ru
AUTORU_USE_PLAYWRIGHT=true

# Drom
DROM_BASE_URL=https://drom.ru
DROM_REQUEST_DELAY=2.0

# API ключи (если требуются)
API_KEY=your_api_key_here
```

## 📖 Использование

### Пример парсинга Avito

```python
from app.parsers.avito.parser import AvitoParser
from app.config.settings import settings

parser = AvitoParser()
listings = parser.search(
    brand="toyota",
    model="camry",
    region="moscow",
    price_min=1000000,
    price_max=3000000,
    year_min=2018
)

for listing in listings:
    print(f"{listing.brand} {listing.model} - {listing.price} ₽")
```

### Оценка выгодности сделки

```python
from app.utils.scorer import CarScorer

scorer = CarScorer()
score = scorer.calculate(listing)
print(f"Скоринг объявления: {score}/100")
```

## 🧪 Тестирование

### Unit-тесты

```bash
pytest tests/unit/ -v
```

### Интеграционные тесты

```bash
pytest tests/integration/ -v
```

### Запуск всех тестов

```bash
pytest tests/ -v --cov=app
```

## 📊 Модели данных

### CarListing (основная модель)

```python
@dataclass
class CarListing:
    external_id: str
    title: str
    price: int
    currency: str
    year: int
    mileage: int
    brand: str
    model: str
    generation: Optional[str]
    engine_volume: Optional[float]
    engine_type: Optional[str]
    transmission: Optional[str]
    drive_type: Optional[str]
    body_type: Optional[str]
    color: Optional[str]
    vin: Optional[str]
    owners_count: Optional[int]
    accidents_count: Optional[int]
    location: Optional[str]
    dealer_name: Optional[str]
    url: str
    images: List[str]
    description: str
    posted_date: Optional[datetime]
    data_confidence: float
```

## 🔒 Безопасность

- Все чувствительные данные вынесены в `.env`
- Валидация входных параметров через Pydantic
- Обработка ошибок HTTP (429, 500, 503)
- Rate limiting запросов
- Ротация лог-файлов

## 📝 Лицензия

MIT License

## 🤝 Contributing

1. Fork репозиторий
2. Создайте feature branch (`git checkout -b feature/amazing-feature`)
3. Commit изменения (`git commit -m 'Add amazing feature'`)
4. Push в branch (`git push origin feature/amazing-feature`)
5. Откройте Pull Request
