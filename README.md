# Сервис расчёта стоимости доставки: рефакторинг легаси-кода

[![CI](../../actions/workflows/ci.yml/badge.svg)](../../actions/workflows/ci.yml)

Веб-сервис на Flask: считает стоимость и срок доставки посылки по тарифу, весу и расстоянию
(надбавки за хрупкий и тяжёлый груз, промокоды, минимальная цена), оформляет заказы и хранит их
в `orders.json`. Есть консольный режим.

Проект сделан в два этапа:

* **v1** — первый коммит в `main`: рабочий, но намеренно «грязный» монолит `app.py` (323 строки).
* **v2** — поэтапный рефакторинг через Issues → ветки → Pull Requests с сохранением поведения.

## Быстрый старт

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python -m playwright install chromium  # браузер для E2E-тестов

python app.py        # веб-интерфейс: http://127.0.0.1:5000
python app.py cli    # консольный режим
```

Путь к файлу заказов можно задать переменной окружения `DELIVERY_DB` (по умолчанию `orders.json`).
Формат файла совместим с v1.

## Проверки качества

```bash
ruff check .            # линтер (E, F, I, UP, B, SIM, C90)
ruff format --check .   # форматирование
pytest                  # все тесты: unit + характеризационные + E2E
pytest -m "not e2e"     # без браузера
radon cc delivery app.py -s -a   # цикломатическая сложность
```

Если вместо скачанного Chromium нужно использовать установленный Google Chrome:
`PW_CHANNEL=chrome pytest`.

## Quality Gate: pre-commit хук

Установка (один раз после клонирования):

```bash
python scripts/install_hooks.py      # Linux, macOS, Windows (Git Bash)
# или: sh scripts/install_hooks.sh
```

Хук `hooks/pre-commit` копируется в `.git/hooks/pre-commit` и перед каждым коммитом запускает
`ruff check .`, `ruff format --check .` и `pytest -m "not e2e"`. Если хоть одна проверка падает,
коммит блокируется. Интерпретатор берётся из `$PYTHON`, затем `.venv`, затем `python3`/`python`.

Демонстрация блокировки «грязного» коммита:

```bash
printf 'import os\ndef bad(x, items=[]):\n    try:\n        return x\n    except:\n        pass\n' > delivery/dirty.py
git add delivery/dirty.py
git commit -m "dirty"        # ← хук печатает F401, B006, E722 и «Коммит заблокирован»
rm delivery/dirty.py && git reset
```

Те же проверки (вместе с E2E) выполняет GitHub Actions на каждый Pull Request (`.github/workflows/ci.yml`).

## Метрики «Было (v1) / Стало (v2)»

Замеры сделаны одной и той же конфигурацией Ruff из `pyproject.toml`.

| Метрика | Было (v1) | Стало (v2) |
|---|---|---|
| Предупреждения `ruff check` | **42** (UP031 ×17, E722 ×4, F401 ×4, C901 ×3, E711 ×3, E501 ×3, SIM115 ×2, B006, F841 …) | **0** |
| `ruff format --check` | файл не отформатирован | все файлы отформатированы |
| Оценка Pylint | 7.28 / 10 (62 замечания) | **10.00 / 10** (0 замечаний) |
| Максимальная цикломатическая сложность (radon) | **36 (E)** — `calc()` | **8 (B)** — `_check_distance()` |
| Средняя сложность (radon) | 11.4 (C) | 2.1 (A) |
| Количество модулей с кодом | 1 | 13 (`app.py` + 12 в пакете `delivery`) |
| Самая длинная функция | `calc()` — 84 строки, `index()` — 78 | `create_app()` — 48 (вместе с вложенным обработчиком) |
| Аннотации типов | нет | везде |
| Тесты | 0 | 69 (67 pytest + 2 E2E Playwright) |

## Какие проблемы были в v1 (все 7 из 7)

| № | Проблема | Где в v1 | Как решено в v2 |
|---|---|---|---|
| 1 | God-модуль / God-функции | `app.py` 323 строки: валидация, расчёт, файл, HTML, консоль; `calc()` 84 строки, `index()` 78 строк | Слои: `models`, `tariffs`, `pricing`, `validation`, `storage`, `service`, `web`, `cli` |
| 2 | Сложные ветвления | `if/elif` на 5 тарифов + 3 промокода, CC = 36 | Паттерн **Strategy** (`TariffStrategy` + словарь `TARIFFS`), промокоды через словарь `PROMO_CODES` |
| 3 | Магические числа и строки | `0.2`, `500`, `250`, `20`, `"SALE10"`, `"NEW"` прямо в формулах | `delivery/config.py`, `StrEnum` `Tariff` и `OrderStatus` |
| 4 | Дублирование | блок «хрупкий → тяжёлый → промокод → минимум» скопирован 5 раз; склонение «дня/дней» 2 раза; создание заказа в web и CLI | `apply_fragile/apply_heavy/apply_promo`, `format_days`, `DeliveryService.place_order` |
| 5 | Опасные конструкции | `def add_log(msg, logs=[])`, 4 голых `except:`, `open()` без `with` | Изменяемых аргументов нет, конкретные исключения, `with`, `StorageError` вместо молчаливой потери данных |
| 6 | Нет типизации, устаревший синтаксис | `%`-форматирование, `== None`, неиспользуемые `os, time, math, random`, переменная `unused` | type hints, f-строки, `dataclass`, `StrEnum` |
| 7 | Нулевая тестируемость | глобальные `ORDERS`, `LAST_ID`; `input()`/`print()` внутри логики; HTML склеивается строками | DI: `create_app(repository)`, `DeliveryService(repository)`, `run_cli(service, read, write)` |

Попутно исправлены скрытые баги v1: повреждённый `orders.json` молча обнулял историю заказов
(теперь `StorageError`); значения `nan`/`inf` проходили проверку и давали цену `nan`; HTML не
экранировался (XSS через поле веса) — теперь Jinja2 с автоэкранированием; Flask запускался с
`debug=True`.

## Архитектура v2

```
app.py                  точка входа (web / cli)
delivery/
  config.py             бизнес-константы
  models.py             dataclass-модели и перечисления
  tariffs.py            Strategy: TariffStrategy + реестр TARIFFS
  pricing.py            надбавки, промокоды, итоговая цена
  validation.py         разбор и проверка входных данных
  storage.py            OrderRepository: JSON-файл и память
  service.py            DeliveryService — сценарии без ввода-вывода
  web.py, templates/    Flask-интерфейс
  cli.py                консольный интерфейс
tests/
  test_characterization.py   golden master поведения v1 (написан до рефакторинга)
  test_*.py                  unit-тесты слоёв
  e2e/test_ui.py             Playwright: расчёт + заказ, ошибки валидации
hooks/pre-commit, scripts/install_hooks.*   Quality Gate
```

Чтобы добавить тариф, достаточно одной записи в `TARIFFS` — остальной код не меняется
(принцип открытости/закрытости).

## Git-флоу

1. `main` — коммит **v1** (исходный монолит).
2. Issue #1 → ветка `test/1-characterization-tests` → PR: страховочная сетка тестов на поведение v1.
3. Issue #2 → ветка `refactor/2-decomposition` → PR: декомпозиция, Strategy, unit- и E2E-тесты.
4. Issue #3 → ветка `chore/3-quality-gate` → PR: Ruff, pyproject.toml, pre-commit хук, CI, метрики.

Характеризационные тесты из PR #1 проходили и на v1, и после рефакторинга — это доказывает
сохранение поведения.
