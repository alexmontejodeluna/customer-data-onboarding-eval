"""The dictionary: usual names of each field in English, Spanish, French, German and Italian, and what "id" or "name" mean in each kind of table."""

from __future__ import annotations

import re
import unicodedata
from collections import Counter

from .fields import NONE

WORDS: dict[str, str] = {
    "customer_id": "customer id|customerid|cust id|client id|buyer id|user id|account id|account number|customer number|customer no|customer code|id cliente|cliente id|codigo cliente|cod cliente|num cliente|kundennummer|kunden id|id client|numero client|codice cliente|user|contact id",
    "customer_name": "customer name|client name|customer|client|buyer name|buyer|full name|nombre cliente|cliente|razon social|kunde|kundenname|nom client|nome cliente|customer full name|account name|billing name",
    "first_name": "first name|firstname|given name|nombre|vorname|prenom|nome|customer first name|billing first name|fname",
    "last_name": "last name|lastname|surname|family name|apellidos|apellido|nachname|nom de famille|cognome|customer last name|billing last name|lname",
    "company": "company|company name|empresa|firma|societe|azienda|billing company|organisation|organization",
    "email": "email|e mail|mail|email address|e mail address|correo|correo electronico|customer email|billing email|contact email",
    "phone": "phone|telephone|tel|phone number|telefono|telefon|telephone number|mobile|movil|customer phone|billing phone|phone 1|cell",
    "street": "street|address|address 1|address line 1|street address|direccion|domicilio|calle|strasse|adresse|adresse 1|indirizzo|customer address|billing address|billing street|shipping address",
    "city": "city|town|ciudad|poblacion|localidad|municipio|stadt|ort|ville|citta|customer city|billing city",
    "region": "state|region|province|provincia|county|bundesland|etat|customer state|billing state|state province",
    "postal_code": "zip|zip code|zipcode|postal code|postcode|post code|codigo postal|cp|c p|plz|postleitzahl|code postal|cap|billing zip|billing zipcode|customer zip",
    "country": "country|country code|pais|land|pays|paese|billing country",
    "tax_id": "vat|vat id|vat number|tax id|tax number|nif|cif|nif cif|dni|ustid|ust id|siret|partita iva|fiscal code|vat no",
    "product_id": "product id|productid|item id|article id|id producto|producto id|codigo producto|artikel id|artikelnummer|id produit|id prodotto|item no|item number|material id",
    "sku": "sku|product code|item code|reference|referencia|ref|product number|seller sku|merchant sku|product sku|article number|internal reference|part number|codigo articulo|referenz|codice articolo",
    "barcode": "barcode|bar code|ean|ean 13|upc|gtin|upc code|codigo de barras|isbn",
    "product_name": "product name|product|item name|item|product title|title|item title|article|producto|nombre producto|articulo|artikel|bezeichnung|produktname|produit|nom produit|prodotto|nome prodotto|designation",
    "category": "category|category id|category name|product category|categoria|familia|kategorie|warengruppe|categorie|famille|product family|item category|product type|department|categories",
    "description": "description|product description|long description|descripcion|beschreibung|descrizione|item description|body html",
    "stock": "stock|in stock|units in stock|inventory|inventory quantity|stock quantity|quantity in stock|existencias|bestand|lagerbestand|quantite en stock|giacenza|available|on hand",
    "unit_price": "price|unit price|sale price|selling price|list price|regular price|precio|precio unitario|precio venta|pvp|preis|einzelpreis|verkaufspreis|prix|prix unitaire|prix de vente|prezzo|price per unit|product price|item price",
    "cost_price": "cost|cost price|unit cost|purchase price|purchase cost|standard price|coste|costo|precio compra|precio coste|einkaufspreis|cout|prix achat|costo unitario|wholesale price|buying price",
    "order_id": "order id|orderid|order number|order no|order|invoice id|invoice number|invoice no|transaction id|payment id|purchase id|sales order id|id pedido|pedido id|pedido|numero pedido|num pedido|factura|numero factura|bestellnummer|rechnungsnummer|numero commande|numero facture|numero ordine|order ref|order reference|receipt number|sale id|po number|purchase order number",
    "order_date": "order date|date|orderdate|invoice date|purchase date|transaction date|payment date|sale date|created at|creation date|created|order created at|order timestamp|date of order|timestamp|fecha|fecha pedido|fecha factura|fecha compra|bestelldatum|rechnungsdatum|datum|date commande|date facture|data ordine|data",
    "delivery_date": "delivery date|ship date|shipping date|shipped date|expected date|eta|estimated delivery date|actual delivery date|delivered at|fecha entrega|fecha envio|lieferdatum|date livraison|data consegna|expected delivery date",
    "quantity": "quantity|qty|units|units sold|order quantity|product quantity|item quantity|ordered quantity|cantidad|unidades|menge|anzahl|quantite|qte|quantita|number of items|total quantity",
    "net_total": "net total|net amount|subtotal|sub total|total excluding tax|total ex tax|amount excl tax|total net|base imponible|total sin iva|nettobetrag|total ht|montant ht|imponibile|net sales|taxable amount|total before tax",
    "tax_amount": "tax|taxes|tax amount|vat amount|sales tax|total tax|iva|importe iva|mwst|steuer|tva|montant tva|imposta",
    "total": "total|amount|total amount|order total|grand total|total price|total paid|paid amount|payment amount|importe|importe total|total factura|gesamtbetrag|betrag|gesamt|total ttc|montant|montant total|totale|importo|gross amount|gross|revenue|order amount|sale amount",
    "discount": "discount|discounts|discount amount|total discount|descuento|dto|rabatt|remise|sconto",
    "shipping_cost": "shipping cost|shipping|shipping fee|shipping amount|delivery fee|delivery cost|freight|gastos envio|portes|versandkosten|frais de port|spese spedizione|shipping price|postage",
    "currency": "currency|currency code|moneda|divisa|wahrung|devise|valuta",
    "payment_method": "payment method|payment type|payment mode|payment|paid with|payment instrument|forma pago|metodo pago|forma de pago|zahlungsart|mode de paiement|metodo pagamento",
    "status": "order status|status|payment status|transaction status|financial status|estado|estado pedido|bestellstatus|statut|stato|state of order",
    "supplier_id": "supplier id|supplierid|vendor id|id proveedor|proveedor id|codigo proveedor|lieferantennummer|lieferanten id|id fournisseur|id fornitore|seller id",
    "supplier_name": "supplier|supplier name|vendor|vendor name|proveedor|nombre proveedor|lieferant|fournisseur|fornitore",
}
GENERIC = {
    # header: what it is in a table of customers, of products, of orders and of suppliers. None if it could be several things
    "id": ("customer_id", "product_id", "order_id", "supplier_id"),
    "code": ("customer_id", "sku", "order_id", "supplier_id"),
    "name": ("customer_name", "product_name", None, "supplier_name"),
    "status": (NONE, NONE, "status", NONE),
    "date": (NONE, NONE, "order_date", NONE),
    "created at": (NONE, NONE, "order_date", NONE),
    "creation date": (NONE, NONE, "order_date", NONE),
    "created": (NONE, NONE, "order_date", NONE),
    "quantity": (NONE, "stock", "quantity", NONE),
    "qty": (NONE, "stock", "quantity", NONE),
    "title": (NONE, "product_name", "product_name", NONE),
    "description": (NONE, "description", None, NONE),
    "reference": (NONE, "sku", "order_id", NONE),
    "type": (NONE, NONE, NONE, NONE),
}
KINDS = ("customer", "product", "order", "supplier")
SUBJECT = {
    "customer": "customer|client|cliente|contact|buyer|user|person|firstname|lastname|first name|last name|birth|gender|address|phone|kunde",
    "product": "product|item|sku|catalog|stock|inventory|price|categor|articulo|producto|artikel|barcode|weight",
    "order": "order|invoice|sale|transaction|payment|purchase|pedido|factura|quantity|qty|total|amount|receipt|rental|ship",
    "supplier": "supplier|vendor|proveedor|lieferant",
}


def split(header: str) -> str:
    """OrderDate, order_date and "Order Date*" are the same words."""
    text = unicodedata.normalize("NFD", header)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
    text = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", text)
    text = re.sub(r"\(.*?\)", " ", text)
    return " ".join(re.findall(r"[a-z]+|\d+", text.lower()))


BOOK = {word.replace(" ", ""): name for name, words in WORDS.items() for word in words.split("|")}  # "firstname" is "first name"


def subject(name: str, headers: list[str]) -> str:
    """What each row of the table is: a customer, a product, an order or a supplier. The file's name counts as four headers."""
    votes: Counter[str] = Counter()
    for text, weight in [(split(name), 4), *((split(h), 1) for h in headers)]:
        for kind, words in SUBJECT.items():
            if any(w in text for w in words.split("|")):
                votes[kind] += weight
    if votes["order"] and votes["order"] * 1.6 >= max(votes.values()):
        return "order"
    return max(KINDS, key=lambda k: (votes[k], -KINDS.index(k)))


def look_up(name: str, headers: list[str]) -> list[str | None]:
    """The field of each header, `none` when the word is known and isn't a field here, or None when the dictionary doesn't know it."""
    row = KINDS.index(subject(name, headers))
    out: list[str | None] = []
    for h in headers:
        words = split(h)
        found = GENERIC[words][row] if words in GENERIC else BOOK.get(words.replace(" ", ""))
        out.append(found)
    return out


def hints(header: str) -> set[str]:
    """The fields named by a part of the header: "From Email Address" has an e-mail inside."""
    words = split(header).split()
    parts = {"".join(words[i:k]) for i in range(len(words)) for k in range(i + 1, len(words) + 1)}
    return {BOOK[p] for p in parts if p in BOOK}
