"""Vision backends.

Real backend: QVAC VisionPsy2-850M GGUF running locally through
llama.cpp's llama-mtmd-cli (free, offline, Apache-2.0 weights).
Recorded backend: replays a saved raw model answer so judges can rerun
the full pipeline (parse -> validate -> export) without the 578 MB model.
Recorded output is always labelled as such; it is never presented as a
live model run.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import time
from pathlib import Path

from .prompt import EXTRACTION_PROMPT

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MODEL = ROOT / "models" / "VisionPsy2-850M-q4_k_m-imat.gguf"
DEFAULT_MMPROJ = ROOT / "models" / "mmproj-VisionPsy2-850M-q8.gguf"
DEFAULT_CLI = Path(os.environ.get("LLAMA_MTMD_CLI", "llama-mtmd-cli"))


class BackendError(RuntimeError):
    pass


def run_visionpsy(image: Path, cli: Path = DEFAULT_CLI,
                  model: Path = DEFAULT_MODEL, mmproj: Path = DEFAULT_MMPROJ,
                  threads: int = 4, timeout: int = 900) -> dict:
    """Run VisionPsy2-850M on one image. Returns raw text + timing."""
    for label, path in (("llama-mtmd-cli", cli), ("model", model), ("mmproj", mmproj)):
        if label == "llama-mtmd-cli":
            if "/" in str(path) and not Path(path).exists():
                raise BackendError(f"{label} not found at {path}. See README setup.")
        elif not Path(path).exists():
            raise BackendError(f"{label} not found at {path}. Run scripts/download_model.sh.")
    cmd = [
        str(cli), "-m", str(model), "--mmproj", str(mmproj),
        "--image", str(image), "-p", EXTRACTION_PROMPT,
        "-c", "8192", "--temp", "0", "--jinja", "-ngl", "0",
        "--image-min-tokens", "64", "--image-max-tokens", "4096",
        "-t", str(threads), "-n", "1024",
    ]
    started = time.time()
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    elapsed = time.time() - started
    if proc.returncode != 0:
        raise BackendError(
            f"llama-mtmd-cli exited {proc.returncode}:\n{proc.stderr[-2000:]}")
    return {"raw_text": proc.stdout.strip(), "seconds": round(elapsed, 1),
            "backend": "visionpsy2-850m-gguf-q4_k_m-imat/llama.cpp-cpu",
            "command": " ".join(cmd)}


def run_recorded(recorded_path: Path) -> dict:
    data = json.loads(Path(recorded_path).read_text())
    return {"raw_text": data["raw_text"], "seconds": data.get("seconds"),
            "backend": "recorded:" + data.get("backend", "unknown"),
            "command": "(recorded replay; see results/ for the live run)"}


_NUMERIC_FIELDS = ("qty", "unit_price", "line_total",
                   "subtotal", "discount", "tax", "total")
# Currencies whose receipts use a dot as thousand separator and have no
# minor unit in everyday use. "68.000" on an IDR receipt is 68000, not 68.0.
_DOT_THOUSAND_CURRENCIES = {"IDR", "JPY", "KRW", "VND"}


def _normalize_number(value, currency, field_name, corrections):
    """Convert one numeric field, fixing locale thousand separators.

    VisionPsy2 reliably copies Indonesian amounts verbatim ("68.000" as a
    string, or 10.800 as a JSON number) even when told not to. The literal
    is preserved via parse_float=str so "10.800" is distinguishable from
    10.8, then dot-thousand grouping is removed deterministically and the
    correction is recorded — never applied silently.
    """
    if value is None or isinstance(value, bool):
        return value
    literal = str(value).strip()
    if currency in _DOT_THOUSAND_CURRENCIES and re.fullmatch(
            r"-?\d{1,3}(?:\.\d{3})+", literal):
        fixed = int(literal.replace(".", ""))
        corrections.append(
            f"{field_name}: {literal!r} -> {fixed} "
            f"(dot thousand separator, {currency})")
        return fixed
    try:
        number = float(literal.replace(",", ""))
    except ValueError:
        return value
    return int(number) if number == int(number) else number


def parse_extraction(raw_text: str) -> dict:
    """Extract the JSON object from a model answer, tolerating fences/prose.

    Numeric literals are preserved as strings during parsing so locale
    normalization can tell "10.800" (ten thousand eight hundred IDR) apart
    from 10.8. Applied corrections are listed in extraction["_corrections"].
    """
    text = raw_text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.MULTILINE)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise BackendError(f"Model answer contained no JSON object:\n{raw_text[:500]}")
    try:
        extraction = json.loads(text[start:end + 1],
                                parse_float=str, parse_int=str)
    except json.JSONDecodeError as exc:
        raise BackendError(f"Model JSON did not parse ({exc}):\n{raw_text[:500]}") from exc
    currency = str(extraction.get("currency") or "").upper()
    corrections = []
    for field_name in _NUMERIC_FIELDS:
        if field_name in extraction:
            extraction[field_name] = _normalize_number(
                extraction[field_name], currency, field_name, corrections)
    for i, item in enumerate(extraction.get("items") or []):
        for field_name in ("qty", "unit_price", "line_total"):
            if field_name in item:
                item[field_name] = _normalize_number(
                    item[field_name], currency,
                    f"items[{i}].{field_name}", corrections)
    extraction["_corrections"] = corrections
    return extraction
