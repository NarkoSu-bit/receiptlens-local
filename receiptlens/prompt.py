"""The exact prompt sent to VisionPsy2. Kept in one place so results are
reproducible and the submission can quote it verbatim."""

EXTRACTION_PROMPT = """You are reading a photo of a shopping receipt. Extract ONLY what is printed on the receipt. Do not guess values you cannot read; use null instead and list the field name in "uncertain_fields".

Reply with ONE JSON object and nothing else, in exactly this shape:
{
  "merchant": "store name or null",
  "date": "YYYY-MM-DD or null",
  "currency": "ISO code like IDR, JPY, USD, or null",
  "items": [
    {"name": "item name", "qty": 1, "unit_price": 0, "line_total": 0}
  ],
  "subtotal": 0,
  "discount": 0,
  "tax": 0,
  "total": 0,
  "payment_method": "CASH, CARD, QRIS, ... or null",
  "uncertain_fields": ["field names you could not read clearly"]
}

Rules:
- Numbers are plain numbers without thousand separators or currency symbols.
- IMPORTANT: on Indonesian receipts a dot is a THOUSAND separator, not a decimal point. "68.000" means sixty-eight thousand and must be output as 68000, never 68. "1.250.500" must be output as 1250500. A comma is the decimal separator: "9.720,50" means 9720.5.
- qty, unit_price and line_total come from the receipt; if only a line total is printed, set qty to 1 and unit_price equal to line_total.
- discount and tax are 0 when not printed. subtotal is null when no subtotal line is printed; never copy the total into subtotal.
- Look carefully between SUBTOTAL and TOTAL for extra lines: PROMO/DISKON lines are the discount (output as a positive amount, e.g. "PROMO MEMBER -10%  -10.800" -> discount 10800) and PB1/PPN/TAX lines are the tax (e.g. "PB1 10%  9.720" -> tax 9720). Do not drop these lines; subtotal - discount + tax must equal the printed total.
- payment_method mapping: "TUNAI"/"CASH" -> "CASH", "KARTU DEBIT"/"KARTU KREDIT"/"DEBIT"/"CREDIT" -> "CARD", "QRIS" -> "QRIS". Read the actual payment line; do not default to CASH.
- Keep item names exactly as printed.
- Output JSON only. No explanation, no markdown fences."""
