"""Модели данных предметной области."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import StrEnum
from typing import Any


class Tariff(StrEnum):
    """Доступные тарифы доставки."""

    STANDARD = "standard"
    EXPRESS = "express"
    ECONOMY = "economy"
    SAME_DAY = "same_day"
    INTERNATIONAL = "international"


class OrderStatus(StrEnum):
    """Статус заказа."""

    NEW = "NEW"


@dataclass(frozen=True, slots=True)
class DeliveryRequest:
    """Проверенные входные данные для расчёта."""

    weight: float
    distance: float
    tariff: Tariff
    fragile: bool = False
    promo: str = ""


@dataclass(frozen=True, slots=True)
class Quote:
    """Результат расчёта: цена в рублях и срок в днях."""

    price: float
    days: int


@dataclass(frozen=True, slots=True)
class Order:  # pylint: disable=too-many-instance-attributes
    """Оформленный заказ. Формат словаря совместим с orders.json из v1."""

    id: int
    tariff: Tariff
    weight: float
    distance: float
    fragile: bool
    promo: str
    price: float
    days: int
    status: OrderStatus = OrderStatus.NEW

    def to_dict(self) -> dict[str, Any]:
        """Сериализация в JSON-совместимый словарь."""
        data = asdict(self)
        data["tariff"] = self.tariff.value
        data["status"] = self.status.value
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Order:
        """Восстановление заказа из словаря (в том числе из файла v1)."""
        return cls(
            id=int(data["id"]),
            tariff=Tariff(data["tariff"]),
            weight=float(data["weight"]),
            distance=float(data["distance"]),
            fragile=bool(data["fragile"]),
            promo=str(data.get("promo", "")),
            price=float(data["price"]),
            days=int(data["days"]),
            status=OrderStatus(data.get("status", OrderStatus.NEW)),
        )
