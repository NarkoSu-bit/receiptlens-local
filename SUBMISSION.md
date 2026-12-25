# DoraHacks BUIDL draft — VisionPsy Hackathon (Track 01 Everyday apps)

> Draft prepared 25 Dec 2026, before the submission window. Per hackathon
> rules ("tell us what you built this week"), re-run all examples fresh
> during 11–17 Jan 2027, update RESULTS.md with those timestamps, record
> the ≤2-minute demo video, then submit. Registration + submissions close
> 17 Jan 2027 16:00 UTC (23:00 WIB). Do not submit this draft as-is.

## Project name
ReceiptLens Local

## Tagline
A fully local vision agent that turns receipt photos into arithmetic-validated
expense records with QVAC VisionPsy2-850M — no cloud, no API keys, no fees.

## Who it helps
Small shop owners, warung keepers and migrant workers who keep paper receipts
and retype them into expense notes by hand. Photograph the receipt; get a
structured record (merchant, date, items, total, payment method) exported to
JSON/CSV — with a guarantee a plain OCR dump cannot give: the numbers are
checked against each other before they are trusted.

## What we built
- VisionPsy2-850M GGUF (q4_k_m-imat + q8 mmproj) running locally via stock
  llama.cpp `llama-mtmd-cli` on CPU, temperature 0, strict-JSON prompt
  (exact prompt in `receiptlens/prompt.py`, embedded in every result).
- A deterministic validator: line totals vs qty × unit_price, items sum vs
  printed subtotal, subtotal − discount + tax vs printed total. Records are
  stamped `verified` or `needs_review` with explicit reasons — a misread
  digit is flagged with its exact difference instead of silently corrupting
  the expense book.
- CLI + CSV export, three fictional example receipts (clear / blurry+rotated
  tricky case / promo+tax confusing case) with ground truth, unit tests, and
  a recorded-replay mode so judges can rerun the pipeline without the model.

## What we reused
QVAC VisionPsy2-850M weights (Apache-2.0), llama.cpp (MIT, pinned b11938),
Python stdlib, Pillow for synthetic example generation. No other model, no
cloud service, no paid API.

## Results
See RESULTS.md in the repo: three examples with image, expected values, the
original VisionPsy2 answer, the final validated record, and any corrections
marked. [UPDATE with hackathon-week rerun numbers before submitting.]

## Demo video
[TODO: ≤2-minute public video, playable without login, showing one full run
start to finish including the blurry tricky case. Upload, then paste link
here and in the BUIDL form via + Video.]

## Code
[TODO: public GitHub/GitLab/Bitbucket link judges can open. Setup + run
commands are in README.md.]

## Device / model / prompt disclosure
- Device: 4-core Linux VM, CPU only (no GPU), ~8 GB RAM.
- Model: qvac/VisionPsy2-850M-GGUF q4_k_m-imat + mmproj q8, llama.cpp b11938,
  `--temp 0 --jinja -ngl 0 --image-min-tokens 64 --image-max-tokens 4096 -c 8192`.
- Prompt: verbatim in `receiptlens/prompt.py`.
- Tool roles: VisionPsy2 reads the receipt; Python stdlib parses, validates
  arithmetic and exports. Nothing else decides anything.

## Tricky case feedback for Research
[Fill from RESULTS.md after the hackathon-week rerun: what we expected, what
VisionPsy2 returned on the blurry receipt, and what we would like improved.]
