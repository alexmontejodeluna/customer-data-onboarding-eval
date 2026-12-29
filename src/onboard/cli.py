"""onboard propose export.csv | onboard load export.csv --customer acme --answers answers.json"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .importer import Importer, Unanswered, with_model, with_words
from .values import Broken


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="onboard", description="Decide which column of a customer's export is each field of ours, and load it.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in {"propose": "what would be done with each column, and the questions", "load": "load a file: the first one with your answers, the next ones with the saved mapping"}.items():
        one = commands.add_parser(name, help=text)
        one.add_argument("file", type=Path)
        one.add_argument("--database", type=Path, default=Path("onboard.db"))
        one.add_argument("--model", help="address of a llama-server. Without it the dictionary proposes, and asks more")
        if name == "load":
            one.add_argument("--customer", required=True)
            one.add_argument("--answers", type=Path, help='JSON such as {"columns": {"Ref": "sku"}, "written": {"Fecha": "dmy"}}')
    a = parser.parse_args(argv)
    importer = Importer(a.database, with_model(a.model, "local") if a.model else with_words)
    text = a.file.read_text(encoding="utf-8-sig")
    try:
        if a.command == "propose":
            out = importer.propose(a.file.name, text)
        else:
            answers = json.loads(a.answers.read_text(encoding="utf-8")) if a.answers else {}
            out = importer.load(a.customer, a.file.name, text, answers.get("columns"), answers.get("written"))
    except (Broken, Unanswered) as problem:
        print(problem, file=sys.stderr)
        return 1
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 1 if out.get("status") == "held" else 0


if __name__ == "__main__":
    raise SystemExit(main())
