"""Фикстуры E2E: живой Flask-сервер в фоне и браузер Playwright."""

import os
import threading

import pytest
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

from delivery.storage import InMemoryOrderRepository
from delivery.web import create_app


@pytest.fixture
def live_server():
    app = create_app(InMemoryOrderRepository())
    server = make_server("127.0.0.1", 0, app)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


@pytest.fixture(scope="session")
def browser():
    # PW_CHANNEL=chrome позволяет использовать установленный Chrome вместо
    # скачанного `playwright install chromium`.
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=os.environ.get("PW_CHANNEL") or None)
        yield browser
        browser.close()


@pytest.fixture
def page(browser):
    context = browser.new_context()
    page = context.new_page()
    yield page
    context.close()
