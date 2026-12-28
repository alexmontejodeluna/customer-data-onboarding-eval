"""The 95 real tables: exports of shops, ERP and payment systems that somebody left in a public repository (GitTables)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field

from .assets import ROOT, get

RANDOM_NAMES = {"Norma Fisher", "Jorge Sullivan", "Elizabeth Woods"}  # GitTables put these in place of real people's data


@dataclass
class Column:
    header: str
    values: list[str]  # up to 40 cells, as text; empty if the corpus had replaced them
    accept: list[str] = field(default_factory=list)  # the right field, and others that would be right too


@dataclass
class Table:
    id: str
    name: str
    system: str  # tables of the same system never fall on both sides of the split
    side: str
    columns: list[Column]


def clean(header: str) -> str:
    return header.replace("\ufeff", "").strip().strip('"').strip()


def cells(rows: list[list[str]], j: int, header: str) -> list[str]:
    out = [(r[j] or "").strip() if j < len(r) else "" for r in rows]
    out = ["" if v.lower() in ("nan", "none", "null") else v for v in out]
    kept = [v for v in out if v]
    if RANDOM_NAMES & set(kept) or "mail" in header.lower() and kept and not any("@" in v for v in kept):
        return [""] * len(out)
    return out


def load() -> list[Table]:
    import pyarrow.parquet as pq

    labels = json.loads((ROOT / "data" / "labels.json").read_text(encoding="utf-8"))
    wanted = {x["id"]: x for x in labels}
    found = {}
    parquet = pq.ParquetFile(get("gittables-sample.parquet"))
    for batch in parquet.iter_batches(batch_size=2000, columns=["database_id", "table"]):
        ids = batch.column("database_id").to_pylist()
        for i, x in enumerate(ids):
            if x in wanted:
                found[x] = batch.column("table")[i].as_py()
    out = []
    for x in labels:
        header, rows = found[x["id"]][0], found[x["id"]][1:41]
        if [clean(str(h)) for h in header] != [c["header"] for c in x["columns"]]:
            raise ValueError(f"table {x['id']} is not the one that was labelled")
        columns = [Column(c["header"], cells(rows, j, c["header"]), c["accept"]) for j, c in enumerate(x["columns"])]
        out.append(Table(x["id"], x["name"], x["system"], x["side"], columns))
    return out
