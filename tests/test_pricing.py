import pytest

from delivery.models import Quote, Tariff
from delivery.pricing import apply_fragile, apply_heavy, apply_promo, calculate_quote


def test_standard_quote_without_modifiers(make_request):
    assert calculate_quote(make_request()) == Quote(price=575.0, days=3)


def test_fragile_adds_twenty_percent():
    assert apply_fragile(1000, fragile=True) == pytest.approx(1200)
    assert apply_fragile(1000, fragile=False) == 1000


@pytest.mark.parametrize(("weight", "expected"), [(20.0, 1000), (20.01, 1500)])
def test_heavy_surcharge_boundary(weight, expected):
    # Надбавка только для веса строго больше 20 кг
    assert apply_heavy(1000, weight) == expected


@pytest.mark.parametrize(
    ("promo", "expected"), [("", 1000), ("SALE10", 900), ("SALE20", 800), ("FIRST", 700)]
)
def test_promo_codes(promo, expected):
    assert apply_promo(1000, promo) == pytest.approx(expected)


def test_unknown_promo_is_rejected_at_pricing_level():
    with pytest.raises(KeyError):
        apply_promo(1000, "HACK")


def test_minimum_price_is_applied_after_discount(make_request):
    quote = calculate_quote(make_request(weight=1, distance=10, promo="FIRST"))
    assert quote.price == 250


def test_modifiers_order_fragile_then_heavy_then_promo(make_request):
    # (300 + 15*25 + 2*1200) = 3075 -> *1.2 = 3690 -> +500 = 4190 -> -10% = 3771
    quote = calculate_quote(make_request(weight=25, distance=1200, fragile=True, promo="SALE10"))
    assert quote == Quote(price=3771.0, days=5)


def test_price_is_rounded_to_kopecks(make_request):
    quote = calculate_quote(
        make_request(tariff=Tariff.EXPRESS, weight=2, distance=2500, fragile=True)
    )
    assert quote.price == 11512.8
