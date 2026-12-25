"""Validator + parser tests. Run: python3 -m pytest tests/ -q
(or plain: python3 tests/test_validate.py)"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from receiptlens.backends import parse_extraction
from receiptlens.validate import validate

GOOD = {
    "merchant": "TOKO MAKMUR JAYA", "date": "2026-12-20", "currency": "IDR",
    "items": [
        {"name": "Beras Premium 5kg", "qty": 1, "unit_price": 68000, "line_total": 68000},
        {"name": "Minyak Goreng 2L", "qty": 2, "unit_price": 21000, "line_total": 42000},
    ],
    "subtotal": 110000, "discount": 0, "tax": 0, "total": 110000,
    "payment_method": "CASH", "uncertain_fields": [],
}


def test_good_receipt_verified():
    assert validate(dict(GOOD)).status == "verified"


def test_hallucinated_total_flagged():
    bad = dict(GOOD, total=999999)
    v = validate(bad)
    assert v.status == "needs_review"
    assert any("printed total" in r for r in v.reasons)


def test_missing_item_flagged():
    bad = dict(GOOD, items=GOOD["items"][:1])
    v = validate(bad)
    assert v.status == "needs_review"
    assert any("subtotal" in r for r in v.reasons)


def test_discount_tax_equation():
    ok = dict(GOOD, subtotal=110000, discount=11000, tax=9900, total=108900)
    assert validate(ok).status == "verified"


def test_uncertain_fields_force_review():
    v = validate(dict(GOOD, uncertain_fields=["date"]))
    assert v.status == "needs_review"


def test_dot_thousand_separator_normalized():
    raw = ('{"merchant": "X", "currency": "IDR", "items": '
           '[{"name": "A", "qty": 2, "unit_price": "21.000", '
           '"line_total": "42.000"}], "subtotal": "42.000", '
           '"discount": 0, "tax": 0, "total": "42.000"}')
    ext = parse_extraction(raw)
    assert ext["total"] == 42000
    assert ext["items"][0]["unit_price"] == 21000
    assert ext["_corrections"], "corrections must be recorded, not silent"


def test_usd_decimal_not_normalized():
    raw = '{"merchant": "X", "currency": "USD", "items": [], "total": 68.500}'
    assert parse_extraction(raw)["total"] == 68.5


def test_parse_fenced_json():
    raw = 'Here is the receipt:\n```json\n{"merchant": "X", "total": 5}\n```'
    assert parse_extraction(raw)["merchant"] == "X"


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
    print("all tests passed")
