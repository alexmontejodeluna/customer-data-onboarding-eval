"""Put together what the dictionary, the vectors, the model and the cells say about each column, and how sure we can be."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .cells import fits, sums
from .fields import FIELDS, NONE
from .tables import Table
from .words import GENERIC, hints, look_up, split

FEATURES = [
    "dictionary says it", "dictionary says another", "dictionary knows nothing", "but the word is vague", "a part of the header says it", "a part says another", "none, and the word is vague",
    "model says it", "model's confidence", "model says another", "its confidence in the other",
    "vectors put it first", "similarity", "margin",
    "cells fit", "cells don't fit", "no cells", "sums hold", "sums fail", "e-mails say it", "e-mails say another",
    "is none", "none and no cells", "others claim it too",
]  # fmt: skip
CELLS = {"cells fit", "cells don't fit", "sums hold", "sums fail", "e-mails say it", "e-mails say another"}
MODEL = {"model says it", "model's confidence", "model says another", "its confidence in the other", "others claim it too"}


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
    mail = "email" if fits("email", s.table.columns[j].values) else None
    return list(dict.fromkeys(x for x in (s.dictionary[j], s.model[j][0], first, mail, *sorted(hints(s.table.columns[j].header)), NONE) if x))


def without_model(s: Signals) -> Signals:
    """The same table as if there were no model: it says what the dictionary says."""
    return Signals(s.table, s.dictionary, [(x or NONE, 0.0) for x in s.dictionary], s.similarity)


def features(s: Signals, j: int, name: str) -> np.ndarray:
    said, sure = s.model[j]
    book = s.dictionary[j]
    row = s.similarity[j]
    order = np.argsort(-row)
    mine = float(row[NAMES.index(name)]) if name != NONE else 0.0
    best = NAMES[order[0]]
    column = s.table.columns[j]
    cells = fits(name, column.values) if name != NONE else None
    empty, mails = not any(column.values), bool(fits("email", column.values))
    parts, vague = hints(column.header), split(column.header) in GENERIC
    check = arithmetic(s).get(j, {}).get(name)
    claims = sum((s.model[i][0] == name) + (s.dictionary[i] == name) for i in range(len(s.model)) if i != j) if name != NONE else 0
    return np.array([
        book == name, book not in (None, name), book is None, book == name and vague, name in parts, bool(parts - {name}), name == NONE and vague,
        said == name, sure if said == name else 0.0, said != name, sure if said != name else 0.0,
        best == name, (mine - 0.8) * 10 if name != NONE else 0.0, float(row[order[0]] - row[order[1]]) * 20 if best == name else 0.0,
        cells is True, cells is False, empty, check is True, check is False, mails and name == "email", mails and name != "email",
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


def never_alone(s: Signals, j: int) -> bool:
    """A column of e-mails, or a header such as "name" that could be several things, is never left out without asking."""
    c = s.table.columns[j]
    return bool(fits("email", c.values)) or split(c.header) in GENERIC and s.dictionary[j] is None


class Combination:
    """A logistic regression that says how likely it is that a proposal is right."""

    def __init__(self, use: list[str] = FEATURES, strength: float = 1.0):
        self.use, self.strength = use, strength
        self.columns = [FEATURES.index(f) for f in use]

    def seen(self, s: Signals) -> Signals:
        return s if "model says it" in self.use else without_model(s)

    def fit(self, many: list[Signals]) -> Combination:
        x, y = [], []
        for s in map(self.seen, many):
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
        s, out = self.seen(s), []
        for j in range(len(s.table.columns)):
            names = candidates(s, j)
            x = np.array([features(s, j, n)[self.columns] for n in names])
            p = 1 / (1 + np.exp(-(x @ self.weights[:-1] + self.weights[-1])))
            k = int(p.argmax())
            out.append((names[k], min(float(p[k]), 0.5) if names[k] == NONE and never_alone(s, j) else float(p[k])))
        return out
