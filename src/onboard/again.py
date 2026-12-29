"""The second file. The mapping is saved, next month comes another export, and something in it has changed."""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from .cells import COUNT, DATES, MONEY, kind, number, profile, sums
from .words import split


@dataclass
class Remembered:
    """What we keep of the first file: for each field, its header, its position and what its cells were like. No cells."""

    headers: list[str]
    fields: dict[str, int]
    looks: dict[str, dict] = field(default_factory=dict)
    held: list[str] = field(default_factory=list)  # fields of a sum that came out right, such as units × price


def remember(headers: list[str], columns: list[list[str]], fields: dict[str, int]) -> Remembered:
    held = [f for f, ok in sums({f: columns[j] for f, j in fields.items()}).items() if ok]
    return Remembered(list(headers), dict(fields), {f: profile(columns[j]) for f, j in fields.items()}, held)


CODES = {"customer_id", "product_id", "order_id", "supplier_id", "sku", "barcode", "postal_code", "tax_id", "phone"}


def differs(name: str, before: dict, now: dict, kinds: float = 0.3, size: float = 1.0, grown: float = 1.5, filled: float = 0.7) -> bool:
    """The cells no longer look like the ones of the first file: another kind of thing, amounts ten times larger or smaller, or empty.
    In a code, letters and digits are the same kind of thing, and its numbers can grow up to thirty times."""
    if before["kinds"] and before["filled"] - now["filled"] > filled:
        return True
    if not before["kinds"] or not now["kinds"]:
        return False
    old, new = grouped(name, before["kinds"]), grouped(name, now["kinds"])
    if sum(abs(old.get(k, 0) - new.get(k, 0)) for k in {*old, *new}) / 2 > kinds:
        return True
    most = size if name in MONEY | COUNT else grown if name in CODES else None
    return most is not None and before["size"] is not None and now["size"] is not None and abs(before["size"] - now["size"]) > most


def grouped(name: str, kinds: dict[str, float]) -> dict[str, float]:
    if name in MONEY | COUNT | DATES:
        return kinds
    same = ("number", "code", "phone", "text") if name in CODES else ("code", "text")
    return {**{k: v for k, v in kinds.items() if k not in same}, "any": sum(kinds.get(k, 0.0) for k in same)}


def by_position(old: Remembered, headers: list[str], columns: list[list[str]]) -> tuple[dict[str, int], list[str]]:
    """What a script with fixed columns does."""
    return {f: j for f, j in old.fields.items() if j < len(headers)}, [f for f, j in old.fields.items() if j >= len(headers)]


def by_header(old: Remembered, headers: list[str], columns: list[list[str]]) -> tuple[dict[str, int], list[str]]:
    """What a script that reads by name does: it stops if the name isn't there."""
    where = {h: j for j, h in reversed(list(enumerate(headers)))}
    found = {f: where[old.headers[j]] for f, j in old.fields.items() if old.headers[j] in where}
    return found, [f for f in old.fields if f not in found]


def by_header_and_cells(old: Remembered, headers: list[str], columns: list[list[str]], **limits: float) -> tuple[dict[str, int], list[str]]:
    """By name, written in any way, and only if the cells still look the same and the sums that came out right still do."""
    where = {split(h): j for j, h in reversed(list(enumerate(headers)))}
    found, ask = {}, []
    for f, j in old.fields.items():
        k = where.get(split(old.headers[j]))
        if k is None or differs(f, old.looks[f], profile(columns[k]), **limits):
            ask.append(f)
        else:
            found[f] = k
    now = sums({f: columns[k] for f, k in found.items()})
    broken = [f for f in old.held if now.get(f) is False]
    return {f: k for f, k in found.items() if f not in broken}, ask + broken


def whole_file(old: Remembered, headers: list[str], columns: list[list[str]], **limits: float) -> tuple[dict[str, int], list[str]]:
    """The same check, and if one column has changed nothing is loaded until a person looks: what broke one column has often broken its neighbours."""
    found, ask = by_header_and_cells(old, headers, columns, **limits)
    return ({}, list(old.fields)) if ask else (found, ask)


@dataclass
class File:
    headers: list[str]
    columns: list[list[str]]
    truth: list[int | None]  # for each column, which one of the first file it is


def nothing(f: File, rng: random.Random, used: list[int]) -> File | None:
    return f


def moved(f: File, rng: random.Random, used: list[int]) -> File | None:
    """The customer adds a column of theirs near the beginning."""
    at = rng.randrange(0, max(1, min(used)) + 1)
    n = len(f.columns[0])
    return File([*f.headers[:at], "Notes", *f.headers[at:]], [*f.columns[:at], [""] * n, *f.columns[at:]], [*f.truth[:at], None, *f.truth[at:]])


def renamed(f: File, rng: random.Random, used: list[int]) -> File | None:
    """The same header written in another way: OrderDate, order_date, Order Date."""
    if not (several := [j for j in used if len(split(f.headers[j]).split()) > 1]):
        return None
    j = rng.choice(several)
    words = split(f.headers[j]).split()
    options = {"_".join(words), " ".join(w.capitalize() for w in words), words[0] + "".join(w.capitalize() for w in words[1:])} - {f.headers[j]}
    return File([rng.choice(sorted(options)) if i == j else h for i, h in enumerate(f.headers)], f.columns, f.truth)


def shifted(f: File, rng: random.Random, used: list[int]) -> File | None:
    """One separator too many at the end of each row: pandas takes the first column as an index, and every header names the column on its right."""
    n = len(f.columns[0])
    return File(f.headers, [*f.columns[1:], [""] * n], [*f.truth[1:], None])


def swapped(f: File, rng: random.Random, used: list[int]) -> File | None:
    """The headers stay and two columns change places: somebody rebuilt the export by hand."""
    j = rng.choice(used)
    others = [k for k in range(len(f.headers)) if k != j and any(f.columns[k])]
    if not others:
        return None
    k = min(others, key=lambda x: (abs(x - j), x))
    order = list(range(len(f.headers)))
    order[j], order[k] = k, j
    return File(f.headers, [f.columns[i] for i in order], [f.truth[i] for i in order])


def cents(f: File, rng: random.Random, used: list[int]) -> File | None:
    """Every amount comes in cents. The sums still come out right."""
    money = [j for j in used if any(f.columns[j]) and all(kind(v) == "number" for v in f.columns[j] if v) and any("." in v or "," in v for v in f.columns[j])]
    if not money:
        return None
    columns = [[str(round((number(v) or 0.0) * 100)) if v else v for v in c] if j in money else c for j, c in enumerate(f.columns)]
    return File(f.headers, columns, [None if j in money else t for j, t in enumerate(f.truth)])


CHANGES = {"nothing": nothing, "a new column": moved, "a header written in another way": renamed, "one separator too many": shifted, "two columns change places": swapped, "amounts in cents": cents}
READERS = {"by position": by_position, "by header": by_header, "by header and cells": by_header_and_cells, "whole file": whole_file}


def judge(old: Remembered, file: File, found: dict[str, int], asked: list[str]) -> dict:
    """Loaded wrong without a word, stopped for no reason, and stopped with a reason."""
    wrong = [f for f, j in found.items() if file.truth[j] != old.fields[f] and any(file.columns[j])]
    needless = [f for f in asked if old.fields[f] in file.truth]
    return {"wrong": wrong, "needless": needless, "asked": asked}
