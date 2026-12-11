import csv
from pathlib import Path

import pytest

from expense_analyzer.cli import main


def test_cli_saves_aggregation_and_row_errors(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = tmp_path / "expenses.csv"
    aggregation = tmp_path / "report.csv"
    errors = tmp_path / "errors.csv"
    source.write_text(
        "date,category,amount,description\n"
        "2026-10-02,Еда,12.50,Lunch\n"
        "bad-date,Еда,3.00,Bad row\n",
        encoding="utf-8",
    )

    exit_code = main(
        [
            "analyze",
            str(source),
            "--output",
            str(aggregation),
            "--errors-output",
            str(errors),
        ]
    )

    assert exit_code == 0
    assert aggregation.exists()
    assert aggregation.read_bytes().startswith(b"\xef\xbb\xbf")
    assert errors.read_bytes().startswith(b"\xef\xbb\xbf")
    with errors.open(encoding="utf-8-sig", newline="") as error_file:
        error_rows = list(csv.DictReader(error_file))
    assert len(error_rows) == 1
    assert error_rows[0]["line_number"] == "3"
    assert "Некорректная дата" in error_rows[0]["error"]
    terminal_output = capsys.readouterr().out
    assert "Операций: 1" in terminal_output
    assert "Всего: 12.50 RUB" in terminal_output


def test_cli_reports_structure_error_and_returns_nonzero(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = tmp_path / "expenses.csv"
    source.write_text("date,category,amount\n", encoding="utf-8")

    exit_code = main(["analyze", str(source)])

    assert exit_code == 2
    assert "Не найдены обязательные столбцы" in capsys.readouterr().err


def test_cli_refuses_to_overwrite_input_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = tmp_path / "expenses.csv"
    source.write_text(
        "date,category,amount,description\n",
        encoding="utf-8",
    )

    exit_code = main(["analyze", str(source), "--output", str(source)])

    assert exit_code == 2
    assert "должны иметь разные пути" in capsys.readouterr().err
