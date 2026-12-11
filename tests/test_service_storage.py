import json

import pytest

from delivery.models import Order, OrderStatus, Tariff
from delivery.service import DeliveryService
from delivery.storage import (
    InMemoryOrderRepository,
    JsonFileOrderRepository,
    StorageError,
    build_repository,
)


def test_place_order_assigns_sequential_ids(service, make_request):
    first = service.place_order(make_request())
    second = service.place_order(make_request(tariff=Tariff.ECONOMY))
    assert (first.id, second.id) == (1, 2)
    assert first.status is OrderStatus.NEW
    assert service.list_orders() == [first, second]


def test_quote_does_not_persist(service, make_request):
    service.quote(make_request())
    assert service.list_orders() == []


def test_in_memory_repositories_are_independent(make_request):
    DeliveryService(InMemoryOrderRepository()).place_order(make_request())
    assert InMemoryOrderRepository().list() == []


def test_json_repository_roundtrip(tmp_path, make_request):
    path = tmp_path / "orders.json"
    service = DeliveryService(JsonFileOrderRepository(path))
    order = service.place_order(make_request(fragile=True, promo="SALE20"))

    reloaded = JsonFileOrderRepository(path).list()
    assert reloaded == [order]
    assert JsonFileOrderRepository(path).next_id() == 2


def test_json_repository_reads_v1_format(tmp_path):
    path = tmp_path / "orders.json"
    v1_order = {
        "id": 7,
        "tariff": "express",
        "weight": 5.0,
        "distance": 100.0,
        "fragile": False,
        "promo": "SALE10",
        "price": 931.5,
        "days": 1,
        "status": "NEW",
    }
    path.write_text(json.dumps({"orders": [v1_order], "last_id": 7}), encoding="utf-8")

    repo = JsonFileOrderRepository(path)
    assert repo.list() == [Order.from_dict(v1_order)]
    assert repo.next_id() == 8
    assert repo.list()[0].to_dict() == v1_order


def test_missing_file_means_no_orders(tmp_path):
    repo = JsonFileOrderRepository(tmp_path / "absent.json")
    assert repo.list() == []
    assert repo.next_id() == 1


def test_corrupted_file_raises_storage_error(tmp_path):
    # В v1 голый except молча стирал историю заказов; теперь ошибка видна.
    path = tmp_path / "orders.json"
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(StorageError):
        JsonFileOrderRepository(path).list()


def test_build_repository_uses_file_by_default(tmp_path):
    repo = build_repository({"DELIVERY_DB": str(tmp_path / "x.json")})
    assert isinstance(repo, JsonFileOrderRepository)
    assert repo.path == tmp_path / "x.json"


@pytest.mark.parametrize("env", [{"VERCEL": "1"}, {"DELIVERY_STORAGE": "memory"}])
def test_build_repository_uses_memory_on_read_only_hosts(env):
    # На Vercel нельзя писать в файловую систему, поэтому заказы живут в памяти.
    assert isinstance(build_repository(env), InMemoryOrderRepository)
