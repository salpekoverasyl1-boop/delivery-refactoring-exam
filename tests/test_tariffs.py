import pytest

from delivery.models import Tariff
from delivery.tariffs import TARIFFS, get_tariff


def test_every_tariff_has_strategy():
    assert set(TARIFFS) == set(Tariff)


@pytest.mark.parametrize(
    ("tariff", "expected"),
    [
        (Tariff.STANDARD, 300 + 15 * 5 + 2 * 100),
        (Tariff.EXPRESS, (300 + 15 * 5 + 2 * 100) * 1.8),
        (Tariff.ECONOMY, 200 + 10 * 5 + 1.5 * 100),
        (Tariff.SAME_DAY, 500 + 20 * 5 + 5 * 100),
        (Tariff.INTERNATIONAL, 1500 + 40 * 5 + 3 * 100),
    ],
)
def test_base_price_by_strategy(tariff, expected):
    assert get_tariff(tariff).base_price(5, 100) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("tariff", "distance", "days"),
    [
        (Tariff.STANDARD, 499, 3),
        (Tariff.STANDARD, 500, 4),  # граница: каждые полные 500 км +1 день
        (Tariff.EXPRESS, 999, 1),
        (Tariff.EXPRESS, 1000, 2),
        (Tariff.ECONOMY, 5000, 7 + 16),
        (Tariff.SAME_DAY, 50, 0),
        (Tariff.INTERNATIONAL, 5000, 14),  # срок не зависит от расстояния
    ],
)
def test_delivery_days(tariff, distance, days):
    assert get_tariff(tariff).delivery_days(distance) == days


def test_tariff_specific_limits():
    assert get_tariff(Tariff.INTERNATIONAL).max_weight == 30
    assert get_tariff(Tariff.SAME_DAY).max_distance == 50
    assert get_tariff(Tariff.STANDARD).max_distance is None
