"""A local language model reads the headers and a few cells of the whole table, and says which field each column is."""

from __future__ import annotations

import math

from .fields import FIELDS, NONE
from .llm import STEP, Model
from .tables import Column, Table

SYSTEM = (
    "A company sends us an export of its own system, and we load it into ours. For each column of the export, say which field of ours it is.\n"
    "Our fields:\n" + "\n".join(f"{k}: {v}" for k, v in FIELDS.items()) + "\n"
    f"{NONE}: anything else. Most exports have many columns that we don't need: internal flags, settings, who edited the row, contacts of employees or suppliers.\n"
    "Look at the header, at the cells and at the other columns. If the header and the cells say different things, believe the cells.\n"
    f"Answer only with the name of one of our fields, written as in the list, or {NONE}.\n"
)
GRAMMAR = "root ::= " + " | ".join(f'"{k}"' for k in [*FIELDS, NONE])


def samples(values: list[str], most: int = 3, width: int = 28) -> list[str]:
    out: list[str] = []
    for v in values:
        v = " ".join(v.split())[:width]
        if v and v not in out:
            out.append(v)
        if len(out) == most:
            break
    return out


def describe(c: Column) -> str:
    return c.header + (" | " + " ; ".join(s) if (s := samples(c.values)) else " | (empty)")


def read(model: Model, table: Table) -> tuple[list[tuple[str, float]], float]:
    """For each column, the field and how sure the model was. And the seconds it took. The table is read once and asked about column by column."""
    system = f"{SYSTEM}{STEP}\nThe export, file {table.name}:\n" + "\n".join(describe(c) for c in table.columns)
    said, seconds = [], 0.0
    for c in table.columns:
        out = model.ask(system, f"Column «{describe(c)}». Which of our fields is it? Answer only with its name in our list, or {NONE}.", 12, GRAMMAR)
        said.append((out["answer"], math.exp(sum(x for _, x in out["tokens"]))))
        seconds += out["seconds"]
    return said, seconds
