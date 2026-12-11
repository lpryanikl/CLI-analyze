from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Literal

import pandas as pd

from expense_analyzer.errors import ExpenseAnalyzerError, InvalidExpenseError
from expense_analyzer.models import (
    CategorySummary,
    Expense,
    MonthCategorySummary,
    MonthSummary,
    RowError,
)
from expense_analyzer.reader import iter_csv_rows, parse_expense


@dataclass
class AnalysisSession:
    """Учитывает строки анализа и не подавляет ошибки при выходе."""

    processed_rows: int = 0
    valid_rows: int = 0
    invalid_rows: int = 0
    _entered: bool = False
    _closed: bool = False

    def __enter__(self) -> AnalysisSession:
        if self._entered:
            raise ExpenseAnalyzerError("Сессию анализа нельзя открыть повторно.")
        self._entered = True
        return self

    def __exit__(
        self, exc_type: object, exc_value: object, traceback: object
    ) -> Literal[False]:
        self._closed = True
        return False

    def record_valid_row(self) -> None:
        self._ensure_open()
        self.processed_rows += 1
        self.valid_rows += 1

    def record_invalid_row(self) -> None:
        self._ensure_open()
        self.processed_rows += 1
        self.invalid_rows += 1

    def _ensure_open(self) -> None:
        if not self._entered or self._closed:
            raise ExpenseAnalyzerError("Учёт строк доступен только во время сессии.")


@dataclass(frozen=True)
class AnalysisResult:
    total_cents: int
    transaction_count: int
    average_cents: Decimal
    categories: list[CategorySummary]
    months: list[MonthSummary]
    month_categories: list[MonthCategorySummary]
    highest_category: str | None
    errors: list[RowError]
    processed_rows: int
    valid_rows: int
    invalid_rows: int
    month_filter: str | None


def _validate_month(month: str | None) -> None:
    if month is None:
        return
    try:
        parsed_month = datetime.strptime(month, "%Y-%m")
    except ValueError as exc:
        raise ExpenseAnalyzerError(
            "Месяц должен быть в формате YYYY-MM, например 2026-10."
        ) from exc
    if parsed_month.strftime("%Y-%m") != month:
        raise ExpenseAnalyzerError(
            "Месяц должен быть в формате YYYY-MM, например 2026-10."
        )


def _aggregate(
    expenses: list[Expense], month_filter: str | None
) -> tuple[
    int,
    int,
    Decimal,
    list[CategorySummary],
    list[MonthSummary],
    list[MonthCategorySummary],
    str | None,
]:
    selected_expenses = [
        expense
        for expense in expenses
        if month_filter is None or expense.month == month_filter
    ]
    frame = pd.DataFrame(
        [
            {
                "month": expense.month,
                "category": expense.category,
                "amount_cents": expense.amount_cents,
            }
            for expense in selected_expenses
        ],
        columns=["month", "category", "amount_cents"],
    )

    category_frame = frame.groupby("category", as_index=False).agg(
        operations=("amount_cents", "count"),
        total_cents=("amount_cents", "sum"),
    )
    month_frame = frame.groupby("month", as_index=False).agg(
        operations=("amount_cents", "count"),
        total_cents=("amount_cents", "sum"),
    )
    month_category_frame = frame.groupby(
        ["month", "category"], as_index=False
    ).agg(
        operations=("amount_cents", "count"),
        total_cents=("amount_cents", "sum"),
    )

    total_cents = int(frame["amount_cents"].sum())
    transaction_count = len(selected_expenses)
    average_cents = (
        Decimal(total_cents) / transaction_count
        if transaction_count
        else Decimal(0)
    )

    categories: list[CategorySummary] = []
    for category, operations, cents in category_frame.itertuples(
        index=False, name=None
    ):
        category_cents = int(cents)
        share_percent = (
            Decimal(category_cents) * 100 / total_cents
            if total_cents
            else Decimal(0)
        )
        categories.append(
            CategorySummary(
                name=str(category),
                operations=int(operations),
                total_cents=category_cents,
                share_percent=share_percent,
            )
        )

    months = [
        MonthSummary(
            month=str(month),
            operations=int(operations),
            total_cents=int(cents),
        )
        for month, operations, cents in month_frame.itertuples(
            index=False, name=None
        )
    ]
    month_categories = [
        MonthCategorySummary(
            month=str(month),
            category=str(category),
            operations=int(operations),
            total_cents=int(cents),
        )
        for month, category, operations, cents in month_category_frame.itertuples(
            index=False, name=None
        )
    ]
    highest_category = (
        max(categories, key=lambda summary: summary.total_cents).name
        if categories
        else None
    )

    return (
        total_cents,
        transaction_count,
        average_cents,
        categories,
        months,
        month_categories,
        highest_category,
    )


def analyze_file(path: Path, month: str | None = None) -> AnalysisResult:
    """Проверяет строки CSV и агрегирует корректные расходы через pandas."""
    _validate_month(month)
    expenses: list[Expense] = []
    errors: list[RowError] = []

    with AnalysisSession() as session:
        for line_number, row in iter_csv_rows(path):
            try:
                expense = parse_expense(row, line_number)
            except InvalidExpenseError as exc:
                session.record_invalid_row()
                errors.append(
                    RowError(line_number=line_number, reason=str(exc), row=row)
                )
            else:
                session.record_valid_row()
                expenses.append(expense)

    (
        total_cents,
        transaction_count,
        average_cents,
        categories,
        months,
        month_categories,
        highest_category,
    ) = _aggregate(expenses, month)
    return AnalysisResult(
        total_cents=total_cents,
        transaction_count=transaction_count,
        average_cents=average_cents,
        categories=categories,
        months=months,
        month_categories=month_categories,
        highest_category=highest_category,
        errors=errors,
        processed_rows=session.processed_rows,
        valid_rows=session.valid_rows,
        invalid_rows=session.invalid_rows,
        month_filter=month,
    )
