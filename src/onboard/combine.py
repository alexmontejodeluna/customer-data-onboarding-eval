"""Put together what the dictionary, the vectors, the model and the cells say about each column, and how sure we can be."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .cells import fits, sums
from .fields import FIELDS, NONE
from .tables import Table
from .words import look_up, split

FEATURES = [
    "dictionary says it", "dictionary says another", "dictionary knows nothing",
    "model says it", "model's confidence", "model says another", "its confidence in the other",
    "vectors put it first", "similarity", "margin",
    "cells fit", "cells don't fit", "no cells", "sums hold", "sums fail",
    "is none", "none and no cells", "others claim it too",
]  # fmt: skip
CELLS = {"cells fit", "cells don't fit", "sums hold", "sums fail"}


@dataclass
class Signals:
    """What each source says about the columns of a table."""

    table: Table
    dictionary: list[str | None]
    model: list[tuple[str, float]]
    similarity: np.ndarray  # columns × fields


class Vectors:
    def __init__(self):
        from .embed import Encoder

        self.encoder = Encoder("e5")
        self.fields = self.encoder.passages([f"{k.replace('_', ' ')}: {v}" for k, v in FIELDS.items()])

    def __call__(self, table: Table) -> np.ndarray:
        texts = [split(c.header) + (": " + ", ".join(v[:24] for v in dict.fromkeys(c.values) if v)[:80] if any(c.values) else "") for c in table.columns]
        return self.encoder.questions(texts) @ self.fields.T


NAMES = list(FIELDS)


def signals(table: Table, vectors: Vectors, model: list[tuple[str, float]]) -> Signals:
    return Signals(table, look_up(table.name, [c.header for c in table.columns]), model, vectors(table))


def candidates(s: Signals, j: int) -> list[str]:
    first = NAMES[int(s.similarity[j].argmax())]
    return list(dict.fromkeys(x for x in (s.dictionary[j], s.model[j][0], first, NONE) if x))


def features(s: Signals, j: int, name: str) -> np.ndarray:
    said, sure = s.model[j]
    book = s.dictionary[j]
    row = s.similarity[j]
    order = np.argsort(-row)
    mine = float(row[NAMES.index(name)]) if name != NONE else 0.0
    best = NAMES[order[0]]
    column = s.table.columns[j]
    cells = fits(name, column.values) if name != NONE else None
    empty = not any(column.values)
    check = arithmetic(s).get(j, {}).get(name)
    claims = sum((s.model[i][0] == name) + (s.dictionary[i] == name) for i in range(len(s.model)) if i != j) if name != NONE else 0
    return np.array([
        book == name, book not in (None, name), book is None,
        said == name, sure if said == name else 0.0, said != name, sure if said != name else 0.0,
        best == name, (mine - 0.8) * 10 if name != NONE else 0.0, float(row[order[0]] - row[order[1]]) * 20 if best == name else 0.0,
        cells is True, cells is False, empty, check is True, check is False,
        name == NONE, name == NONE and empty, min(claims, 3),
    ], dtype=float)  # fmt: skip


def arithmetic(s: Signals) -> dict[int, dict[str, bool]]:
    """Whether the sums hold with the columns that the model and the dictionary propose. A column that fails is not that field."""
    if (kept := getattr(s, "_sums", None)) is not None:
        return kept
    picked: dict[str, int] = {}
    for j in range(len(s.model)):
        for name in {s.dictionary[j], s.model[j][0]} - {None, NONE}:
            if name not in picked or s.model[j][1] > s.model[picked[name]][1]:
                picked[name] = j
    held = sums({name: s.table.columns[j].values for name, j in picked.items()})
    out: dict[int, dict[str, bool]] = {}
    for name, ok in held.items():
        out.setdefault(picked[name], {})[name] = ok
    s._sums = out  # type: ignore[attr-defined]
    return out


class Combination:
    """A logistic regression that says how likely it is that a proposal is right."""

    def __init__(self, use: list[str] = FEATURES, strength: float = 1.0):
        self.use, self.strength = use, strength
        self.columns = [FEATURES.index(f) for f in use]

    def fit(self, many: list[Signals]) -> Combination:
        x, y = [], []
        for s in many:
            for j, c in enumerate(s.table.columns):
                for name in candidates(s, j):
                    x.append(features(s, j, name)[self.columns])
                    y.append(name in c.accept)
        x, y = np.array(x), np.array(y, dtype=float)
        x = np.hstack([x, np.ones((len(x), 1))])
        w = np.zeros(x.shape[1])
        ridge = np.eye(len(w)) * self.strength
        ridge[-1, -1] = 1e-6
        for _ in range(40):  # Newton's method
            p = 1 / (1 + np.exp(-np.clip(x @ w, -30, 30)))
            step = np.linalg.solve(x.T @ (x * (p * (1 - p))[:, None]) + ridge, x.T @ (y - p) - ridge @ w)
            w += step
            if abs(step).max() < 1e-8:
                break
        self.weights = w
        return self

    def __call__(self, s: Signals) -> list[tuple[str, float]]:
        out = []
        for j in range(len(s.table.columns)):
            names = candidates(s, j)
            x = np.array([features(s, j, n)[self.columns] for n in names])
            p = 1 / (1 + np.exp(-(x @ self.weights[:-1] + self.weights[-1])))
            k = int(p.argmax())
            out.append((names[k], float(p[k])))
        return out
