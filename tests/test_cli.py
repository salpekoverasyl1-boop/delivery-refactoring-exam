from delivery.cli import run_cli
from delivery.formatting import format_days


def run(service, answers):
    inputs = iter(answers)
    output: list[str] = []
    run_cli(service, read=lambda _prompt: next(inputs), write=output.append)
    return output


def test_cli_quote_and_order(service):
    output = run(service, ["5", "100", "express", "n", "sale10", "y", "q"])
    assert "Стоимость: 931.50 руб., срок: 1 дн." in output
    assert "Заказ №1 оформлен" in output
    assert len(service.list_orders()) == 1


def test_cli_shows_errors_and_continues(service):
    output = run(service, ["abc", "10", "standard", "n", "", "q"])
    assert "Ошибка: Вес должен быть числом" in output
    assert service.list_orders() == []


def test_format_days_plural_forms():
    assert [format_days(d) for d in (0, 1, 2, 4, 5, 14)] == [
        "сегодня",
        "1 день",
        "2 дня",
        "4 дня",
        "5 дней",
        "14 дней",
    ]
