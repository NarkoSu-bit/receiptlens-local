"""ReceiptLens Local CLI.

  python3 -m receiptlens.cli analyze examples/receipt_clear.png
  python3 -m receiptlens.cli analyze examples/receipt_clear.png \
      --recorded results/receipt_clear.raw.json --csv expenses.csv

The agent loop: VisionPsy2 sees the receipt -> strict JSON extraction ->
deterministic arithmetic validation -> expense record (JSON + optional CSV
row). Records that fail validation are still exported, but stamped
needs_review with the reasons, never silently trusted.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from .backends import BackendError, parse_extraction, run_recorded, run_visionpsy
from .prompt import EXTRACTION_PROMPT
from .validate import validate

CSV_FIELDS = ["date", "merchant", "currency", "total", "items",
               "payment_method", "status", "source_image"]


def analyze(image: Path, recorded: Path | None = None, cli=None) -> dict:
    if recorded is not None:
        run = run_recorded(recorded)
    else:
        kwargs = {"cli": Path(cli)} if cli else {}
        run = run_visionpsy(image, **kwargs)
    extraction = parse_extraction(run["raw_text"])
    validation = validate(extraction)
    return {
        "source_image": str(image),
        "backend": run["backend"],
        "model_seconds": run["seconds"],
        "prompt": EXTRACTION_PROMPT,
        "raw_model_answer": run["raw_text"],
        "extraction": extraction,
        "validation": validation.to_dict(),
        "expense_record": {
            "date": extraction.get("date"),
            "merchant": extraction.get("merchant"),
            "currency": extraction.get("currency"),
            "total": extraction.get("total"),
            "items": len(extraction.get("items") or []),
            "payment_method": extraction.get("payment_method"),
            "status": validation.status,
            "source_image": str(image),
        },
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="receiptlens", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("analyze", help="Read one receipt image")
    p.add_argument("image", type=Path)
    p.add_argument("--recorded", type=Path,
                   help="Replay a saved raw model answer instead of running the model")
    p.add_argument("--cli", help="Path to llama-mtmd-cli (or set LLAMA_MTMD_CLI)")
    p.add_argument("--out", type=Path, help="Write full result JSON here")
    p.add_argument("--csv", type=Path, help="Append the expense row to this CSV")
    args = parser.parse_args(argv)

    try:
        result = analyze(args.image, recorded=args.recorded, cli=args.cli)
    except (BackendError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    record = result["expense_record"]
    print(f"merchant : {record['merchant']}")
    print(f"date     : {record['date']}   currency: {record['currency']}")
    for item in result["extraction"].get("items") or []:
        print(f"  {item.get('qty')} x {item.get('name')} @ {item.get('unit_price')}"
              f" = {item.get('line_total')}")
    print(f"total    : {record['total']} ({record['payment_method']})")
    print(f"status   : {record['status']}  backend: {result['backend']}"
          f"  model_seconds: {result['model_seconds']}")
    for correction in result["extraction"].get("_corrections") or []:
        print(f"  corrected: {correction}")
    for reason in result["validation"]["reasons"]:
        print(f"  review: {reason}")

    if args.out:
        args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False))
        print(f"wrote {args.out}")
    if args.csv:
        new = not args.csv.exists()
        with args.csv.open("a", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=CSV_FIELDS)
            if new:
                writer.writeheader()
            writer.writerow(record)
        print(f"appended expense row to {args.csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
