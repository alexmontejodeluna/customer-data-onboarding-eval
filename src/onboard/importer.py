"""The importer: propose the mapping, ask what isn't clear, load, and check the next file against what we remember of the first one."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Callable
from dataclasses import asdict
from datetime import UTC, datetime
from importlib.resources import files
from pathlib import Path

from .again import Remembered, remember, whole_file
from .cells import COUNT, DATES, MONEY
from .fields import FIELDS, NONE
from .reader import samples
from .tables import Column, Table
from .values import Broken, decimals, names, order, read, to_date, to_number
from .words import look_up

Said = list[tuple[str, float]]


class Unanswered(ValueError):
    """There are questions without an answer, or answers that can't be."""


def with_words(table: Table) -> Said:
    """Without models: the dictionary. It asks about every word it doesn't know."""
    return [(x or NONE, 1.0 if x else 0.0) for x in look_up(table.name, [c.header for c in table.columns])]


def with_model(url: str, name: str) -> Callable[[Table], Said]:
    """The way that the study chose, with a llama-server at `url` and the vectors."""
    from .combine import Vectors, signals
    from .llm import Model
    from .reader import read as reads
    from .study import load_combination, proposals

    chosen = settings()
    vectors, model = Vectors(), Model(url, name)
    combined = load_combination(chosen["way"], chosen["weights"]) if chosen["weights"] else None
    return lambda table: proposals(chosen["way"], signals(table, vectors, reads(model, table)[0]), combined)


def settings() -> dict:
    return json.loads(files("onboard").joinpath("settings.json").read_text(encoding="utf-8"))


class Importer:
    def __init__(self, database: Path, says: Callable[[Table], Said] = with_words, least: float | None = None):
        self.database, self.says = database, says
        self.least = least if least is not None else 0.5 if says is with_words else settings()["least"]
        with self.open() as db:
            db.execute(f"CREATE TABLE IF NOT EXISTS records (customer TEXT, file TEXT, line INTEGER, {', '.join(f'{f} {kind(f)}' for f in FIELDS)})")
            db.execute("CREATE TABLE IF NOT EXISTS rejected (customer TEXT, file TEXT, line INTEGER, field TEXT, cell TEXT)")
            db.execute("CREATE TABLE IF NOT EXISTS mappings (customer TEXT PRIMARY KEY, remembered TEXT, written TEXT, saved TEXT)")

    def open(self) -> sqlite3.Connection:
        return sqlite3.connect(self.database)

    def propose(self, name: str, text: str) -> dict:
        """What would be done with each column, and the questions."""
        headers, columns = read(text)
        table = Table("", Path(name).stem, "", "", [Column(h, c[:40]) for h, c in zip(headers, columns, strict=True)])
        said = self.says(table)
        owner: dict[str, int] = {}
        for j, (f, p) in enumerate(said):
            if f != NONE and p >= self.least and (f not in owner or p > said[owner[f]][1]):
                owner[f] = j
        out = []
        for j, (label, (f, p)) in enumerate(zip(names(headers), said, strict=True)):
            sure = p >= self.least and (f == NONE or owner[f] == j)
            why = "" if sure else f"{names(headers)[owner[f]]} looks more like {f}" if f in owner and owner[f] != j else "not sure"
            out.append({"column": label, "examples": samples(columns[j]), "field": f, "confidence": round(p, 3), "ask": not sure, "why": why})
        return {"columns": out, "written": self.doubts({f: j for f, j in owner.items()}, names(headers), columns)}

    @staticmethod
    def doubts(fields: dict[str, int], labels: list[str], columns: list[list[str]]) -> list[dict]:
        """Columns whose dates or numbers can be read in two ways."""
        out = []
        for f, j in fields.items():
            if f in DATES and order(columns[j]) is None:
                out.append({"column": labels[j], "question": f"Is {next(v for v in columns[j] if v)} day first or month first?", "answers": ["dmy", "mdy"]})
            if f in MONEY | COUNT and decimals(columns[j]) is None:
                out.append({"column": labels[j], "question": f"Is the mark of {next(v for v in columns[j] if '.' in v or ',' in v)} for thousands or for decimals?", "answers": [".", ","]})
        return out

    def load(self, customer: str, name: str, text: str, answers: dict[str, str] | None = None, written: dict[str, str] | None = None) -> dict:
        """The first file of a customer needs an answer for each question. The next ones go in with the saved mapping, or wait whole if something has changed."""
        headers, columns = read(text)
        labels = names(headers)
        with self.open() as db:
            saved = db.execute("SELECT remembered, written FROM mappings WHERE customer = ?", (customer,)).fetchone()
        if saved and answers is None:
            old = Remembered(**json.loads(saved[0]))
            fields, changed = whole_file(old, headers, columns)
            if changed:
                return {"status": "held", "why": self.explain(old, headers, columns)}
            written = {labels[fields[f]]: how for f, how in json.loads(saved[1]).items()}
        else:
            fields = self.confirm(self.propose(name, text), labels, answers or {})
        doubts = [d for d in self.doubts(fields, labels, columns) if (written or {}).get(d["column"]) not in d["answers"]]
        if doubts:
            raise Unanswered(json.dumps(doubts, ensure_ascii=False))
        how = {f: (written or {}).get(labels[j]) or (order(columns[j]) if f in DATES else decimals(columns[j]) if f in MONEY | COUNT else None) for f, j in fields.items()}
        return self.write(customer, name, headers, columns, fields, {f: h for f, h in how.items() if h})

    @staticmethod
    def confirm(proposal: dict, labels: list[str], answers: dict[str, str]) -> dict[str, int]:
        if wrong := [c for c, f in answers.items() if c not in labels or f not in (*FIELDS, NONE)]:
            raise Unanswered(f"these answers aren't a column of the file and a field of ours: {', '.join(wrong)}")
        if missing := [c["column"] for c in proposal["columns"] if c["ask"] and c["column"] not in answers]:
            raise Unanswered(f"no answer for: {', '.join(missing)}")
        fields: dict[str, int] = {}
        for j, c in enumerate(proposal["columns"]):
            f = answers.get(c["column"], c["field"])
            if f != NONE:
                if f in fields:
                    raise Unanswered(f"{labels[fields[f]]} and {c['column']} can't both be {f}")
                fields[f] = j
        return fields

    @staticmethod
    def explain(old: Remembered, headers: list[str], columns: list[list[str]]) -> list[dict]:
        from .again import by_header_and_cells

        found, changed = by_header_and_cells(old, headers, columns)
        return [{"field": f, "column": old.headers[old.fields[f]], "found": old.headers[old.fields[f]] in headers} for f in changed]

    def write(self, customer: str, name: str, headers: list[str], columns: list[list[str]], fields: dict[str, int], how: dict[str, str]) -> dict:
        """All the rows or none. A row with an amount or a date that can't be read is put aside with its line."""
        rows, rejected = [], []
        for i in range(len(columns[0])):
            row, bad = {}, []
            for f, j in fields.items():
                cell = columns[j][i]
                value = cell or None
                if cell and f in MONEY | COUNT:
                    value = to_number(cell, how[f])
                elif cell and f in DATES:
                    value = to_date(cell, how[f])
                if cell and value is None:
                    bad.append((customer, name, i + 2, f, cell))
                row[f] = value
            rejected += bad
            if not bad:
                rows.append((customer, name, i + 2, *(row.get(f) for f in FIELDS)))
        remembered = remember(headers, columns, fields)
        with self.open() as db:
            db.executemany(f"INSERT INTO records VALUES ({', '.join('?' * (len(FIELDS) + 3))})", rows)
            db.executemany("INSERT INTO rejected VALUES (?, ?, ?, ?, ?)", rejected)
            db.execute(
                "INSERT INTO mappings VALUES (?, ?, ?, ?) ON CONFLICT (customer) DO UPDATE SET remembered = excluded.remembered, written = excluded.written, saved = excluded.saved",
                (customer, json.dumps(asdict(remembered)), json.dumps(how), datetime.now(UTC).isoformat(timespec="seconds")),
            )
        return {"status": "loaded", "rows": len(rows), "rejected": [{"line": r[2], "field": r[3], "cell": r[4]} for r in rejected], "fields": {f: headers[j] for f, j in fields.items()}}


def kind(name: str) -> str:
    return "REAL" if name in MONEY | COUNT else "TEXT"


__all__ = ["Broken", "Importer", "Unanswered", "with_model", "with_words"]
