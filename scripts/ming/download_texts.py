"""Download the open-access PDFs of shortlisted candidates and turn them into plain text.

Reads data/ming/candidates/shortlist.csv (openalex_id, key), looks each work up in
data/ming/candidates/openalex_candidates.csv, saves data/ming/books/pdf/<key>.pdf and
data/ming/books/texts/<key>.txt (pdftotext -layout off). Prints which downloads failed or gave no text.

Usage: python scripts/ming/download_texts.py
"""

import csv
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[2]
CANDIDATES = ROOT / "data" / "ming" / "candidates"
PDF_DIR = ROOT / "data" / "ming" / "books" / "pdf"
TEXT_DIR = ROOT / "data" / "ming" / "books" / "texts"
HEADERS = {"User-Agent": "Mozilla/5.0 (research text-mining client)"}


def fetch(job: tuple[str, dict]) -> tuple[str, str]:
    key, work = job
    pdf, txt = PDF_DIR / f"{key}.pdf", TEXT_DIR / f"{key}.txt"
    if not pdf.exists():
        try:
            response = requests.get(work["pdf_url"], headers=HEADERS, timeout=90, allow_redirects=True)
        except requests.RequestException as error:
            return key, f"download failed: {type(error).__name__}"
        if response.status_code != 200 or not response.content.startswith(b"%PDF"):
            return key, f"no PDF (HTTP {response.status_code}, {response.headers.get('content-type', '?')})"
        pdf.write_bytes(response.content)
    subprocess.run(["pdftotext", "-enc", "UTF-8", str(pdf), str(txt)], check=False, capture_output=True)
    chars = len(txt.read_text(errors="ignore")) if txt.exists() else 0
    return key, f"ok, {chars:,} characters" if chars > 5000 else f"too little text ({chars} characters)"


def main() -> None:
    works = {r["openalex_id"]: r for r in csv.DictReader((CANDIDATES / "openalex_candidates.csv").open())}
    jobs = [(r["key"], works[r["openalex_id"]]) for r in csv.DictReader((CANDIDATES / "shortlist.csv").open())]
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    TEXT_DIR.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(6) as pool:
        results = list(tqdm(pool.map(fetch, jobs), total=len(jobs), desc="PDFs"))
    for key, status in results:
        print(f"{key:28} {status}")


if __name__ == "__main__":
    main()
