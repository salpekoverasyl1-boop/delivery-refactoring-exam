import pytest
from playwright.sync_api import expect

pytestmark = pytest.mark.e2e


def test_user_gets_quote_and_places_order(page, live_server):
    page.goto(live_server)
    page.fill("#weight", "5")
    page.fill("#distance", "100")
    page.select_option("#tariff", "express")
    page.fill("#promo", "sale10")
    page.click("#quote-btn")
    expect(page.locator("#result")).to_have_text("Стоимость: 931.50 руб., срок: 1 день")

    page.fill("#promo", "sale10")
    page.click("#order-btn")
    expect(page.locator("#result")).to_contain_text("Заказ №1 оформлен")
    row = page.locator("#orders tr").nth(1)
    expect(row).to_contain_text("express")
    expect(row).to_contain_text("931.50")
    expect(row).to_contain_text("NEW")


def test_user_sees_validation_errors(page, live_server):
    page.goto(live_server)
    page.fill("#weight", "60")
    page.fill("#distance", "")
    page.click("#quote-btn")
    errors = page.locator("#errors .error")
    expect(errors).to_have_text(["Вес не должен превышать 50 кг", "Укажите расстояние"])
    expect(page.locator("#result")).to_have_count(0)
    expect(page.locator("#orders tr")).to_have_count(1)  # только заголовок
