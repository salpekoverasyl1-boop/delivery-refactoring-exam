"""Расчёт итоговой цены. Надбавки и скидки описаны один раз, а не в каждой ветке тарифа."""

from __future__ import annotations

from collections.abc import Callable

from delivery.config import (
    FIRST_ORDER_DISCOUNT_RUB,
    FRAGILE_SURCHARGE_RATE,
    HEAVY_SURCHARGE_RUB,
    HEAVY_WEIGHT_THRESHOLD_KG,
    MIN_PRICE_RUB,
    PRICE_PRECISION,
    SALE10_RATE,
    SALE20_RATE,
)
from delivery.models import DeliveryRequest, Quote
from delivery.tariffs import get_tariff

PromoRule = Callable[[float], float]

# Диспетчеризация промокодов через словарь вместо if/elif.
PROMO_CODES: dict[str, PromoRule] = {
    "SALE10": lambda price: price * (1 - SALE10_RATE),
    "SALE20": lambda price: price * (1 - SALE20_RATE),
    "FIRST": lambda price: price - FIRST_ORDER_DISCOUNT_RUB,
}


def apply_fragile(price: float, fragile: bool) -> float:
    """Надбавка за хрупкий груз."""
    return price * (1 + FRAGILE_SURCHARGE_RATE) if fragile else price


def apply_heavy(price: float, weight: float) -> float:
    """Фиксированная надбавка за тяжёлую посылку."""
    return price + HEAVY_SURCHARGE_RUB if weight > HEAVY_WEIGHT_THRESHOLD_KG else price


def apply_promo(price: float, promo: str) -> float:
    """Скидка по промокоду через словарь PROMO_CODES."""
    if not promo:
        return price
    return PROMO_CODES[promo](price)


def calculate_quote(request: DeliveryRequest) -> Quote:
    """Итоговая цена и срок: тариф, надбавки, скидка, минимальная цена."""
    tariff = get_tariff(request.tariff)
    price = tariff.base_price(request.weight, request.distance)
    price = apply_fragile(price, request.fragile)
    price = apply_heavy(price, request.weight)
    price = apply_promo(price, request.promo)
    price = max(price, MIN_PRICE_RUB)
    return Quote(price=round(price, PRICE_PRECISION), days=tariff.delivery_days(request.distance))
