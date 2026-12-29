from onboard.fields import FIELDS, NONE
from onboard.words import BOOK, WORDS, hints, look_up, split, subject


def test_a_header_is_the_same_word_however_it_is_written():
    assert split("OrderDate") == split("order_date") == split("Order Date*") == "order date"
    assert split("Teléfono (móvil)") == "telefono"
    assert split("SKUCode") == "sku code"


def test_every_word_points_to_a_field_and_no_word_to_two():
    assert set(WORDS) <= set(FIELDS)
    words = [w for v in WORDS.values() for w in v.split("|")]
    assert len({w.replace(" ", ""): w for w in words}) == len(BOOK)
    assert all(BOOK[w.replace(" ", "")] == f for f, v in WORDS.items() for w in v.split("|"))
    assert all(split(w) == w for w in words), [w for w in words if split(w) != w]


def test_id_and_name_depend_on_the_table():
    assert look_up("customers", ["id", "name", "email", "phone"])[:2] == ["customer_id", "customer_name"]
    assert look_up("products", ["id", "name", "price", "stock"])[:2] == ["product_id", "product_name"]
    assert look_up("orders", ["id", "status", "order date", "total"])[:2] == ["order_id", "status"]


def test_what_it_does_not_know_it_does_not_guess():
    assert look_up("export", ["x_studio_field_7", "Correo electrónico"]) == [None, "email"]


def test_the_subject_comes_from_the_headers_and_the_file_name():
    assert subject("x", ["supplier", "supplier code", "city"]) == "supplier"
    assert subject("invoices", ["number", "amount"]) == "order"
    assert NONE not in FIELDS


def test_a_part_of_the_header_is_a_hint():
    assert "email" in hints("From Email Address") and "unit_price" in hints("LastPurchasedPrice")
    assert hints("x_studio_field") == set()
    assert look_up("x", ["firstname", "total"]) == ["first_name", "total"]
