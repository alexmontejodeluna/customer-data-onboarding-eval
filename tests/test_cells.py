from onboard.cells import fits, kind, number, profile, sums


def test_kinds():
    assert [kind(x) for x in ("a@b.es", "12.5", "2026-01-31", "31/01/2026", "+34 957 000 000", "AB-120", "Blue shirt", "true")] == ["email", "number", "date", "date", "phone", "code", "text", "flag"]
    assert kind("20260131") == "date" and kind("11394449") == "number"


def test_numbers_in_both_styles():
    assert number("1.234,50 €") == number("1,234.50") == 1234.5
    assert number("$ 12") == 12 and number("12,5") == 12.5 and number("n/a") is None


def test_a_column_of_text_is_not_a_price_and_an_empty_one_says_nothing():
    assert fits("unit_price", ["12.5", "3"]) is True
    assert fits("unit_price", ["Blue", "Red"]) is False
    assert fits("unit_price", ["", ""]) is None
    assert fits("quantity", ["1.5", "2.25"]) is False
    assert fits("email", ["Ana", "Luis"]) is False


def test_the_profile_keeps_no_cells():
    p = profile(["ana@example.com", "", "luis@example.com"])
    assert "ana" not in str(p) and p["kinds"] == {"email": 1.0} and round(p["filled"], 2) == 0.67


def test_units_by_price_has_to_give_the_total():
    good = {"quantity": ["2", "3"], "unit_price": ["5", "1.5"], "total": ["10", "4.5"]}
    assert sums(good) == {"quantity": True, "unit_price": True, "total": True}
    assert sums({**good, "unit_price": ["10", "4.5"]})["unit_price"] is False
    assert sums({"net_total": ["100", "50"], "tax_amount": ["21", "10.5"], "total": ["121", "60.5"]})["tax_amount"] is True
    assert sums({"total": ["10"]}) == {}
