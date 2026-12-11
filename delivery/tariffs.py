"""Тарифы доставки: паттерн «Стратегия».

Каждый тариф знает свою базовую цену, срок доставки и собственные лимиты.
Вместо цепочки if/elif из v1 тариф выбирается по словарю TARIFFS.
"""

from __future__ import annotations

from dataclasses import dataclass

from delivery.config import MAX_WEIGHT_KG
from delivery.models import Tariff


@dataclass(frozen=True, slots=True)
class TariffStrategy:  # pylint: disable=too-many-instance-attributes
    """Линейный тариф: fixed + per_kg * вес + per_km * расстояние, умноженное на multiplier."""

    fixed: float
    per_kg: float
    per_km: float
    base_days: int
    km_per_extra_day: float | None = None
    multiplier: float = 1.0
    max_weight: float = MAX_WEIGHT_KG
    max_distance: float | None = None

    def base_price(self, weight: float, distance: float) -> float:
        """Цена до надбавок и скидок."""
        return (self.fixed + self.per_kg * weight + self.per_km * distance) * self.multiplier

    def delivery_days(self, distance: float) -> int:
        """Срок доставки в днях."""
        if self.km_per_extra_day is None:
            return self.base_days
        return self.base_days + int(distance // self.km_per_extra_day)


TARIFFS: dict[Tariff, TariffStrategy] = {
    Tariff.STANDARD: TariffStrategy(
        fixed=300, per_kg=15, per_km=2, base_days=3, km_per_extra_day=500
    ),
    Tariff.EXPRESS: TariffStrategy(
        fixed=300, per_kg=15, per_km=2, base_days=1, km_per_extra_day=1000, multiplier=1.8
    ),
    Tariff.ECONOMY: TariffStrategy(
        fixed=200, per_kg=10, per_km=1.5, base_days=7, km_per_extra_day=300
    ),
    Tariff.SAME_DAY: TariffStrategy(fixed=500, per_kg=20, per_km=5, base_days=0, max_distance=50),
    Tariff.INTERNATIONAL: TariffStrategy(
        fixed=1500, per_kg=40, per_km=3, base_days=14, max_weight=30
    ),
}


def get_tariff(tariff: Tariff) -> TariffStrategy:
    """Стратегия расчёта для тарифа."""
    return TARIFFS[tariff]
