from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class Expense:
    date: date
    category: str
    amount_cents: int
    description: str
    payment_method: str | None = None

    @property
    def month(self) -> str:
        return self.date.strftime("%Y-%m")


@dataclass(frozen=True)
class RowError:
    line_number: int
    reason: str
    row: dict[str, str]


@dataclass(frozen=True)
class CategorySummary:
    name: str
    operations: int
    total_cents: int
    share_percent: Decimal


@dataclass(frozen=True)
class MonthSummary:
    month: str
    operations: int
    total_cents: int


@dataclass(frozen=True)
class MonthCategorySummary:
    month: str
    category: str
    operations: int
    total_cents: int
