"""wareki - convert between Gregorian dates and Japanese era (wareki) dates.

Single file, standard library only. Tested on Python 3.11, 3.13 and 3.14.

Supported range: 1873-01-01 (Meiji 6, the day Japan switched to the
Gregorian calendar) onward. Dates before that used the lunisolar calendar
and are rejected instead of being converted wrongly.

Dates after the start of Reiwa are labeled Reiwa. If a new era is
announced, add one line to ERAS (or update to a newer version).
"""

from __future__ import annotations

import datetime as _dt
import re
import sys
import unicodedata
from typing import NamedTuple, Tuple, Union

__version__ = "1.0.0"
__all__ = ["Era", "ERAS", "MIN_DATE", "WarekiError", "era_of", "to_wareki", "from_wareki"]


class Era(NamedTuple):
    kanji: str      # 令和
    letter: str     # R
    romaji: str     # Reiwa
    start: _dt.date  # first supported day of the era
    offset: int     # Gregorian year = offset + era year


MIN_DATE = _dt.date(1873, 1, 1)

# Newest last. Meiji itself began in 1868, but this module only supports
# Meiji from 1873-01-01 (see module docstring).
ERAS: Tuple[Era, ...] = (
    Era("明治", "M", "Meiji", MIN_DATE, 1867),
    Era("大正", "T", "Taisho", _dt.date(1912, 7, 30), 1911),
    Era("昭和", "S", "Showa", _dt.date(1926, 12, 25), 1925),
    Era("平成", "H", "Heisei", _dt.date(1989, 1, 8), 1988),
    Era("令和", "R", "Reiwa", _dt.date(2019, 5, 1), 2018),
)

STYLES = ("kanji", "letter", "letter0")


class WarekiError(ValueError):
    """Raised for input that is not a valid, supported date."""


DateLike = Union[_dt.date, _dt.datetime]


def _as_date(value: DateLike) -> _dt.date:
    if isinstance(value, _dt.datetime):
        return value.date()
    if isinstance(value, _dt.date):
        return value
    raise TypeError("expected datetime.date or datetime.datetime, got %s" % type(value).__name__)


def era_of(value: DateLike) -> Tuple[Era, int]:
    """Return (era, era_year) for a Gregorian date."""
    day = _as_date(value)
    if day < MIN_DATE:
        raise WarekiError("dates before 1873-01-01 are not supported (lunisolar calendar)")
    for era in reversed(ERAS):
        if day >= era.start:
            return era, day.year - era.offset
    raise WarekiError("unreachable")  # pragma: no cover


def to_wareki(value: DateLike, style: str = "kanji", gannen: bool = True) -> str:
    """Format a Gregorian date as a Japanese era date.

    style="kanji"   -> 令和8年12月5日   (year 1 is 元年 unless gannen=False)
    style="letter"  -> R8.12.5
    style="letter0" -> R08.12.05
    """
    day = _as_date(value)
    era, year = era_of(day)
    if style == "kanji":
        y = "元" if (gannen and year == 1) else str(year)
        return "%s%s年%d月%d日" % (era.kanji, y, day.month, day.day)
    if style == "letter":
        return "%s%d.%d.%d" % (era.letter, year, day.month, day.day)
    if style == "letter0":
        return "%s%02d.%02d.%02d" % (era.letter, year, day.month, day.day)
    raise ValueError("style must be one of %s" % ", ".join(STYLES))


_DIGIT = {"〇": 0, "零": 0, "一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
_KANJI_NUM = re.compile(r"[二三四五六七八九]?十[一二三四五六七八九]?|[〇零一二三四五六七八九]{1,2}")


def _kanji_to_int(match: "re.Match[str]") -> str:
    text = match.group(0)
    if "十" in text:
        tens, _, ones = text.partition("十")
        return str((_DIGIT[tens] if tens else 1) * 10 + (_DIGIT[ones] if ones else 0))
    return str(int("".join(str(_DIGIT[c]) for c in text)))


_ERA_BY_NAME = {}
for _era in ERAS:
    _ERA_BY_NAME[_era.kanji] = _era
    _ERA_BY_NAME[_era.letter] = _era
    _ERA_BY_NAME[_era.romaji.upper()] = _era

_ERA_PART = r"(?P<era>明治|大正|昭和|平成|令和|MEIJI|TAISHO|SHOWA|HEISEI|REIWA|[MTSHR])"
_KANJI_FORM = re.compile(_ERA_PART + r"(?P<y>\d{1,2}|元)年(?P<m>\d{1,2})月(?P<d>\d{1,2})日?")
_SYMBOL_FORM = re.compile(_ERA_PART + r"(?P<y>\d{1,2}|元)(?P<sep>[./-])(?P<m>\d{1,2})(?P=sep)(?P<d>\d{1,2})")


def _normalize(text: str) -> str:
    # NFKC turns full-width digits into ASCII and the era squares
    # (㋿ ㍻ ㍼ ㍽ ㍾) into 令和 平成 昭和 大正 明治.
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"\s+", "", text).upper()
    return _KANJI_NUM.sub(_kanji_to_int, text)


def from_wareki(text: str, strict: bool = True) -> _dt.date:
    """Parse a Japanese era date and return a datetime.date.

    Accepts 令和8年12月5日, 令和元年5月1日, 令和八年十二月五日, ㋿8年12月5日,
    R8.12.5, R08/12/05, H31-4-30, Reiwa8.12.5 and full-width digits.

    strict=True rejects dates written in an era that had already ended
    (平成31年5月1日, 昭和64年1月8日). strict=False converts them by
    arithmetic, as some forms in Japan still do. Dates before an era
    began (令和1年4月30日) are rejected in both modes.
    """
    if not isinstance(text, str):
        raise TypeError("expected str, got %s" % type(text).__name__)
    normalized = _normalize(text)
    match = _KANJI_FORM.fullmatch(normalized) or _SYMBOL_FORM.fullmatch(normalized)
    if not match:
        raise WarekiError("not a recognized era date: %r" % text)
    era = _ERA_BY_NAME[match.group("era")]
    year = 1 if match.group("y") == "元" else int(match.group("y"))
    if year < 1:
        raise WarekiError("era year must be 1 or more: %r" % text)
    try:
        day = _dt.date(era.offset + year, int(match.group("m")), int(match.group("d")))
    except ValueError as exc:
        raise WarekiError("no such date: %r (%s)" % (text, exc)) from None
    if day < era.start:
        raise WarekiError("%r is before %s began (%s)" % (text, era.romaji, era.start.isoformat()))
    if strict:
        actual, _ = era_of(day)
        if actual is not era:
            raise WarekiError(
                "%r is after %s ended; it is %s (use strict=False to accept it)"
                % (text, era.romaji, to_wareki(day))
            )
    return day


_ISO = re.compile(r"\d{4}-\d{2}-\d{2}")


def main(argv=None) -> int:
    import argparse

    parser = argparse.ArgumentParser(
        prog="wareki",
        description="Convert YYYY-MM-DD to a Japanese era date, or an era date to YYYY-MM-DD.",
    )
    parser.add_argument("dates", nargs="+", help="e.g. 2026-12-05 or 令和8年12月5日 or R8.12.5")
    parser.add_argument("--style", choices=STYLES, default="kanji")
    parser.add_argument("--no-gannen", action="store_true", help="write 1年 instead of 元年")
    parser.add_argument("--lenient", action="store_true", help="accept dates past the end of an era")
    args = parser.parse_args(argv)

    status = 0
    for raw in args.dates:
        try:
            if _ISO.fullmatch(raw):
                print(to_wareki(_dt.date.fromisoformat(raw), args.style, not args.no_gannen))
            else:
                print(from_wareki(raw, strict=not args.lenient).isoformat())
        except ValueError as exc:
            print("error: %s" % exc, file=sys.stderr)
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main())
