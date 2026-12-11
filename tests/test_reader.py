from datetime import date
from pathlib import Path

import pytest

from expense_analyzer.errors import CsvStructureError, InvalidExpenseError
from expense_analyzer.reader import iter_csv_rows, parse_expense


def test_iter_csv_rows_accepts_optional_payment_method(tmp_path: Path) -> None:
    source = tmp_path / "expenses.csv"
    source.write_text(
        "date,category,amount,description,payment_method\n"
        "2026-10-02,Еда,12.50,Lunch,Card\n",
        encoding="utf-8",
    )

    rows = list(iter_csv_rows(source))

    assert rows == [
        (
            2,
            {
                "date": "2026-10-02",
                "category": "Еда",
                "amount": "12.50",
                "description": "Lunch",
                "payment_method": "Card",
            },
        )
    ]


def test_iter_csv_rows_rejects_missing_required_column(tmp_path: Path) -> None:
    source = tmp_path / "expenses.csv"
    source.write_text("date,category,amount\n", encoding="utf-8")

    with pytest.raises(CsvStructureError, match="description"):
        list(iter_csv_rows(source))


def test_iter_csv_rows_rejects_wrong_number_of_fields(tmp_path: Path) -> None:
    source = tmp_path / "expenses.csv"
    source.write_text(
        "date,category,amount,description\n2026-10-02,Еда,12.50\n",
        encoding="utf-8",
    )

    with pytest.raises(CsvStructureError, match="Строка 2"):
        list(iter_csv_rows(source))


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("date", "02-10-2026", "дата"),
        ("amount", "-1.00", "больше нуля"),
        ("amount", "1.005", "меньше цента"),
        ("category", "  ", "Категория"),
    ],
)
def test_parse_expense_rejects_invalid_values(
    field: str, value: str, message: str
) -> None:
    row = {
        "date": "2026-10-02",
        "category": "Еда",
        "amount": "12.50",
        "description": "Lunch",
    }
    row[field] = value

    with pytest.raises(InvalidExpenseError, match=message):
        parse_expense(row, 2)


def test_parse_expense_keeps_money_in_integer_cents() -> None:
    expense = parse_expense(
        {
            "date": "2026-10-02",
            "category": "Еда",
            "amount": "12.50",
            "description": "Lunch",
        },
        2,
    )

    assert expense.date == date(2026, 10, 2)
    assert expense.amount_cents == 1250
