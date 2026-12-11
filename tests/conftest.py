import pytest

from delivery.models import DeliveryRequest, Tariff
from delivery.service import DeliveryService
from delivery.storage import InMemoryOrderRepository


@pytest.fixture
def service() -> DeliveryService:
    return DeliveryService(InMemoryOrderRepository())


@pytest.fixture
def make_request():
    def factory(**overrides) -> DeliveryRequest:
        data = {"weight": 5.0, "distance": 100.0, "tariff": Tariff.STANDARD}
        data.update(overrides)
        return DeliveryRequest(**data)

    return factory
