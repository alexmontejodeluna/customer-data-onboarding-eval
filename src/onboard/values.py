"""Turn the cells of a column into numbers and dates. The way they are written is decided for the whole column, and if it can't be known a person is asked."""

from __future__ import annotations

import csv
import io
import re
from datetime import UTC, date, datetime

MONTHS = {m: i % 12 + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec ene feb mar abr may jun jul ago sep oct nov dic".split())}
PARTS = re.compile(r"^(\d{1,4})[-/. ](\d{1,2}|[A-Za-z]{3,9})\.?[-/., ]+(\d{1,4})(?:[T ].*)?$")


class Broken(ValueError):
    """The file can't be read as a table."""


def read(text: str) -> tuple[list[str], list[list[str]]]:
    """Headers and columns of a CSV. The separator is the one that gives most columns in the first line."""
    text = text.lstrip("\ufeff")
    first = text.split("\n", 1)[0]
    if not first.strip():
        raise Broken("the first line is empty: the headers should be there")
    separator = max(",;\t|", key=first.count)
    rows = [r for r in csv.reader(io.StringIO(text), delimiter=separator) if any(c.strip() for c in r)]
    headers = [h.strip() for h in rows[0]]
    body = []
    for i, r in enumerate(rows[1:], 2):
        if len(r) > len(headers) and any(c.strip() for c in r[len(headers) :]):
            raise Broken(f"line {i} has {len(r)} cells and there are {len(headers)} headers: the columns may have moved")
        body.append([c.strip() for c in r[: len(headers)]] + [""] * (len(headers) - len(r)))
    if not body:
        raise Broken("there are no rows below the headers")
    return headers, [[r[j] for r in body] for j in range(len(headers))]


def names(headers: list[str]) -> list[str]:
    """A name for each column, also when two headers are the same or empty."""
    seen: dict[str, int] = {}
    out = []
    for h in headers:
        h = h or "(no header)"
        seen[h] = seen.get(h, 0) + 1
        out.append(h if seen[h] == 1 else f"{h} #{seen[h]}")
    return out


def decimals(values: list[str]) -> str | None:
    """The decimal mark of a column: "." or ",". None if 1,234 could be a thousand or one and something."""
    doubt = False
    for v in values:
        marks = re.findall(r"[.,]", v)
        if len(set(marks)) == 2:
            return marks[-1]
        if len(marks) == 1:
            if len(re.sub(r"\D", "", v[v.index(marks[0]) :])) != 3 or re.match(r"^\D*0[.,]", v):
                return marks[0]
            doubt = True
        elif len(marks) > 1:
            return "," if marks[0] == "." else "."
    return None if doubt else "."


def to_number(text: str, mark: str) -> float | None:
    t = re.sub(r"[^\d.,eE+-]", "", text)
    t = t.replace("," if mark == "." else ".", "").replace(mark, ".")
    try:
        return float(t) if re.search(r"\d", t) else None
    except ValueError:
        return None


def order(values: list[str]) -> str | None:
    """How the dates of a column are written: "ymd", "dmy" or "mdy". None if 03/04/2026 could be both."""
    doubt = False
    for v in values:
        if not (m := PARTS.match(v)):
            continue
        a, b, _ = m.groups()
        if len(a) == 4:
            return "ymd"
        if not b.isdigit() or int(a) > 12:
            return "dmy"
        if int(b) > 12:
            return "mdy"
        doubt = True
    return None if doubt else "ymd"


def to_date(text: str, how: str) -> str | None:
    if re.match(r"^\d{9,13}(\.0)?$", text):  # seconds or milliseconds since 1970
        n = float(text)
        return datetime.fromtimestamp(n / 1000 if n > 1e11 else n, UTC).date().isoformat()
    if m := re.match(r"^((?:19|20)\d{2})(\d{2})(\d{2})", text):
        year, month, day = m.groups()
    elif m := PARTS.match(text):
        a, b, c = m.groups()
        year, month, day = {"ymd": (a, b, c), "dmy": (c, b, a), "mdy": (c, a, b)}[how]
    else:
        return None
    try:
        number = int(month) if month.isdigit() else MONTHS[month[:3].lower()]
        y = int(year)
        return date(y + 2000 if y < 100 else y, number, int(day)).isoformat()
    except (ValueError, KeyError):
        return None
