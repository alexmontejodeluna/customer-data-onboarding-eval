"""What the cells say, whatever the header says."""

from __future__ import annotations

import math
import re
from collections import Counter

EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.\w+$")
NUMBER = re.compile(r"^[-+]?[$€£]?\s?[-+]?\d{1,3}(?:[.,\s]?\d{3})*(?:[.,]\d+)?\s?[$€£%]?$|^[-+]?\d*[.,]?\d+(?:e[-+]?\d+)?$", re.IGNORECASE)
DATE = re.compile(r"^(?:(?:19|20)\d{2}[-/.]?\d{2}[-/.]?\d{2}|\d{1,2}[-/. ](?:\d{1,2}|[A-Za-z]{3,9})[-/. ]\d{2,4})(?:[T ].*)?$")
PHONE = re.compile(r"^\+?[\d\s()./x*-]{7,25}$")
CURRENCY = re.compile(r"^[A-Z]{3}$|^[$€£]$")


def number(text: str) -> float | None:
    t = re.sub(r"[^\d.,eE+-]", "", text)
    if not re.search(r"\d", t):
        return None
    if "," in t and "." in t:
        t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
    elif "," in t:
        head, _, tail = t.rpartition(",")
        t = head.replace(",", "") + ("" if len(tail) == 3 and head else ".") + tail
    try:
        return float(t)
    except ValueError:
        return None


def kind(cell: str) -> str:
    c = cell.strip()
    if EMAIL.match(c):
        return "email"
    if c.lower() in ("true", "false", "yes", "no", "si", "sí", "t", "f"):
        return "flag"
    if DATE.match(c):
        return "date"
    if c.startswith("+") and PHONE.match(c) and sum(x.isdigit() for x in c) >= 8:
        return "phone"
    if NUMBER.match(c):
        return "number"
    if PHONE.match(c) and sum(x.isdigit() for x in c) >= 7:
        return "phone"
    if re.match(r"^[\w.{}$-]*\d[\w.{}$-]*$", c) or re.match(r"^\S*[_:/]\S*$", c):
        return "code"
    return "text"


def profile(values: list[str]) -> dict:
    """Which kinds of cell a column has, and how large its numbers are."""
    kept = [v for v in values if v]
    kinds = Counter(map(kind, kept))
    numbers = [abs(n) for v in kept if (n := number(v)) is not None and kind(v) == "number"]
    logs = sorted(math.log10(n) for n in numbers if n > 0)
    return {
        "filled": len(kept) / max(len(values), 1),
        "kinds": {k: n / len(kept) for k, n in kinds.items()} if kept else {},
        "different": len(set(kept)) / len(kept) if kept else 0.0,
        "size": logs[len(logs) // 2] if logs else None,
        "whole": sum(n == int(n) for n in numbers) / len(numbers) if numbers else None,
        "length": sum(map(len, kept)) / len(kept) if kept else 0.0,
    }


MONEY = {"unit_price", "cost_price", "net_total", "tax_amount", "total", "discount", "shipping_cost"}
COUNT = {"quantity", "stock"}
DATES = {"order_date", "delivery_date"}
WORDY = {"customer_name", "first_name", "last_name", "city", "product_name", "company", "street", "description"}


def fits(name: str, values: list[str]) -> bool | None:
    """Could these cells be that field? None if there are no cells to look at."""
    p = profile(values)
    k = p["kinds"]
    if not k:
        return None

    def share(*names: str) -> float:
        return sum(k.get(x, 0.0) for x in names)

    if name == "email":
        return share("email") >= 0.7
    if name in MONEY:
        return share("number") >= 0.8
    if name == "stock" and only_flags(values):
        return False
    if name in COUNT:
        return share("number") >= 0.8 and (p["whole"] or 0) >= 0.8
    if name in DATES:
        return share("date") >= 0.7 or share("number") >= 0.9 and p["size"] is not None and 7.2 <= p["size"] <= 12.5 or share("text", "code") >= 0.9 and p["length"] < 12
    if name in WORDY:
        return share("text", "code") >= 0.5 and share("email", "date", "flag") < 0.5
    if name == "phone":
        return share("phone", "number") >= 0.6 and p["length"] >= 6
    if name == "currency":
        return sum(bool(CURRENCY.match(v)) for v in values if v) >= 0.7 * sum(map(bool, values)) or share("code", "number") >= 0.7
    if name == "tax_id":
        return p["length"] <= 20 and share("email", "date", "flag") < 0.5
    if name == "barcode":
        return sum(bool(re.match(r"^\d{8,14}(\.0)?$", v)) for v in values if v) >= 0.7 * sum(map(bool, values))
    if name == "postal_code":
        return share("number", "code", "text", "phone") >= 0.7 and p["length"] <= 11
    if name in ("customer_id", "product_id", "order_id", "supplier_id"):
        return share("date", "flag") < 0.5 and share("text") < 0.8
    return share("email", "date") < 0.5


def only_flags(values: list[str]) -> bool:
    """Only zeros and ones, in five rows or more: a yes or no."""
    kept = [v for v in values if v]
    return len(kept) >= 5 and all(v in ("0", "1", "0.0", "1.0") for v in kept)


def close(a: float, b: float) -> bool:
    return abs(a - b) <= max(0.02, 0.001 * abs(b))


def sums(columns: dict[str, list[str]]) -> dict[str, bool]:
    """Sums that have to hold if the columns are what we think: units × price, and net + taxes + shipping. True or False for each field involved."""
    nums = {k: [number(v) if v else None for v in vs] for k, vs in columns.items() if k in MONEY | COUNT}
    out: dict[str, bool] = {}

    def test(names: tuple[str, ...], rule) -> None:
        if any(n not in nums for n in names):
            return
        rows = [r for r in zip(*(nums[n] for n in names), strict=False) if None not in r and any(r)]
        if len(rows) >= 2:
            good = sum(rule(*r) for r in rows) >= 0.8 * len(rows)
            for n in names:
                out[n] = out.get(n, False) or good

    test(("quantity", "unit_price", "total"), lambda q, p, t: close(q * p, t))
    test(("quantity", "unit_price", "net_total"), lambda q, p, t: close(q * p, t))
    test(("net_total", "tax_amount", "shipping_cost", "total"), lambda n, x, s, t: close(n + x + s, t))
    if not out.get("tax_amount"):
        test(("net_total", "tax_amount", "total"), lambda n, x, t: close(n + x, t))
    return out
