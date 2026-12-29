import random

from onboard.again import CHANGES, READERS, File, by_header, by_header_and_cells, by_position, judge, remember, whole_file

HEADERS = ["order_id", "customer", "units", "price", "total"]
ONE = [["A-1", "A-2", "A-3", "A-4"], ["Ana", "Luis", "Eva", "Raúl"], ["1", "2", "3", "4"], ["10.50", "3.25", "8.00", "1.20"], ["10.50", "6.50", "24.00", "4.80"]]
TWO = [["A-5", "A-6"], ["Pau", "Iris"], ["2", "5"], ["4.10", "2.00"], ["8.20", "10.00"]]
FIELDS = {"order_id": 0, "customer_name": 1, "quantity": 2, "unit_price": 3, "total": 4}


def after(change, seed=0):
    old = remember(HEADERS, ONE, FIELDS)
    new = CHANGES[change](File(HEADERS, TWO, [0, 1, 2, 3, 4]), random.Random(seed), [0, 1, 2, 3, 4])
    return old, new, {name: judge(old, new, *reads(old, new.headers, new.columns)) for name, reads in READERS.items()}


def test_nothing_changes_and_nobody_stops():
    _, _, r = after("nothing")
    assert all(not x["wrong"] and not x["asked"] for x in r.values())


def test_a_new_column_breaks_the_reading_by_position():
    _, _, r = after("a new column")
    assert r["by position"]["wrong"]
    assert not r["by header"]["wrong"] and not r["whole file"]["asked"]


def test_one_separator_too_many_goes_in_unseen_by_header():
    _, _, r = after("one separator too many")
    assert len(r["by header"]["wrong"]) == 4  # the last one is empty
    assert not r["whole file"]["wrong"] and len(r["whole file"]["asked"]) == 5


def test_amounts_in_cents_stop_the_file():
    _, _, r = after("amounts in cents")
    assert r["by header"]["wrong"] == ["unit_price", "total"] and not r["by header and cells"]["wrong"]


def test_the_same_header_in_another_way():
    old = remember(["order_id"], [["1", "2"]], {"order_id": 0})
    assert by_header(old, ["Order Id"], [["3", "4"]]) == ({}, ["order_id"])
    assert by_header_and_cells(old, ["Order Id"], [["3", "4"]]) == ({"order_id": 0}, [])


def test_a_sum_that_came_out_right_has_to_come_out_right():
    old = remember(HEADERS, ONE, FIELDS)
    assert set(old.held) == {"quantity", "unit_price", "total"}
    new = [TWO[0], TWO[1], TWO[2], TWO[4], TWO[3]]  # price and total change places
    assert not by_position(old, HEADERS, new)[1]
    assert whole_file(old, HEADERS, new) == ({}, list(FIELDS))
