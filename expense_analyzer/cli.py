from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

from expense_analyzer.analysis import AnalysisResult, analyze_file
from expense_analyzer.errors import ExpenseAnalyzerError
from expense_analyzer.reports import (
    print_report,
    write_aggregation_csv,
    write_errors_csv,
)


def _default_errors_path(source: Path) -> Path:
    return source.with_name(f"{source.stem}_errors.csv")


def _validate_output_paths(
    source: Path, aggregation: Path | None, errors: Path
) -> None:
    paths = [source.resolve(), errors.resolve()]
    if aggregation is not None:
        paths.append(aggregation.resolve())
    if len(set(paths)) != len(paths):
        raise ExpenseAnalyzerError(
            "Входной файл, отчёт и отчёт ошибок должны иметь разные пути."
        )


def _report(result: AnalysisResult, output: Path | None, errors: Path) -> None:
    print_report(result)
    if output is not None:
        write_aggregation_csv(output, result)
        print(f"Агрегация сохранена: {output}")
    write_errors_csv(errors, result.errors)
    print(f"Отчёт ошибок сохранён: {errors}")
    print(
        f"Обработано строк: {result.processed_rows}; "
        f"корректных: {result.valid_rows}; ошибочных: {result.invalid_rows}."
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="expense-analyzer",
        description="Проверяет CSV с расходами и формирует сводный отчёт.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    analyze = commands.add_parser("analyze", help="анализировать CSV-файл")
    analyze.add_argument("csv_file", type=Path, help="входной CSV")
    analyze.add_argument(
        "--month", help="показать расчёты только за месяц YYYY-MM"
    )
    analyze.add_argument(
        "--output", type=Path, help="путь для CSV с агрегациями"
    )
    analyze.add_argument(
        "--errors-output",
        type=Path,
        help="путь для ошибок строк (по умолчанию <файл>_errors.csv)",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    arguments = parser.parse_args(argv)
    source: Path = arguments.csv_file
    output: Path | None = arguments.output
    errors_path: Path = arguments.errors_output or _default_errors_path(source)

    try:
        _validate_output_paths(source, output, errors_path)
        result = analyze_file(source, arguments.month)
        _report(result, output, errors_path)
    except (ExpenseAnalyzerError, OSError, UnicodeError) as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
