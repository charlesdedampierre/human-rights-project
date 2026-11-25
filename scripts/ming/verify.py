"""Verify that each rule's verbatim appears in its source text (typography-insensitive).

Usage: python scripts/ming/verify.py <key>
Checks data/ming/extracted/by_text/<key>.json (a list of rules, or {"rules": [...], ...}) against
data/ming/books/texts/<key>.txt, prints the verbatims not found, and writes <key>.verified.json with a
`verified` flag on every rule.
"""

import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEXTS = ROOT / "data" / "ming" / "books" / "texts"
BY_TEXT = ROOT / "data" / "ming" / "extracted" / "by_text"


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).replace("\u00ad", "")  # soft hyphens left by pdftotext
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = re.sub(r"[-‐‑]\s*\n\s*(?=[a-z])", "", s)  # a word hyphenated at a line end; not an em dash
    s = re.sub(r"[‐-―−]", "-", s)
    return re.sub(r"\s+", " ", s).lower().strip()


def main(key: str) -> None:
    text = norm((TEXTS / f"{key}.txt").read_text(errors="ignore"))
    data = json.loads((BY_TEXT / f"{key}.json").read_text())
    rules = data["rules"] if isinstance(data, dict) else data
    for rule in rules:
        verbatim = norm(rule.get("verbatim", ""))
        rule["verified"] = bool(verbatim) and verbatim in text
        if not rule["verified"]:
            print("NOT FOUND:", rule.get("verbatim", "")[:160])
    (BY_TEXT / f"{key}.verified.json").write_text(json.dumps(data, ensure_ascii=False, indent=1))
    print(f"{key}: {sum(r['verified'] for r in rules)}/{len(rules)} verified")


if __name__ == "__main__":
    main(sys.argv[1])
