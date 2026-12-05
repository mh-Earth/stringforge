"""Date & Year Generator — year/day/month ranges, many output formats, leap-year validation."""
from __future__ import annotations

import datetime
from typing import Iterator

from core.base_generator import BaseGenerator, GenerationError, Param
from core.registry import register_generator

MONTH_NAMES = ["January", "February", "March", "April", "May", "June", "July",
               "August", "September", "October", "November", "December"]

FORMATS = {
    "YYYYMMDD": lambda d: d.strftime("%Y%m%d"),
    "DD-MM-YYYY": lambda d: d.strftime("%d-%m-%Y"),
    "DD_MM_YYYY": lambda d: d.strftime("%d_%m_%Y"),
    "YYYY.MM.DD": lambda d: d.strftime("%Y.%m.%d"),
    "MM/DD/YYYY": lambda d: d.strftime("%m/%d/%Y"),
    "MonYYYY": lambda d: f"{MONTH_NAMES[d.month - 1][:3]}{d.year}",
    "MonthYYYY": lambda d: f"{MONTH_NAMES[d.month - 1]}{d.year}",
    "DD-Mon-YYYY": lambda d: f"{d.day:02d}-{MONTH_NAMES[d.month - 1][:3]}-{d.year}",
    "YYYY-only": lambda d: f"{d.year}",
}


@register_generator
class DateGenerator(BaseGenerator):
    id = "date"
    name = "Date & Year Generator"
    description = "Year and date ranges rendered in multiple formats, with leap-year validation."
    order = 30

    def get_params(self):
        return [
            Param("start_year", "Start year", "int", 1999, min=1, max=9999),
            Param("end_year", "End year", "int", 1999, min=1, max=9999),
            Param("whole_year", "Every day of each year (else: Jan 1 of each year)", "bool", False),
            Param("formats", "Output formats", "multichoice", ["YYYYMMDD"], tuple(FORMATS)),
        ]

    def validate(self, params):
        errs = []
        sy, ey = params.get("start_year"), params.get("end_year")
        if not isinstance(sy, int) or not isinstance(ey, int):
            errs.append("Start/end year must be integers.")
        elif ey < sy:
            errs.append("End year must be >= start year.")
        if not params.get("formats"):
            errs.append("Select at least one output format.")
        return errs

    @staticmethod
    def is_leap(year: int) -> bool:
        return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)

    def _dates(self, params) -> Iterator[datetime.date]:
        sy, ey = int(params["start_year"]), int(params["end_year"])
        if params.get("whole_year"):
            for y in range(sy, ey + 1):
                d = datetime.date(y, 1, 1)
                while d.year == y:
                    yield d
                    d += datetime.timedelta(days=1)
        else:
            for y in range(sy, ey + 1):
                yield datetime.date(y, 1, 1)

    def estimate(self, params):
        try:
            sy, ey = int(params["start_year"]), int(params["end_year"])
            years = max(0, ey - sy + 1)
            fmts = len(params.get("formats") or [])
            if params.get("whole_year"):
                days = sum(366 if self.is_leap(y) else 365 for y in range(sy, ey + 1))
                return days * fmts
            return years * fmts
        except Exception:
            return None

    def iterate(self, params, rng=None) -> Iterator[str]:
        errs = self.validate(params)
        if errs:
            raise GenerationError(" ".join(errs))
        fmts = [FORMATS[f] for f in (params.get("formats") or []) if f in FORMATS]
        for d in self._dates(params):
            for fmt in fmts:
                yield fmt(d)
