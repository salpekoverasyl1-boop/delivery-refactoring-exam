"""Консольный интерфейс. Ввод и вывод передаются параметрами, поэтому его можно тестировать."""

from __future__ import annotations

from collections.abc import Callable

from delivery.errors import ValidationError
from delivery.formatting import format_price
from delivery.service import DeliveryService
from delivery.validation import parse_request

InputFunc = Callable[[str], str]
OutputFunc = Callable[[str], None]

QUIT_COMMAND = "q"
YES = "y"


def run_cli(service: DeliveryService, read: InputFunc = input, write: OutputFunc = print) -> None:
    """Диалог расчёта и оформления заказа до команды выхода."""
    write("=== Доставка (консоль) ===")
    while True:
        weight = read("Вес, кг (q - выход): ")
        if weight == QUIT_COMMAND:
            return
        form = {
            "weight": weight,
            "distance": read("Расстояние, км: "),
            "tariff": read("Тариф (standard/express/economy/same_day/international): "),
            "fragile": "on" if read("Хрупкий? (y/n): ") == YES else "",
            "promo": read("Промокод: "),
        }
        try:
            request = parse_request(form)
        except ValidationError as exc:
            for error in exc.errors:
                write(f"Ошибка: {error}")
            continue
        quote = service.quote(request)
        write(f"Стоимость: {format_price(quote.price)} руб., срок: {quote.days} дн.")
        if read("Оформить заказ? (y/n): ") == YES:
            order = service.place_order(request)
            write(f"Заказ №{order.id} оформлен")
