import pytest

from onboard.values import Broken, decimals, names, order, read, to_date, to_number


def test_the_separator_is_found():
    assert read("\ufeffa;b\n1,5;2\n") == (["a", "b"], [["1,5"], ["2"]])
    assert read('a,b\n"x, y",2\n\n')[1] == [["x, y"], ["2"]]


def test_rows_longer_than_the_header_are_not_loaded():
    with pytest.raises(Broken, match="may have moved"):
        read("name,city\nAna,Calle 1,Córdoba\n")
    assert read("name,city\nAna,Córdoba,\n")[1] == [["Ana"], ["Córdoba"]]
    with pytest.raises(Broken):
        read("name,city\n")


def test_two_columns_with_the_same_header():
    assert names(["Name", "Name", ""]) == ["Name", "Name #2", "(no header)"]


def test_decimals_belong_to_the_column():
    assert decimals(["1.234,50", "3"]) == "," and decimals(["1,234.50"]) == "."
    assert decimals(["12,5", "1,234"]) == "," and decimals(["1,234", "20"]) is None
    assert decimals(["0.125"]) == "." and decimals(["1", "2"]) == "."
    assert decimals(["1.234.567"]) == ","
    assert to_number("1.234,50 €", ",") == 1234.5 and to_number("1,234", ".") == 1234 and to_number("free", ".") is None


def test_day_or_month_first():
    assert order(["03/04/2026", "05/06/2026"]) is None
    assert order(["03/04/2026", "25/06/2026"]) == "dmy" and order(["03/04/2026", "06/25/2026"]) == "mdy"
    assert to_date("03/04/2026", "dmy") == "2026-04-03" and to_date("03/04/2026", "mdy") == "2026-03-04"
    assert to_date("2026-04-03T10:00:00Z", "ymd") == "2026-04-03" and to_date("20260403", "ymd") == "2026-04-03"
    assert to_date("3 abr 2026", "dmy") == "2026-04-03" and to_date("31/02/2026", "dmy") is None
    assert to_date("1775174400", "ymd") == "2026-04-03"
