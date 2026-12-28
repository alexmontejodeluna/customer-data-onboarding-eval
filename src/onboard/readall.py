"""Let a model read every table. The answers stay on disk: python -m onboard.readall 2B"""

import sys

from .assets import ROOT
from .llm import Model
from .reader import read
from .tables import load

SERVERS = {"2B": ("http://localhost:8080", "qwen3.5-2b-q4"), "4B": ("http://localhost:8081", "qwen3.5-4b-q4")}


def model(size: str) -> Model:
    url, name = SERVERS[size]
    return Model(url, name, ROOT / "work" / f"reads-{size.lower()}.jsonl", slot=0)


if __name__ == "__main__":
    reader = model(sys.argv[1])
    for i, table in enumerate(sorted(load(), key=lambda t: t.side)):
        read(reader, table)
        print(i, table.side, len(table.columns), flush=True)
    print("READ", flush=True)
