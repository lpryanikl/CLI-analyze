from __future__ import annotations

import csv
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Iterator

from expense_analyzer.errors import CsvStructureError, InvalidExpenseError
from expense_analyzer.models import Expense

REQUIRED_COLUMNS: tuple[str, ...] = ("date", "category", "amount", "description")
ALLOWED_COLUMNS = set(REQUIRED_COLUMNS) | {"payment_method"}


def iter_csv_rows(path: Path) -> Iterator[tuple[int, dict[str, str]]]:
    """Построчно читает CSV и немедленно проверяет его табличную структуру."""
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.reader(source)
        header = next(reader, None)
        if not header:
            raise CsvStructureError("CSV пуст или не содержит строки заголовков.")

        columns = [column.strip() for column in header]
        if len(columns) != len(set(columns)):
            raise CsvStructureError("В заголовке CSV есть повторяющиеся столбцы.")

        missing = set(REQUIRED_COLUMNS) - set(columns)
        unexpected = set(columns) - ALLOWED_COLUMNS
        if missing:
            raise CsvStructureError(
                f"Не найдены обязательные столбцы: {', '.join(sorted(missing))}."
            )
        if unexpected:
            raise CsvStructureError(
                f"Неизвестные столбцы: {', '.join(sorted(unexpected))}."
            )

        while True:
            line_number = reader.line_num + 1
            values = next(reader, None)
            if values is None:
                break
            if not values:
                continue
            if len(values) != len(columns):
                raise CsvStructureError(
                    f"Строка {line_number}: ожидалось столбцов {len(columns)}, "
                    f"получено {len(values)}."
                )
            yield line_number, dict(zip(columns, values, strict=True))


def parse_expense(row: dict[str, str], line_number: int) -> Expense:
    """Преобразует одну строку и сообщает причину ошибки для отчёта."""
    raw_date = row["date"].strip()
    try:
        expense_date = datetime.strptime(raw_date, "%Y-%m-%d").date()
    except ValueError as exc:
        raise InvalidExpenseError(
            f"Некорректная дата {raw_date!r}; ожидается YYYY-MM-DD."
        ) from exc
    if expense_date.strftime("%Y-%m-%d") != raw_date:
        raise InvalidExpenseError(
            f"Некорректная дата {raw_date!r}; ожидается YYYY-MM-DD."
        )

    category = row["category"].strip()
    if not category:
        raise InvalidExpenseError("Категория не должна быть пустой.")

    raw_amount = row["amount"].strip()
    try:
        amount = Decimal(raw_amount)
    except InvalidOperation as exc:
        raise InvalidExpenseError(
            f"Некорректная сумма {raw_amount!r}; используйте десятичную точку."
        ) from exc
    if not amount.is_finite() or amount <= 0:
        raise InvalidExpenseError("Сумма должна быть конечным числом больше нуля.")
    amount_in_cents = amount * 100
    if amount_in_cents != amount_in_cents.to_integral_value():
        raise InvalidExpenseError("Сумма не может содержать доли меньше цента.")

    payment_method = row.get("payment_method", "").strip() or None
    return Expense(
        date=expense_date,
        category=category,
        amount_cents=int(amount_in_cents),
        description=row["description"].strip(),
        payment_method=payment_method,
    )
