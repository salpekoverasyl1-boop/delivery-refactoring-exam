"""Слой хранения заказов. Сервис зависит только от протокола OrderRepository."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Protocol

from delivery.models import Order


class StorageError(Exception):
    """Не удалось прочитать или записать хранилище."""


class OrderRepository(Protocol):
    def list(self) -> list[Order]: ...

    def next_id(self) -> int: ...

    def add(self, order: Order) -> None: ...


class InMemoryOrderRepository:
    """Хранилище в памяти: для тестов и консольного режима без файла."""

    def __init__(self) -> None:
        self._orders: list[Order] = []

    def list(self) -> list[Order]:
        return list(self._orders)

    def next_id(self) -> int:
        return max((order.id for order in self._orders), default=0) + 1

    def add(self, order: Order) -> None:
        self._orders.append(order)


class JsonFileOrderRepository:
    """Хранит заказы в JSON-файле, совместимом с форматом v1: {"orders": [...], "last_id": N}."""

    def __init__(self, path: str | os.PathLike[str]) -> None:
        self.path = Path(path)

    def _read(self) -> tuple[list[Order], int]:
        if not self.path.exists():
            return [], 0
        try:
            with self.path.open(encoding="utf-8") as file:
                data = json.load(file)
            orders = [Order.from_dict(item) for item in data["orders"]]
            return orders, int(data["last_id"])
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise StorageError(f"Файл заказов повреждён: {self.path}") from exc

    def _write(self, orders: list[Order], last_id: int) -> None:
        payload = {"orders": [order.to_dict() for order in orders], "last_id": last_id}
        try:
            with self.path.open("w", encoding="utf-8") as file:
                json.dump(payload, file, ensure_ascii=False)
        except OSError as exc:
            raise StorageError(f"Не удалось сохранить заказы: {self.path}") from exc

    def list(self) -> list[Order]:
        return self._read()[0]

    def next_id(self) -> int:
        return self._read()[1] + 1

    def add(self, order: Order) -> None:
        orders, last_id = self._read()
        orders.append(order)
        self._write(orders, max(last_id, order.id))
