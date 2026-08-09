"""Weekly date window utilities."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta


@dataclass(frozen=True, slots=True)
class WeekWindow:
    """An inclusive seven-day window."""

    start: date
    end: date

    def __post_init__(self) -> None:
        if not isinstance(self.start, date) or not isinstance(self.end, date):
            raise TypeError("start and end must be datetime.date values")
        if self.end < self.start:
            raise ValueError("end must not precede start")
        if (self.end - self.start).days != 6:
            raise ValueError("a weekly window must contain exactly seven days")

    def contains(self, value: date) -> bool:
        return self.start <= value <= self.end


def weekly_window(
    reference_date: date,
    *,
    week_offset: int = -1,
    week_starts_on: int = 0,
) -> WeekWindow:
    """Return a calendar week around ``reference_date``.

    ``week_starts_on`` follows :meth:`date.weekday` (Monday is 0). The default
    offset of ``-1`` returns the most recently completed week.
    """

    if not isinstance(reference_date, date):
        raise TypeError("reference_date must be a datetime.date")
    if not 0 <= week_starts_on <= 6:
        raise ValueError("week_starts_on must be between 0 and 6")
    if not isinstance(week_offset, int):
        raise TypeError("week_offset must be an integer")
    days_since_start = (reference_date.weekday() - week_starts_on) % 7
    current_start = reference_date - timedelta(days=days_since_start)
    start = current_start + timedelta(weeks=week_offset)
    return WeekWindow(start=start, end=start + timedelta(days=6))

