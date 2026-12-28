"""What the product needs to know: 35 fields about customers, products and orders."""

from __future__ import annotations

NONE = "none"

FIELDS: dict[str, str] = {
    "customer_id": "identifier of the customer, client or buyer",
    "customer_name": "full name of the customer, person or company",
    "first_name": "first name of the customer",
    "last_name": "last name of the customer",
    "company": "company where the customer works, when there is also a person's name",
    "email": "e-mail of the customer",
    "phone": "main phone of the customer",
    "street": "street and number of the customer's address",
    "city": "city of the customer's address",
    "region": "state, province or region of the customer's address",
    "postal_code": "postal code of the customer's address",
    "country": "country of the customer's address",
    "tax_id": "tax number of the customer (VAT number, NIF)",
    "product_id": "internal identifier of the product",
    "sku": "reference or SKU of the product",
    "barcode": "barcode of the product (EAN, UPC)",
    "product_name": "name of the product",
    "category": "category or family of the product",
    "description": "long description of the product",
    "stock": "units of the product in stock",
    "unit_price": "selling price of one unit",
    "cost_price": "what one unit costs to the company",
    "order_id": "identifier of the order, invoice or payment",
    "order_date": "date of the order, invoice or payment",
    "delivery_date": "date of delivery",
    "quantity": "units in the order line",
    "net_total": "amount before taxes",
    "tax_amount": "amount of taxes, in money",
    "total": "amount that the customer pays",
    "discount": "discount on the order",
    "shipping_cost": "shipping cost",
    "currency": "currency of the amounts",
    "payment_method": "how the customer pays (card, transfer, cash)",
    "status": "state of the order (paid, pending, cancelled)",
    "supplier_id": "identifier of the supplier",
    "supplier_name": "name of the supplier",
}
