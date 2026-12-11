import pytest

from delivery.errors import ValidationError
from delivery.models import DeliveryRequest, Tariff
from delivery.validation import parse_request


def errors_for(**form):
    with pytest.raises(ValidationError) as exc_info:
        parse_request(form)
    return exc_info.value.errors


def test_valid_form_is_parsed():
    request = parse_request(
        {
            "weight": "2,5",
            "distance": " 100 ",
            "tariff": "express",
            "fragile": "on",
            "promo": "sale10",
        }
    )
    assert request == DeliveryRequest(
        weight=2.5, distance=100.0, tariff=Tariff.EXPRESS, fragile=True, promo="SALE10"
    )


def test_missing_tariff_defaults_to_standard():
    assert parse_request({"weight": "1", "distance": "1"}).tariff is Tariff.STANDARD


@pytest.mark.parametrize(("weight", "distance"), [("50", "5000"), ("0.001", "0.001")])
def test_boundary_values_are_accepted(weight, distance):
    request = parse_request({"weight": weight, "distance": distance})
    assert request.weight == float(weight)


def test_all_errors_are_collected_in_order():
    assert errors_for(weight="", distance="", tariff="rocket", promo="X") == [
        "Укажите вес",
        "Укажите расстояние",
        "Неизвестный тариф",
        "Неизвестный промокод",
    ]


@pytest.mark.parametrize("bad", ["abc", "nan", "inf", "1e999"])
def test_non_numeric_weight(bad):
    assert errors_for(weight=bad, distance="10") == ["Вес должен быть числом"]


def test_international_weight_limit():
    assert errors_for(weight="30.5", distance="10", tariff="international") == [
        "Вес не должен превышать 30 кг"
    ]


def test_same_day_distance_limit_combines_with_general_limit():
    assert errors_for(weight="1", distance="5001", tariff="same_day") == [
        "Расстояние не должно превышать 5000 км",
        "Доставка день в день возможна до 50 км",
    ]


def test_validation_error_message_joins_errors():
    error = ValidationError(["a", "b"])
    assert str(error) == "a; b"
