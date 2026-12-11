"""Разбор и проверка «сырых» данных из формы или консоли."""

from __future__ import annotations

import math
from collections.abc import Mapping

from delivery.config import MAX_DISTANCE_KM, MAX_WEIGHT_KG
from delivery.errors import ValidationError
from delivery.models import DeliveryRequest, Tariff
from delivery.pricing import PROMO_CODES
from delivery.tariffs import TARIFFS


def _parse_tariff(raw: str | None) -> Tariff | None:
    """Пустое значение означает тариф по умолчанию, неизвестное — None."""
    try:
        return Tariff(raw or Tariff.STANDARD)
    except ValueError:
        return None


def _parse_number(raw: str | None) -> float | None:
    """Возвращает число, None для пустого значения; ValueError — если это не конечное число."""
    if raw is None or raw.strip() == "":
        return None
    value = float(raw.strip().replace(",", "."))
    if not math.isfinite(value):
        raise ValueError(raw)
    return value


def _check_weight(raw: str | None, tariff: Tariff | None, errors: list[str]) -> float | None:
    try:
        weight = _parse_number(raw)
    except ValueError:
        errors.append("Вес должен быть числом")
        return None
    if weight is None:
        errors.append("Укажите вес")
        return None
    max_weight = TARIFFS[tariff].max_weight if tariff else MAX_WEIGHT_KG
    if weight <= 0:
        errors.append("Вес должен быть больше 0")
    if weight > max_weight:
        errors.append(f"Вес не должен превышать {max_weight:g} кг")
    return weight


def _check_distance(raw: str | None, tariff: Tariff | None, errors: list[str]) -> float | None:
    try:
        distance = _parse_number(raw)
    except ValueError:
        errors.append("Расстояние должно быть числом")
        return None
    if distance is None:
        errors.append("Укажите расстояние")
        return None
    if distance <= 0:
        errors.append("Расстояние должно быть больше 0")
    if distance > MAX_DISTANCE_KM:
        errors.append(f"Расстояние не должно превышать {MAX_DISTANCE_KM:g} км")
    tariff_limit = TARIFFS[tariff].max_distance if tariff else None
    if tariff_limit is not None and distance > tariff_limit:
        errors.append(f"Доставка день в день возможна до {tariff_limit:g} км")
    return distance


def parse_request(form: Mapping[str, str | None]) -> DeliveryRequest:
    """Собирает DeliveryRequest или бросает ValidationError со всеми ошибками."""
    errors: list[str] = []
    tariff = _parse_tariff(form.get("tariff"))

    weight = _check_weight(form.get("weight"), tariff, errors)
    distance = _check_distance(form.get("distance"), tariff, errors)
    if tariff is None:
        errors.append("Неизвестный тариф")

    promo = (form.get("promo") or "").strip().upper()
    if promo and promo not in PROMO_CODES:
        errors.append("Неизвестный промокод")

    if errors:
        raise ValidationError(errors)
    # После успешной проверки значения гарантированно заданы.
    assert tariff is not None and weight is not None and distance is not None
    return DeliveryRequest(
        weight=weight,
        distance=distance,
        tariff=tariff,
        fragile=bool(form.get("fragile")),
        promo=promo,
    )
