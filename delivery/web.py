"""Веб-интерфейс (Flask). Только HTTP: разбор формы и отрисовка, без бизнес-логики."""

from __future__ import annotations

import os

from flask import Flask, render_template, request

from delivery.config import DEFAULT_DB_PATH
from delivery.errors import ValidationError
from delivery.formatting import format_days, format_price
from delivery.models import Tariff
from delivery.service import DeliveryService
from delivery.storage import JsonFileOrderRepository, OrderRepository
from delivery.validation import parse_request

TARIFF_TITLES: dict[Tariff, str] = {
    Tariff.STANDARD: "Стандарт",
    Tariff.EXPRESS: "Экспресс",
    Tariff.ECONOMY: "Эконом",
    Tariff.SAME_DAY: "День в день",
    Tariff.INTERNATIONAL: "Международный",
}


def _normalize(raw: str) -> str:
    return raw.strip().replace(",", ".")


def create_app(repository: OrderRepository | None = None) -> Flask:
    """Фабрика приложения; хранилище можно подменить (например, в тестах)."""
    app = Flask(__name__)
    if repository is None:
        repository = JsonFileOrderRepository(os.environ.get("DELIVERY_DB", DEFAULT_DB_PATH))
    service = DeliveryService(repository)
    app.add_template_filter(format_days, "days")
    app.add_template_filter(format_price, "price")

    @app.route("/", methods=["GET", "POST"])
    def index() -> str:
        """Форма расчёта, результат и список заказов."""
        form = {key: request.form.get(key, "") for key in ("weight", "distance", "promo")}
        form["weight"] = _normalize(form["weight"])
        form["distance"] = _normalize(form["distance"])
        form["tariff"] = request.form.get("tariff", Tariff.STANDARD.value)
        form["fragile"] = "on" if "fragile" in request.form else ""
        errors: list[str] = []
        message = ""
        if request.method == "POST":
            try:
                delivery_request = parse_request(form)
                if request.form.get("action") == "order":
                    order = service.place_order(delivery_request)
                    message = (
                        f"Заказ №{order.id} оформлен. Стоимость: {format_price(order.price)} "
                        f"руб., срок: {format_days(order.days)}"
                    )
                else:
                    quote = service.quote(delivery_request)
                    message = (
                        f"Стоимость: {format_price(quote.price)} руб., "
                        f"срок: {format_days(quote.days)}"
                    )
            except ValidationError as exc:
                errors = exc.errors
        return render_template(
            "index.html",
            weight=form["weight"],
            distance=form["distance"],
            tariff=form["tariff"],
            tariffs=[(tariff.value, title) for tariff, title in TARIFF_TITLES.items()],
            errors=errors,
            message=message,
            orders=service.list_orders(),
        )

    return app
