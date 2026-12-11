class ExpenseAnalyzerError(Exception):
    """Ожидаемая ошибка анализа или операции с отчётом."""


class CsvStructureError(ExpenseAnalyzerError):
    """CSV-файл не соответствует ожидаемой табличной структуре."""


class InvalidExpenseError(ExpenseAnalyzerError):
    """Отдельная строка содержит некорректный расход."""
