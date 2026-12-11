"""Сервисный слой: сценарии использования без ввода-вывода."""

from __future__ import annotations

from delivery.models import DeliveryRequest, Order, OrderStatus, Quote
from delivery.pricing import calculate_quote
from delivery.storage import OrderRepository


class DeliveryService:
    """Расчёт стоимости и оформление заказов поверх любого OrderRepository."""

    def __init__(self, repository: OrderRepository) -> None:
        self._repository = repository

    def quote(self, request: DeliveryRequest) -> Quote:
        """Рассчитать стоимость без сохранения."""
        return calculate_quote(request)

    def place_order(self, request: DeliveryRequest) -> Order:
        """Рассчитать стоимость и сохранить новый заказ."""
        quote = calculate_quote(request)
        order = Order(
            id=self._repository.next_id(),
            tariff=request.tariff,
            weight=request.weight,
            distance=request.distance,
            fragile=request.fragile,
            promo=request.promo,
            price=quote.price,
            days=quote.days,
            status=OrderStatus.NEW,
        )
        self._repository.add(order)
        return order

    def list_orders(self) -> list[Order]:
        """Все заказы в порядке оформления."""
        return self._repository.list()
