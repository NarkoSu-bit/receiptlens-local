"""Deterministic validation of a VisionPsy2 extraction.

The vision model reads; this module checks. A receipt is only marked
"verified" when the arithmetic on the paper agrees with the extraction:
line totals match qty x unit_price, items sum to the subtotal, and
subtotal - discount + tax equals the printed total. Anything else is
"needs_review" with explicit reasons, so a hallucinated number can never
silently become an expense record.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

TOLERANCE = 1.0  # receipts round to whole rupiah/yen/cents


def _num(value):
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        cleaned = re.sub(r"[^0-9.\-]", "", value.replace(",", ""))
        try:
            return float(cleaned)
        except ValueError:
            return None
    return None


@dataclass
class Validation:
    status: str  # "verified" | "needs_review"
    checks: list = field(default_factory=list)   # {name, ok, detail}
    reasons: list = field(default_factory=list)  # human-readable problems
    computed: dict = field(default_factory=dict)  # values derived from items

    def to_dict(self):
        return {
            "status": self.status,
            "checks": self.checks,
            "reasons": self.reasons,
            "computed": self.computed,
        }


def validate(extraction: dict) -> Validation:
    v = Validation(status="verified")
    items = extraction.get("items") or []

    if not items:
        v.reasons.append("No items were extracted.")
    if extraction.get("total") is None:
        v.reasons.append("Printed total is missing/unreadable.")
    if extraction.get("merchant") is None:
        v.reasons.append("Merchant name is missing/unreadable.")
    date = extraction.get("date")
    if not date or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(date)):
        v.reasons.append(f"Date is missing or not YYYY-MM-DD: {date!r}.")

    items_sum = 0.0
    for i, item in enumerate(items):
        qty = _num(item.get("qty")) or 1.0
        unit = _num(item.get("unit_price"))
        line = _num(item.get("line_total"))
        if line is None and unit is not None:
            line = qty * unit
            item["line_total"] = line
            v.reasons.append(
                f"Item {i + 1} ({item.get('name')!r}): line_total was missing, "
                f"derived as qty x unit_price = {line:g}.")
        if line is None:
            v.reasons.append(
                f"Item {i + 1} ({item.get('name')!r}): no readable price.")
            continue
        items_sum += line
        if unit is not None and abs(qty * unit - line) > TOLERANCE:
            v.checks.append({
                "name": f"line_total[{i}]", "ok": False,
                "detail": f"{qty:g} x {unit:g} = {qty * unit:g} != printed {line:g}"})
            v.reasons.append(
                f"Item {i + 1} ({item.get('name')!r}): qty x unit_price "
                f"({qty:g} x {unit:g} = {qty * unit:g}) != line_total {line:g}.")
        else:
            v.checks.append({"name": f"line_total[{i}]", "ok": True,
                             "detail": f"{qty:g} x {unit if unit is not None else line:g} = {line:g}"})

    v.computed["items_sum"] = items_sum
    subtotal = _num(extraction.get("subtotal"))
    discount = _num(extraction.get("discount")) or 0.0
    tax = _num(extraction.get("tax")) or 0.0
    total = _num(extraction.get("total"))

    if subtotal is not None and items:
        ok = abs(items_sum - subtotal) <= TOLERANCE
        v.checks.append({"name": "items_sum_vs_subtotal", "ok": ok,
                         "detail": f"items sum {items_sum:g} vs subtotal {subtotal:g}"})
        if not ok:
            v.reasons.append(
                f"Items sum to {items_sum:g} but printed subtotal is {subtotal:g} "
                f"(difference {items_sum - subtotal:g}). An item may be misread or missing.")
    base = subtotal if subtotal is not None else items_sum
    expected_total = base - discount + tax
    v.computed["expected_total"] = expected_total
    if total is not None:
        ok = abs(expected_total - total) <= TOLERANCE
        v.checks.append({"name": "total_equation", "ok": ok,
                         "detail": f"{base:g} - discount {discount:g} + tax {tax:g} "
                                   f"= {expected_total:g} vs printed total {total:g}"})
        if not ok:
            v.reasons.append(
                f"subtotal - discount + tax = {expected_total:g} but printed "
                f"total is {total:g} (difference {expected_total - total:g}).")

    # Scale sanity: Indonesian receipts print dots as thousand separators;
    # a model that reads "68.000" as 68.0 produces internally consistent but
    # 1000x-too-small amounts that arithmetic checks alone cannot catch.
    currency = str(extraction.get("currency") or "").upper()
    if total is not None and currency == "IDR" and 0 < total < 1000:
        v.reasons.append(
            f"Total {total:g} IDR is implausibly small; thousand separators "
            "were probably read as decimal points (scale error).")
    if total is not None and currency == "JPY" and 0 < total < 50:
        v.reasons.append(
            f"Total {total:g} JPY is implausibly small; check number scale.")

    uncertain = extraction.get("uncertain_fields") or []
    if uncertain:
        v.reasons.append(
            "Model flagged unreadable fields: " + ", ".join(map(str, uncertain)) + ".")

    if v.reasons:
        v.status = "needs_review"
    return v
