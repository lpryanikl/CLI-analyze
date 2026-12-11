from pathlib import Path
from decimal import Decimal

from expense_analyzer.analysis import AnalysisSession, analyze_file
from expense_analyzer.errors import ExpenseAnalyzerError


def test_analyze_file_aggregates_correct_rows_and_keeps_bad_rows(
    tmp_path: Path,
) -> None:
    source = tmp_path / "expenses.csv"
    source.write_text(
        "date,category,amount,description\n"
        "2026-10-02,Еда,12.50,Lunch\n"
        "2026-10-03,Путешествия,7.50,Bus\n"
        "2026-11-01,Еда,10.00,Dinner\n"
        "not-a-date,Еда,3.00,Bad row\n",
        encoding="utf-8",
    )

    result = analyze_file(source)

    assert result.total_cents == 3000
    assert result.transaction_count == 3
    assert result.average_cents == 1000
    assert result.highest_category == "Еда"
    assert [
        (item.name, item.total_cents, item.share_percent)
        for item in result.categories
    ] == [
        ("Еда", 2250, Decimal("75")),
        ("Путешествия", 750, Decimal("25")),
    ]
    assert [(item.month, item.total_cents) for item in result.months] == [
        ("2026-10", 2000),
        ("2026-11", 1000),
    ]
    assert result.processed_rows == 4
    assert result.valid_rows == 3
    assert result.invalid_rows == 1
    assert result.errors[0].line_number == 5


def test_month_filter_changes_aggregates_but_checks_all_rows(
    tmp_path: Path,
) -> None:
    source = tmp_path / "expenses.csv"
    source.write_text(
        "date,category,amount,description\n"
        "2026-10-02,Еда,12.50,Lunch\n"
        "2026-11-01,Еда,10.00,Dinner\n"
        "bad-date,Еда,2.00,Bad row\n",
        encoding="utf-8",
    )

    result = analyze_file(source, month="2026-10")

    assert result.total_cents == 1250
    assert result.transaction_count == 1
    assert result.processed_rows == 3
    assert result.invalid_rows == 1
    assert result.months[0].month == "2026-10"


def test_analysis_session_counts_rows_and_does_not_suppress_errors() -> None:
    session = AnalysisSession()

    with session:
        session.record_valid_row()
        session.record_invalid_row()

    assert session.processed_rows == 2
    assert session.valid_rows == 1
    assert session.invalid_rows == 1
    assert session._closed


def test_analysis_session_propagates_unexpected_exception() -> None:
    session = AnalysisSession()

    try:
        with session:
            raise RuntimeError("unexpected")
    except RuntimeError as exc:
        assert str(exc) == "unexpected"
    else:
        raise AssertionError("Unexpected exception was suppressed")

    assert session._closed


def test_invalid_month_raises_domain_error(tmp_path: Path) -> None:
    source = tmp_path / "expenses.csv"
    source.write_text(
        "date,category,amount,description\n",
        encoding="utf-8",
    )

    try:
        analyze_file(source, month="2026-13")
    except ExpenseAnalyzerError as exc:
        assert "YYYY-MM" in str(exc)
    else:
        raise AssertionError("Invalid month was accepted")


def test_empty_file_with_header_has_zero_totals(tmp_path: Path) -> None:
    source = tmp_path / "expenses.csv"
    source.write_text(
        "date,category,amount,description\n",
        encoding="utf-8",
    )

    result = analyze_file(source)

    assert result.total_cents == 0
    assert result.transaction_count == 0
    assert result.average_cents == 0
    assert result.categories == []
    assert result.months == []
