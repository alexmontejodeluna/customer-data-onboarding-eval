import sqlite3

import pytest
from fastapi.testclient import TestClient

from onboard.cli import main
from onboard.importer import Importer, Unanswered
from onboard.service import create

FIRST = (
    "Pedido;Fecha pedido;Cliente;Uds.;Precio unitario;Total;x_flag\n1001;13/01/2026;Ana Ruiz;2;10,50;21,00;0\n1002;14/01/2026;Luis Gil;1;1.200,00;1.200,00;0\n1003;15/01/2026;Eva Sanz;3;4,00;12,00;1\n"
)
NEXT = "Pedido;Fecha pedido;Cliente;Uds.;Precio unitario;Total;x_flag\n1004;02/02/2026;Pau Rey;1;9,90;9,90;0\n1005;03/02/2026;Iris Mas;4;25,00;100,00;0\n"
ANSWERS = {"Uds.": "quantity", "x_flag": "none"}
TOKEN = "a-token-of-the-tests"


@pytest.fixture
def importer(tmp_path):
    return Importer(tmp_path / "o.db")


def rows(importer, what="order_id, order_date, quantity, unit_price, total"):
    with sqlite3.connect(importer.database) as db:
        return db.execute(f"SELECT {what} FROM records ORDER BY order_id").fetchall()


def test_it_proposes_and_asks_only_what_it_does_not_know(importer):
    p = importer.propose("pedidos.csv", FIRST)
    assert {c["column"]: c["field"] for c in p["columns"] if not c["ask"]} == {
        "Pedido": "order_id",
        "Fecha pedido": "order_date",
        "Cliente": "customer_name",
        "Precio unitario": "unit_price",
        "Total": "total",
    }
    assert [c["column"] for c in p["columns"] if c["ask"]] == ["Uds.", "x_flag"] and p["written"] == []


def test_nothing_goes_in_until_every_question_has_an_answer(importer):
    with pytest.raises(Unanswered, match="Uds."):
        importer.load("acme", "pedidos.csv", FIRST, {"x_flag": "none"})
    with pytest.raises(Unanswered, match="both be"):
        importer.load("acme", "pedidos.csv", FIRST, {**ANSWERS, "Uds.": "total"})
    with pytest.raises(Unanswered, match="field of ours"):
        importer.load("acme", "pedidos.csv", FIRST, {**ANSWERS, "Uds.": "units"})
    assert rows(importer) == []


def test_the_first_file_goes_in_and_the_next_one_needs_no_answers(importer):
    out = importer.load("acme", "enero.csv", FIRST, ANSWERS)
    assert out["status"] == "loaded" and out["rows"] == 3 and out["rejected"] == []
    assert importer.load("acme", "febrero.csv", NEXT)["rows"] == 2
    assert rows(importer)[1] == ("1002", "2026-01-14", 1.0, 1200.0, 1200.0)
    assert rows(importer)[3] == ("1004", "2026-02-02", 1.0, 9.9, 9.9)


def test_a_file_that_has_changed_waits_whole(importer):
    importer.load("acme", "enero.csv", FIRST, ANSWERS)
    cents = NEXT.replace("9,90;9,90", "990;990").replace("25,00;100,00", "2500;10000")
    out = importer.load("acme", "febrero.csv", cents)
    assert out["status"] == "held" and "unit_price" in {w["field"] for w in out["why"]} and len(rows(importer)) == 3
    renamed = importer.load("acme", "febrero.csv", NEXT.replace("Cliente", "Destinatario"))
    assert renamed["why"] == [{"field": "customer_name", "column": "Cliente", "found": False}]


def test_a_date_that_can_be_read_in_two_ways_is_asked(importer):
    text = "order id,order date,total\n1,03/04/2026,5.00\n2,05/06/2026,6.00\n"
    assert importer.propose("orders.csv", text)["written"][0]["answers"] == ["dmy", "mdy"]
    with pytest.raises(Unanswered, match="day first"):
        importer.load("acme", "orders.csv", text, {})
    importer.load("acme", "orders.csv", text, {}, {"order date": "mdy"})
    assert rows(importer, "order_date") == [("2026-03-04",), ("2026-05-06",)]


def test_a_row_that_cannot_be_read_is_put_aside(importer):
    out = importer.load("acme", "enero.csv", FIRST.replace("4,00;12,00", "gratis;12,00"), ANSWERS)
    assert out["rows"] == 2 and out["rejected"] == [{"line": 4, "field": "unit_price", "cell": "gratis"}]


def test_the_api_needs_the_token_and_says_what_is_missing(importer):
    client = TestClient(create(importer, TOKEN))
    assert client.get("/health").json() == {"ok": True}
    body = {"customer": "acme", "name": "pedidos.csv", "text": FIRST}
    assert client.post("/files", json=body).status_code == 401
    client.headers["Authorization"] = f"Bearer {TOKEN}"
    assert len(client.post("/proposals", json={"name": "pedidos.csv", "text": FIRST}).json()["columns"]) == 7
    assert client.post("/files", json=body).status_code == 409
    assert client.post("/files", json={**body, "answers": ANSWERS}).json()["rows"] == 3
    assert client.post("/files", json={**body, "text": "a,b\n1,2,3\n"}).status_code == 422
    assert client.post("/files", json={**body, "customer": "../x"}).status_code == 422
    with pytest.raises(ValueError):
        create(importer, "short")


def test_the_command(tmp_path, capsys):
    (tmp_path / "f.csv").write_text(FIRST, encoding="utf-8")
    (tmp_path / "a.json").write_text('{"columns": {"Uds.": "quantity", "x_flag": "none"}}', encoding="utf-8")
    base = [str(tmp_path / "f.csv"), "--database", str(tmp_path / "o.db")]
    assert main(["propose", *base]) == 0
    assert main(["load", *base, "--customer", "acme"]) == 1 and "no answer for: Uds., x_flag" in capsys.readouterr().err
    assert main(["load", *base, "--customer", "acme", "--answers", str(tmp_path / "a.json")]) == 0
    assert main(["load", *base, "--customer", "acme"]) == 0
