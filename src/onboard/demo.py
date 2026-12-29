"""Write docs/data.js: what the page shows, from results/. python -m onboard.demo"""

from __future__ import annotations

import json
import random

from .again import CHANGES, READERS, File, judge, remember
from .assets import ROOT
from .fields import FIELDS, NONE

NAMES = [*FIELDS, NONE]
WAYS = ["dictionary", "vectors", "model", "all together"]  # the ones that can be moved with the slider
HEADERS = ["Pedido", "FechaPedido", "Cliente", "Ciudad", "Unidades", "Precio", "Portes", "Total"]
MONTHS = [
    [
        ["7301", "2026-11-03", "Vega Roldán", "Lugo", "2", "18.50", "4.90", "41.90"],
        ["7302", "2026-11-04", "Iker Saiz", "Jaca", "1", "64.00", "0.00", "64.00"],
        ["7303", "2026-11-09", "Noa Prim", "Elche", "3", "12.25", "4.90", "41.65"],
        ["7304", "2026-11-12", "Teo Lamas", "Soria", "1", "39.95", "4.90", "44.85"],
        ["7305", "2026-11-20", "Alba Orts", "Gandía", "4", "9.75", "0.00", "39.00"],
    ],
    [
        ["7311", "2026-12-01", "Gael Pita", "Vigo", "1", "18.50", "4.90", "23.40"],
        ["7312", "2026-12-02", "Mar Quer", "Reus", "2", "39.95", "0.00", "79.90"],
        ["7313", "2026-12-07", "Lola Benet", "Dénia", "5", "9.75", "4.90", "53.65"],
        ["7314", "2026-12-11", "Unai Goñi", "Tudela", "1", "64.00", "0.00", "64.00"],
    ],
]
INTO = {"order_id": 0, "order_date": 1, "customer_name": 2, "city": 3, "quantity": 4, "unit_price": 5, "shipping_cost": 6, "total": 7}
SHOWN = {
    **{c: (c, 1) for c in CHANGES},
    "two columns change places": ("two columns change places", 0),
    "two columns of text change places": ("two columns change places", 3),
}  # what the page shows: change and seed


def turned(rows: list[list[str]]) -> list[list[str]]:
    return [list(c) for c in zip(*rows, strict=True)]


def next_month() -> dict:
    """An invented customer. For each change, what each way of reading would put in the system, row by row."""
    old = remember(HEADERS, turned(MONTHS[0]), INTO)
    out = {}
    for name_shown, (change, seed) in SHOWN.items():
        new = CHANGES[change](File(HEADERS, turned(MONTHS[1]), list(range(len(HEADERS)))), random.Random(seed), list(INTO.values()))
        ways = {}
        for name, reads in READERS.items():
            found, asked = reads(old, new.headers, new.columns)
            ways[name] = {"found": found, "asked": asked, "wrong": judge(old, new, found, asked)["wrong"]}
        out[name_shown] = {"headers": new.headers, "rows": turned(new.columns), "ways": ways}
    return out


def build() -> dict:
    result = {n: json.loads((ROOT / "results" / f"{n}.json").read_text(encoding="utf-8")) for n in ("test", "second-test")}
    lines = [json.loads(x) for x in (ROOT / "results" / "columns.jsonl").read_text(encoding="utf-8").splitlines()]
    tables = [
        {
            "name": x["name"],
            "columns": [[c["header"], [NAMES.index(a) for a in c["accept"]], int(c["empty"])] for c in x["columns"]],
            "said": [[[NAMES.index(f), p] for f, p in x["said"][w]] for w in WAYS],
        }
        for x in lines
    ]
    return {
        "names": NAMES,
        "ways": WAYS,
        "least": [result["test"]["ways"][w]["least"] for w in WAYS],
        "tables": tables,
        "test": result["test"],
        "second": result["second-test"],
        "fields": list(INTO),
        "months": next_month(),
    }


def main() -> None:
    (ROOT / "docs" / "data.js").write_text("globalThis.D = " + json.dumps(build(), ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")


if __name__ == "__main__":
    main()
