from __future__ import annotations

import csv
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import TextIO

from expense_analyzer.analysis import AnalysisResult
from expense_analyzer.models import RowError


def format_money(cents: int) -> str:
    return f"{cents // 100}.{cents % 100:02d} RUB"


def format_average(cents: Decimal) -> str:
    rubles = (cents / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"{rubles:.2f} RUB"


def print_report(result: AnalysisResult, output: TextIO | None = None) -> None:
    stream = output if output is not None else sys.stdout
    period = f" за {result.month_filter}" if result.month_filter else ""
    print(f"Отчёт по расходам{period}", file=stream)
    print(f"Всего: {format_money(result.total_cents)}", file=stream)
    print(f"Операций: {result.transaction_count}", file=stream)
    print(f"Средний расход: {format_average(result.average_cents)}", file=stream)
    print(
        "Категория с наибольшими расходами: "
        f"{result.highest_category or 'нет данных'}",
        file=stream,
    )

    print("\nПо категориям:", file=stream)
    if result.categories:
        for category in result.categories:
            print(
                f"  {category.name}: {format_money(category.total_cents)} "
                f"({category.operations} оп., "
                f"{category.share_percent:.2f}%)",
                file=stream,
            )
    else:
        print("  Нет расходов.", file=stream)

    print("\nПо месяцам:", file=stream)
    if result.months:
        for month in result.months:
            print(
                f"  {month.month}: {format_money(month.total_cents)} "
                f"({month.operations} оп.)",
                file=stream,
            )
    else:
        print("  Нет расходов.", file=stream)


def write_aggregation_csv(path: Path, result: AnalysisResult) -> None:
    fields = (
        "section",
        "month",
        "category",
        "operations",
        "total_amount",
        "share_percent",
    )
    with path.open("w", encoding="utf-8-sig", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        for category in result.categories:
            writer.writerow(
                {
                    "section": "category",
                    "category": category.name,
                    "operations": category.operations,
                    "total_amount": f"{Decimal(category.total_cents) / 100:.2f}",
                    "share_percent": f"{category.share_percent:.2f}",
                }
            )
        for month in result.months:
            writer.writerow(
                {
                    "section": "month",
                    "month": month.month,
                    "operations": month.operations,
                    "total_amount": f"{Decimal(month.total_cents) / 100:.2f}",
                }
            )
        for group in result.month_categories:
            writer.writerow(
                {
                    "section": "month_category",
                    "month": group.month,
                    "category": group.category,
                    "operations": group.operations,
                    "total_amount": f"{Decimal(group.total_cents) / 100:.2f}",
                }
            )


def write_errors_csv(path: Path, errors: list[RowError]) -> None:
    fields = (
        "line_number",
        "error",
        "date",
        "category",
        "amount",
        "description",
        "payment_method",
    )
    with path.open("w", encoding="utf-8-sig", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        for error in errors:
            writer.writerow(
                {
                    "line_number": error.line_number,
                    "error": error.reason,
                    **error.row,
                }
            )
