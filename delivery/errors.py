"""Исключения предметной области."""


class ValidationError(Exception):
    """Входные данные некорректны. Содержит все найденные ошибки по порядку."""

    def __init__(self, errors: list[str]) -> None:
        super().__init__("; ".join(errors))
        self.errors = list(errors)
