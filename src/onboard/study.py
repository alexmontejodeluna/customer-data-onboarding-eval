"""Measure. `design` sets everything with 32 tables; `test` measures with 63 tables of systems that weren't there."""

from __future__ import annotations

import json
import random
import sys
from collections import Counter

import numpy as np

from .again import CHANGES, READERS, File, judge, remember
from .assets import ROOT
from .combine import CELLS, FEATURES, MODEL, NAMES, Combination, Signals, Vectors, signals
from .fields import NONE
from .readall import model
from .reader import read
from .tables import Column, Table, load
from .words import look_up

LIMIT = 2.0  # wrong, for each 100 columns decided without asking
WAYS = ["dictionary", "vectors", "model, no questions", "model", "all together, without the model", "all together, without the cells", "all together"]
SEED = 20261229
AT_RANDOM = ("a new column", "a header written in another way", "two columns change places")


def write(name: str, data) -> None:
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def gather(side: str) -> list[Signals]:
    vectors, reader = Vectors(), model("2B")
    return [signals(t, vectors, read(reader, t)[0]) for t in load() if t.side == side]


def proposals(way: str, s: Signals, combined: Combination | None = None) -> list[tuple[str, float]]:
    """The field that each way proposes for each column, and its score with four decimals, as it is kept."""
    return [(name, round(score, 4)) for name, score in raw(way, s, combined)]


def raw(way: str, s: Signals, combined: Combination | None) -> list[tuple[str, float]]:
    if way == "dictionary":
        return [(x or NONE, 1.0 if x else 0.0) for x in s.dictionary]
    if way == "vectors":
        order = np.argsort(-s.similarity, axis=1)
        return [(NAMES[o[0]], float(row[o[0]])) for o, row in zip(order, s.similarity, strict=True)]
    if way.startswith("model"):
        return s.model
    return combined(s)


def outcome(table: Table, said: list[tuple[str, float]], least: float, asks: bool = True) -> list[str]:
    """What happens with each column: loaded, wrong, left out, lost or asked. A field can come from one column only: the surest keeps it,
    and the other is asked about, or left out if nobody is asked."""
    owner: dict[str, int] = {}
    for j, (name, score) in enumerate(said):
        if name != NONE and score >= least and (name not in owner or score > said[owner[name]][1]):
            owner[name] = j
    out = []
    for j, (c, (name, score)) in enumerate(zip(table.columns, said, strict=True)):
        beaten = name != NONE and score >= least and owner[name] != j
        if asks and (score < least or beaten):
            out.append("asked")
        elif name == NONE or beaten:
            out.append("left out" if NONE in c.accept else "lost")
        else:
            out.append("loaded" if name in c.accept else "wrong")
    return out


def summary(tables: list[Table], outs: list[list[str]]) -> dict:
    n = Counter(x for o in outs for x in o)
    decided = sum(n[k] for k in ("loaded", "wrong", "left out", "lost"))
    silent = n["wrong"] + n["lost"]
    return {
        **{k: n[k] for k in ("loaded", "wrong", "left out", "lost", "asked")},
        "columns": sum(n.values()),
        "wrong in 100 decided": round(100 * silent / decided, 2) if decided else 0.0,
        "asked in 100": round(100 * n["asked"] / sum(n.values()), 1),
        "asked per table": round(n["asked"] / len(outs), 1),
        "tables with something wrong": sum(any(x in ("wrong", "lost") for x in o) for o in outs),
        "tables": len(outs),
    }


def threshold(tables: list[Table], said: list[list[tuple[str, float]]]) -> float:
    """The lowest score that keeps the wrong ones within the limit."""
    best = 1.01
    for least in sorted({x[1] for s in said for x in s}, reverse=True):
        r = summary(tables, [outcome(t, s, least) for t, s in zip(tables, said, strict=True)])
        if r["wrong in 100 decided"] <= LIMIT:
            best = least
    return best


def folds(some: list[Signals]) -> list[tuple[list[Signals], list[Signals]]]:
    """Leave out one system at a time."""
    keys = [s.table.system if s.table.system != "single" else s.table.id for s in some]
    return [([s for s, k in zip(some, keys, strict=True) if k != out], [s for s, k in zip(some, keys, strict=True) if k == out]) for out in dict.fromkeys(keys)]


def features_of(way: str) -> list[str]:
    left_out = CELLS if "without the cells" in way else MODEL if "without the model" in way else set()
    return [f for f in FEATURES if f not in left_out]


def design() -> None:
    """Fit the combinations and find each threshold with the design tables, leaving out one system at a time."""
    some = gather("design")
    tables = [s.table for s in some]
    out: dict = {"limit": LIMIT, "ways": {}}
    for way in WAYS:
        weights = None
        if way.startswith("all"):
            by_id = {}
            for rest, left in folds(some):
                c = Combination(features_of(way)).fit(rest)
                by_id |= {s.table.id: proposals(way, s, c) for s in left}
            said = [by_id[t.id] for t in tables]
            weights = [round(float(w), 4) for w in Combination(features_of(way)).fit(some).weights]
        else:
            said = [proposals(way, s) for s in some]
        least = 0.0 if "no questions" in way else 0.5 if way == "dictionary" else threshold(tables, said)
        out["ways"][way] = {"least": least, "weights": weights, **summary(tables, [outcome(t, x, least, "no questions" not in way) for t, x in zip(tables, said, strict=True)])}
        print(way, {k: v for k, v in out["ways"][way].items() if k != "weights"}, flush=True)
    write("design", out)
    chosen = out["ways"]["all together"]
    settings = {"way": "all together", "least": chosen["least"], "weights": chosen["weights"]}
    (ROOT / "src" / "onboard" / "settings.json").write_text(json.dumps(settings) + "\n", encoding="utf-8")


def load_combination(way: str, weights: list[float]) -> Combination:
    c = Combination(features_of(way))
    c.weights = np.array(weights)
    return c


def test() -> None:
    """Everything fixed: what each way says about each column of the 63 test tables, one line per column."""
    frozen = json.loads((ROOT / "results" / "design.json").read_text(encoding="utf-8"))["ways"]
    lines = []
    some = gather("test")
    for t in some:
        lines.append(
            {
                "table": t.table.id,
                "name": t.table.name,
                "system": t.table.system,
                "columns": [{"header": c.header, "accept": c.accept, "empty": not any(c.values)} for c in t.table.columns],
                "said": {},
            }
        )
    for way in WAYS:
        c = load_combination(way, frozen[way]["weights"]) if frozen[way]["weights"] else None
        for line, s in zip(lines, some, strict=True):
            line["said"][way] = proposals(way, s, c)
    with (ROOT / "results" / "columns.jsonl").open("w", encoding="utf-8") as f:
        for line in lines:
            f.write(json.dumps(line, ensure_ascii=False) + "\n")
    score()


def score() -> None:
    """From the lines, without models: the table of the README. The intervals take whole systems at random, because tables of the same system resemble each other."""
    frozen = json.loads((ROOT / "results" / "design.json").read_text(encoding="utf-8"))["ways"]
    lines = [json.loads(x) for x in (ROOT / "results" / "columns.jsonl").read_text(encoding="utf-8").splitlines()]
    tables = [Table(x["table"], x["name"], x["system"], "test", [Column(c["header"], [], c["accept"]) for c in x["columns"]]) for x in lines]
    groups: dict[str, list[int]] = {}
    for i, t in enumerate(tables):
        groups.setdefault(t.id if t.system == "single" else t.system, []).append(i)
    rng = random.Random(SEED)
    keys = list(groups)
    draws = [[i for k in rng.choices(keys, k=len(keys)) for i in groups[k]] for _ in range(2000)]
    out: dict = {"limit": LIMIT, "tables": len(tables), "columns": sum(len(t.columns) for t in tables), "groups": len(groups), "ways": {}}
    asked: dict[str, list[float]] = {}
    for name in frozen:
        outs = [outcome(t, [tuple(p) for p in x["said"][name]], frozen[name]["least"], "no questions" not in name) for t, x in zip(tables, lines, strict=True)]
        many = [summary([tables[i] for i in d], [outs[i] for i in d]) for d in draws]
        asked[name] = [m["asked in 100"] for m in many]
        out["ways"][name] = {
            "least": frozen[name]["least"],
            **summary(tables, outs),
            "wrong interval": interval([m["wrong in 100 decided"] for m in many]),
            "asked interval": interval(asked[name]),
        }
    out["decision"] = decide(out["ways"], asked)
    write("test", out)
    for name, r in out["ways"].items():
        print(name, r)
    print(out["decision"])


def interval(values: list[float]) -> list[float]:
    v = sorted(values)
    return [round(v[int(0.025 * len(v))], 1), round(v[int(0.975 * len(v)) - 1], 1)]


ORDER = ["dictionary", "vectors", "all together, without the model", "model", "all together, without the cells", "all together"]  # simplest first


def decide(ways: dict, asked: dict[str, list[float]]) -> dict:
    """The rule of specs/spec.md."""
    safe = [w for w in ORDER if ways[w]["wrong in 100 decided"] <= LIMIT + 1]
    if not safe:
        return {"safe": [], "chosen": None}
    least = min(safe, key=lambda w: ways[w]["asked in 100"])
    for w in safe:
        gap = interval([a - b for a, b in zip(asked[w], asked[least], strict=True)])
        if w == least or gap[0] <= 0:
            return {"safe": safe, "asks least": least, "chosen": w, "gap": gap}
    raise AssertionError


def first_and_next(t: Table) -> tuple[dict[str, int], File, File] | None:
    """The first half of the rows is this month's file and the second half is next month's. Only for tables with 10 rows and 3 fields or more."""
    n = len(t.columns[0].values)
    fields: dict[str, int] = {}
    for j, c in enumerate(t.columns):
        if c.accept[0] != NONE and c.accept[0] not in fields and any(c.values):
            fields[c.accept[0]] = j
    if n < 10 or len(fields) < 3:
        return None
    headers, same = [c.header for c in t.columns], list(range(len(t.columns)))
    return fields, File(headers, [c.values[: n // 2] for c in t.columns], same), File(headers, [c.values[n // 2 :] for c in t.columns], same)


def fresh() -> list[Table]:
    """Tables of the corpus that nobody has read: the dictionary knows four of their columns or more, and no two have the same headers.
    The mapping is the one of the dictionary: right or wrong, what matters here is whether the next file still agrees with it."""
    import pyarrow.parquet as pq

    from .assets import get
    from .tables import cells, clean

    labels = json.loads((ROOT / "data" / "labels.json").read_text(encoding="utf-8"))
    seen, known = {tuple(c["header"] for c in x["columns"]) for x in labels}, {x["id"] for x in labels}
    out = []
    for batch in pq.ParquetFile(get("gittables-sample.parquet")).iter_batches(batch_size=2000, columns=["database_id", "table"]):
        for name, table in zip(batch.column("database_id").to_pylist(), batch.column("table"), strict=True):
            rows = table.as_py()
            headers = tuple(clean(str(h)) for h in rows[0])
            if len(rows) < 21 or headers in seen or name in known:
                continue
            fields = look_up("", list(headers))
            if len({f for f in fields if f not in (None, NONE)}) < 4:
                continue
            seen.add(headers)
            columns = [Column(h, cells(rows[1:41], j, h), [f or NONE]) for j, (h, f) in enumerate(zip(headers, fields, strict=True))]
            out.append(Table(str(name), "", "single", "fresh", columns))
    return out


def second(side: str) -> None:
    """The second file: what each way of reusing the mapping loads wrong and when it stops."""
    out: dict = {"files": 0, "changes": {}}
    for t in fresh() if side == "fresh" else load():
        if t.side != side or (x := first_and_next(t)) is None:
            continue
        out["files"] += 1
        fields, one, two = x
        old = remember(one.headers, one.columns, fields)
        for change, apply in CHANGES.items():
            for seed in range(5 if change in AT_RANDOM else 1):
                new = apply(two, random.Random(f"{t.id}{change}{seed}"), sorted(fields.values()))
                if new is None:
                    continue
                for reader, reads in READERS.items():
                    r = judge(old, new, *reads(old, new.headers, new.columns))
                    row = out["changes"].setdefault(change, {}).setdefault(reader, {"files": 0, "something wrong": 0, "stopped": 0, "fields wrong": 0})
                    row["files"] += 1
                    row["something wrong"] += bool(r["wrong"])
                    row["stopped"] += bool(r["asked"])
                    row["fields wrong"] += len(r["wrong"])
    write(f"second-{side}", out)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    {"design": design, "test": test, "score": score, "second-design": lambda: second("design"), "second-test": lambda: second("test"), "second-fresh": lambda: second("fresh")}[sys.argv[1]]()
