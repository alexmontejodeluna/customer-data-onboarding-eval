"""The page decides what happens to each column with a copy in JavaScript: it has to say the same as the one in Python, and its data has to be the one of the results."""

import json
import shutil
import subprocess

import pytest

from onboard.assets import ROOT
from onboard.demo import WAYS, build
from onboard.study import outcome
from onboard.tables import Column, Table


def test_the_data_of_the_page_is_the_one_of_the_results():
    text = (ROOT / "docs" / "data.js").read_text(encoding="utf-8")
    assert json.loads(text.removeprefix("globalThis.D = ").rstrip(";\n")) == json.loads(json.dumps(build()))


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_the_page_decides_the_same():
    data = build()
    names = data["names"]
    code = f"require({str(ROOT / 'docs' / 'data.js')!r}); const c = require({str(ROOT / 'docs' / 'page.js')!r}); const out = [];" + (
        "D.tables.forEach((t) => D.ways.forEach((w, i) => [0, 0.3, 0.5, 0.7, D.least[i], 0.95].forEach((l) => [true, false].forEach((a) => out.push(c.outcome(t.columns, t.said[i], l, a))))));"
        "console.log(JSON.stringify(out))"
    )
    said = iter(json.loads(subprocess.run(["node", "-e", code], capture_output=True, text=True, check=True).stdout))
    for t in data["tables"]:
        table = Table("", t["name"], "", "", [Column(h, [], [names[a] for a in accept]) for h, accept, _ in t["columns"]])
        for i in range(len(WAYS)):
            for least in (0, 0.3, 0.5, 0.7, data["least"][i], 0.95):
                for asks in (True, False):
                    assert next(said) == outcome(table, [(names[f], p) for f, p in t["said"][i]], least, asks)
