"""Generate three synthetic, fictional receipt photos + ground truth.

1. receipt_clear.png    — clean minimarket receipt (IDR)
2. receipt_blurry.png   — same style, blurred + rotated + low contrast
                           (the required tricky case)
3. receipt_discount.png — confusing: promo discount, tax, service charge,
                           cash tendered and change lines

All merchants, prices and dates are invented. Run:
  python3 scripts/make_examples.py
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "examples"
W = 640


def font(size):
    for candidate in ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
                      "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def render(lines, path):
    height = 70 + 34 * len(lines)
    img = Image.new("RGB", (W, height), (250, 248, 240))
    draw = ImageDraw.Draw(img)
    y = 30
    for text, size, bold in lines:
        draw.text((36, y), text, fill=(25, 25, 25), font=font(size))
        y += 34 if size <= 24 else 42
    img.save(path)
    return img


def row(name, qty, unit):
    return (f"{name:<22}{qty:>2} x {unit:>7,} {qty * unit:>9,}".replace(",", "."), 22, False)


clear_lines = [
    ("TOKO MAKMUR JAYA", 30, True),
    ("Jl. Merdeka No. 88, Tuban", 20, False),
    ("2026-12-20  09:41", 20, False),
    ("-" * 42, 20, False),
    row("Beras Premium 5kg", 1, 68000),
    row("Minyak Goreng 2L", 2, 21000),
    row("Telur Ayam 1kg", 1, 27500),
    row("Gula Pasir 1kg", 3, 14500),
    ("-" * 42, 20, False),
    ("SUBTOTAL               180.000", 22, False),
    ("TOTAL                  180.000", 24, True),
    ("BAYAR TUNAI            200.000", 22, False),
    ("KEMBALI                 20.000", 22, False),
    ("Terima kasih!", 20, False),
]
# 68000 + 42000 + 27500 + 43500 = 181000 -> fix subtotal lines below
clear_lines[9] = ("SUBTOTAL               181.000", 22, False)
clear_lines[10] = ("TOTAL                  181.000", 24, True)
clear_lines[12] = ("KEMBALI                 19.000", 22, False)

blurry_lines = [
    ("WARUNG BU SARI", 30, True),
    ("Pasar Baru Blok C-12", 20, False),
    ("2026-12-21  07:15", 20, False),
    ("-" * 42, 20, False),
    row("Kopi Bubuk 200g", 2, 18000),
    row("Susu Kental Manis", 4, 11500),
    row("Roti Tawar", 1, 16000),
    ("-" * 42, 20, False),
    ("TOTAL                   98.000", 24, True),
    ("QRIS", 22, False),
    ("Terima kasih!", 20, False),
]
# 36000 + 46000 + 16000 = 98000 OK

discount_lines = [
    ("SATE & GRILL NUSANTARA", 28, True),
    ("Jl. Sudirman Kav. 21, Jakarta", 20, False),
    ("2026-12-22  19:03", 20, False),
    ("-" * 42, 20, False),
    row("Sate Ayam 10 tusuk", 2, 35000),
    row("Nasi Putih", 2, 8000),
    row("Es Teh Manis", 2, 6000),
    row("Kerupuk Udang", 1, 10000),
    ("-" * 42, 20, False),
    ("SUBTOTAL               108.000", 22, False),
    ("PROMO MEMBER -10%      -10.800", 22, False),
    ("PB1 10%                  9.720", 22, False),
    ("TOTAL                  106.920", 24, True),
    ("KARTU DEBIT            106.920", 22, False),
    ("Terima kasih!", 20, False),
]
# items 70000+16000+12000+10000=108000; -10800 +9720 = 106920 OK

GROUND_TRUTH = {
    "receipt_clear": {
        "merchant": "TOKO MAKMUR JAYA", "date": "2026-12-20", "currency": "IDR",
        "items": [
            {"name": "Beras Premium 5kg", "qty": 1, "unit_price": 68000, "line_total": 68000},
            {"name": "Minyak Goreng 2L", "qty": 2, "unit_price": 21000, "line_total": 42000},
            {"name": "Telur Ayam 1kg", "qty": 1, "unit_price": 27500, "line_total": 27500},
            {"name": "Gula Pasir 1kg", "qty": 3, "unit_price": 14500, "line_total": 43500},
        ],
        "subtotal": 181000, "discount": 0, "tax": 0, "total": 181000,
        "payment_method": "CASH"},
    "receipt_blurry": {
        "merchant": "WARUNG BU SARI", "date": "2026-12-21", "currency": "IDR",
        "items": [
            {"name": "Kopi Bubuk 200g", "qty": 2, "unit_price": 18000, "line_total": 36000},
            {"name": "Susu Kental Manis", "qty": 4, "unit_price": 11500, "line_total": 46000},
            {"name": "Roti Tawar", "qty": 1, "unit_price": 16000, "line_total": 16000},
        ],
        "subtotal": None, "discount": 0, "tax": 0, "total": 98000,
        "payment_method": "QRIS"},
    "receipt_discount": {
        "merchant": "SATE & GRILL NUSANTARA", "date": "2026-12-22", "currency": "IDR",
        "items": [
            {"name": "Sate Ayam 10 tusuk", "qty": 2, "unit_price": 35000, "line_total": 70000},
            {"name": "Nasi Putih", "qty": 2, "unit_price": 8000, "line_total": 16000},
            {"name": "Es Teh Manis", "qty": 2, "unit_price": 6000, "line_total": 12000},
            {"name": "Kerupuk Udang", "qty": 1, "unit_price": 10000, "line_total": 10000},
        ],
        "subtotal": 108000, "discount": 10800, "tax": 9720, "total": 106920,
        "payment_method": "CARD"},
}


def main():
    OUT.mkdir(exist_ok=True)
    render(clear_lines, OUT / "receipt_clear.png")
    img = render(blurry_lines, OUT / "receipt_blurry.png")
    img = img.rotate(4, expand=True, fillcolor=(235, 232, 225))
    img = img.filter(ImageFilter.GaussianBlur(radius=2.2))
    # wash out contrast like a faded thermal print
    img = Image.blend(img, Image.new("RGB", img.size, (245, 243, 238)), 0.35)
    img.save(OUT / "receipt_blurry.png")
    render(discount_lines, OUT / "receipt_discount.png")
    (OUT / "ground_truth.json").write_text(
        json.dumps(GROUND_TRUTH, indent=2, ensure_ascii=False))
    print("wrote", sorted(p.name for p in OUT.iterdir()))


if __name__ == "__main__":
    main()
