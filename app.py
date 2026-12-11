"""Точка входа: `python app.py` — веб-интерфейс, `python app.py cli` — консоль."""

from __future__ import annotations

import os
import sys

from delivery.cli import run_cli
from delivery.service import DeliveryService
from delivery.storage import build_repository
from delivery.web import create_app

app = create_app()


def main(argv: list[str]) -> None:
    """Запуск веб-сервера или консольного режима."""
    if len(argv) > 1 and argv[1] == "cli":
        repository = build_repository(os.environ)
        run_cli(DeliveryService(repository))
    else:
        app.run(debug=os.environ.get("FLASK_DEBUG") == "1", port=5000)


if __name__ == "__main__":
    main(sys.argv)
