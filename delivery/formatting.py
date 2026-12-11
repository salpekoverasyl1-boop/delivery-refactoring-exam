"""Представление данных для пользователя (одна функция вместо трёх копий в v1)."""

FEW_DAYS_LIMIT = 5


def format_days(days: int) -> str:
    if days == 0:
        return "сегодня"
    if days == 1:
        return "1 день"
    if days < FEW_DAYS_LIMIT:
        return f"{days} дня"
    return f"{days} дней"


def format_price(price: float) -> str:
    return f"{price:.2f}"
