"""Download one version of a primary work as plain text, from Wikisource or the Internet Archive.

  python scripts/ming/download_work_versions.py wikisource <zh|en> "<page title>" <work_key>
      the page and every subpage under it (大明律/01, 大明律/02, ...), wikitext stripped of markup, in title order
  python scripts/ming/download_work_versions.py archive <identifier> <work_key>
      the item's OCR / plain-text file (*_djvu.txt or *.txt)

Writes data/ming/works/texts/<work_key>__<source>.txt and prints one JSON line: file_path, url, text_length
(characters, whitespace excluded), word_count, pages. ctext.org needs a paid API key for full texts, so it is
not a source here: a text found only there is recorded with its URL and no file.
"""

import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

import requests
from requests.adapters import HTTPAdapter
from tqdm import tqdm
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "ming" / "works" / "texts"
HEADERS = {"User-Agent": "research-text-collector/0.1 (academic use)"}
# Wikisource answers 429 when many requests come from one address: wait and retry, honouring Retry-After
SESSION = requests.Session()
SESSION.mount("https://", HTTPAdapter(max_retries=Retry(total=8, backoff_factor=2, status_forcelist=(429, 500, 502, 503, 504), respect_retry_after_header=True)))


def strip_wikitext(text: str) -> str:
    text = re.sub(r"<ref[^>]*>.*?</ref>|<ref[^>]*/>", "", text, flags=re.S)
    for _ in range(3):  # nested templates
        text = re.sub(r"\{\{[^{}]*\}\}", "", text)
    text = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", text)  # [[link|label]] -> label
    text = re.sub(r"\[https?://\S+ ([^\]]*)\]", r"\1", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"^\s*(\{\||\|\}|\|-|!).*$", "", text, flags=re.M)  # table frame
    text = re.sub(r"^\s*\|\s*", "", text, flags=re.M)
    text = re.sub(r"'{2,}", "", text)
    text = re.sub(r"^=+\s*(.*?)\s*=+$", r"\1", text, flags=re.M)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def wikisource(lang: str, title: str) -> tuple[str, str, int]:
    api = f"https://{lang}.wikisource.org/w/api.php"
    pages, params = [title], {"action": "query", "list": "allpages", "apprefix": f"{title}/", "aplimit": 500, "format": "json"}
    while True:
        data = SESSION.get(api, params=params, headers=HEADERS, timeout=60).json()
        pages += [p["title"] for p in data["query"]["allpages"]]
        if "continue" not in data:
            break
        params.update(data["continue"])

    def raw(page: str) -> str:
        r = SESSION.get(f"https://{lang}.wikisource.org/w/index.php", params={"title": page, "action": "raw"}, headers=HEADERS, timeout=60)
        if r.status_code != 200:  # never write a text with a juan silently missing
            raise RuntimeError(f"{page}: HTTP {r.status_code} after retries")
        return strip_wikitext(r.text)

    with ThreadPoolExecutor(4) as pool:
        texts = list(tqdm(pool.map(raw, pages), total=len(pages), desc=title))
    return "\n\n".join(t for t in texts if t), f"https://{lang}.wikisource.org/wiki/{quote(title)}", len(pages)


def archive(identifier: str) -> tuple[str, str, int]:
    files = SESSION.get(f"https://archive.org/metadata/{identifier}", headers=HEADERS, timeout=60).json().get("files", [])
    names = [f["name"] for f in files if f["name"].endswith("_djvu.txt")] or [f["name"] for f in files if f["name"].endswith(".txt")]
    if not names:
        raise SystemExit(f"{identifier}: no text file in the item")
    text = SESSION.get(f"https://archive.org/download/{identifier}/{quote(names[0])}", headers=HEADERS, timeout=120).text
    return text, f"https://archive.org/details/{identifier}", 1


def main() -> None:
    source = sys.argv[1]
    if source == "wikisource":
        lang, title, key = sys.argv[2:5]
        text, url, pages = wikisource(lang, title)
        label = f"{lang}.wikisource"
    elif source == "archive":
        identifier, key = sys.argv[2:4]
        text, url, pages = archive(identifier)
        label = "archive.org"
    else:
        raise SystemExit(__doc__)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{key}__{label}.txt"
    path.write_text(text)
    chinese = len(re.findall(r"[一-鿿]", text)) > len(text) / 4
    print(json.dumps({"file_path": str(path.relative_to(ROOT)), "url": url, "pages": pages,
                      "text_length": len(re.sub(r"\s", "", text)), "word_count": None if chinese else len(text.split())}, ensure_ascii=False))


if __name__ == "__main__":
    main()
