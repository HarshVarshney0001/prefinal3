"""Check the downloaded annual-report PDFs listed in data/source_register.csv.

For each file it records size, SHA-256, page count and whether the PDF has real
text (not a scan). Writes data/processed/download_check.csv.

Run from the repo root:  python preprocessing/check_downloads.py
"""
import csv
import hashlib
from pathlib import Path

import fitz  # PyMuPDF

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
REGISTER = ROOT / "data" / "source_register.csv"
OUT = ROOT / "data" / "processed" / "download_check.csv"

MIN_CHARS = 50  # a page with less text than this counts as empty (cover, image page)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def check(path: Path) -> dict:
    with fitz.open(path) as doc:
        chars = [len(page.get_text().strip()) for page in doc]
    empty = sum(c < MIN_CHARS for c in chars)
    return {
        "bytes": path.stat().st_size,
        "sha256": sha256(path),
        "pages": len(chars),
        "text_chars": sum(chars),
        "empty_pages": empty,
        # a scanned report has (almost) no extractable text
        "machine_readable": "yes" if empty < 0.2 * len(chars) else "NO - looks scanned",
    }


def main() -> None:
    rows = list(csv.DictReader(REGISTER.open(encoding="utf-8")))
    results = []
    for row in rows:
        path = RAW / row["file"]
        result = {"company": row["company"], "file": row["file"]}
        if path.exists():
            result.update(check(path))
        else:
            result["machine_readable"] = "MISSING"
        results.append(result)
        print(f"{row['company']:15} {result.get('pages', '-'):>5} pages  "
              f"{result.get('bytes', 0) / 1e6:6.1f} MB  {result['machine_readable']}")

    fields = ["company", "file", "bytes", "sha256", "pages", "text_chars",
              "empty_pages", "machine_readable"]
    with OUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(results)
    print(f"\nwrote {OUT.relative_to(ROOT.parent)}")


if __name__ == "__main__":
    main()
