"""Характеризационные тесты (golden master).

Фиксируют наблюдаемое поведение веб-интерфейса версии v1 через HTTP,
чтобы рефакторинг не изменил ни цены, ни сроки, ни тексты ошибок.
"""

import re

import pytest

from app import app as flask_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    # Заказы пишутся в orders.json в текущем каталоге: изолируем каждый тест.
    monkeypatch.chdir(tmp_path)
    flask_app.config["TESTING"] = True
    return flask_app.test_client()


def post(client, **form):
    data = {"action": "quote", "tariff": "standard", "promo": ""}
    data.update(form)
    if data.pop("fragile", False):
        data["fragile"] = "on"
    return client.post("/", data=data).get_data(as_text=True)


def result_text(html):
    match = re.search(r'<div id="result"><p>(.*?)</p></div>', html)
    return match.group(1) if match else None


def error_texts(html):
    return re.findall(r"<p class='error'>(.*?)</p>", html)


@pytest.mark.parametrize(
    ("tariff", "weight", "distance", "fragile", "promo", "expected"),
    [
        ("standard", "5", "100", False, "", "Стоимость: 575.00 руб., срок: 3 дня"),
        ("standard", "25", "1200", True, "SALE10", "Стоимость: 3771.00 руб., срок: 5 дней"),
        ("express", "5", "100", False, "sale10", "Стоимость: 931.50 руб., срок: 1 день"),
        ("express", "2", "2500", True, "", "Стоимость: 11512.80 руб., срок: 3 дня"),
        ("economy", "1", "10", False, "FIRST", "Стоимость: 250.00 руб., срок: 7 дней"),
        ("economy", "30", "900", False, "SALE20", "Стоимость: 1880.00 руб., срок: 10 дней"),
        ("same_day", "3", "20", True, "", "Стоимость: 792.00 руб., срок: сегодня"),
        ("international", "30", "5000", True, "SALE20", "Стоимость: 17392.00 руб., срок: 14 дней"),
        ("standard", "0,5", "1", False, "FIRST", "Стоимость: 250.00 руб., срок: 3 дня"),
    ],
)
def test_quote_matches_v1(client, tariff, weight, distance, fragile, promo, expected):
    html = post(
        client, tariff=tariff, weight=weight, distance=distance, fragile=fragile, promo=promo
    )
    assert result_text(html) == expected


@pytest.mark.parametrize(
    ("form", "expected_errors"),
    [
        ({"weight": "", "distance": ""}, ["Укажите вес", "Укажите расстояние"]),
        ({"weight": "abc", "distance": "10"}, ["Вес должен быть числом"]),
        (
            {"weight": "0", "distance": "-5"},
            ["Вес должен быть больше 0", "Расстояние должно быть больше 0"],
        ),
        (
            {"weight": "51", "distance": "5001"},
            ["Вес не должен превышать 50 кг", "Расстояние не должно превышать 5000 км"],
        ),
        (
            {"weight": "31", "distance": "10", "tariff": "international"},
            ["Вес не должен превышать 30 кг"],
        ),
        (
            {"weight": "1", "distance": "51", "tariff": "same_day"},
            ["Доставка день в день возможна до 50 км"],
        ),
        ({"weight": "1", "distance": "10", "tariff": "rocket"}, ["Неизвестный тариф"]),
        ({"weight": "1", "distance": "10", "promo": "HACK"}, ["Неизвестный промокод"]),
    ],
)
def test_validation_errors_match_v1(client, form, expected_errors):
    html = post(client, **form)
    assert error_texts(html) == expected_errors
    assert result_text(html) is None


def test_order_is_created_listed_and_persisted(client, tmp_path):
    html = post(
        client, action="order", tariff="express", weight="5", distance="100", promo="SALE10"
    )
    assert result_text(html) == "Заказ №1 оформлен. Стоимость: 931.50 руб., срок: 1 день"
    assert "<td>1</td><td>express</td><td>5.0</td><td>100.0</td><td>931.50</td>" in html
    assert (tmp_path / "orders.json").exists()

    html = post(client, action="order", tariff="economy", weight="1", distance="10")
    assert "Заказ №2 оформлен" in result_text(html)

    page = client.get("/").get_data(as_text=True)
    assert page.count("<td>NEW</td>") == 2


def test_quote_does_not_create_order(client, tmp_path):
    post(client, weight="5", distance="100")
    assert not (tmp_path / "orders.json").exists()
