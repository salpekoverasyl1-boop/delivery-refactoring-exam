"""Бизнес-константы сервиса. Раньше были «магическими числами» внутри расчётов."""

from typing import Final

# Общие лимиты посылки
MAX_WEIGHT_KG: Final = 50.0
MAX_DISTANCE_KM: Final = 5000.0

# Надбавки и ограничения цены
FRAGILE_SURCHARGE_RATE: Final = 0.2
HEAVY_WEIGHT_THRESHOLD_KG: Final = 20.0
HEAVY_SURCHARGE_RUB: Final = 500.0
MIN_PRICE_RUB: Final = 250.0
PRICE_PRECISION: Final = 2

# Промокоды
SALE10_RATE: Final = 0.1
SALE20_RATE: Final = 0.2
FIRST_ORDER_DISCOUNT_RUB: Final = 300.0

# Хранилище по умолчанию (переопределяется переменной окружения DELIVERY_DB)
DEFAULT_DB_PATH: Final = "orders.json"
