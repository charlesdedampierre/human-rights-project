"""Find open-access scholarly works on social status and law in Ming China (1368-1644).

Searches OpenAlex (open-access filter, full-text links) for a list of topics, merges the hits, and drops
the works already in data/ming/sources.csv. Writes data/ming/candidates/openalex_candidates.csv, one row
per work with its DOI, venue, citation count and open-access PDF link, for a human (or Claude) to shortlist.

Usage: python scripts/ming/find_articles.py
"""

import csv
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "ming" / "candidates" / "openalex_candidates.csv"
KNOWN_DOIS = (ROOT / "data" / "ming" / "zotero" / "dois.txt").read_text().lower().split()

TOPICS = [
    "Ming dynasty slavery bondservants", "Ming China mean people jianmin status", "Ming Code law status punishment",
    "Ming dynasty women property law", "Ming dynasty widows chastity", "Ming dynasty eunuchs", "Ming military households hereditary",
    "Ming sumptuary laws clothing status", "Ming civil service examination gentry privileges", "Ming imperial clan princes stipends",
    "Ming merchants status salt", "Ming dynasty household registration corvee", "Ming dynasty lineage rules servants",
    "Ming China tenant farmers landlords", "Ming dynasty Muslims ethnic minorities law", "Ming dynasty concubines marriage law",
    "Ming dynasty Buddhist monks ordination", "Ming dynasty artisans households", "Ming dynasty courtesans entertainers",
    "Ming China tribal chieftains tusi", "Ming dynasty foreigners tributary envoys law", "late Ming social hierarchy status",
]
FIELDS = "id,doi,title,publication_year,type,authorships,primary_location,open_access,cited_by_count,best_oa_location,language"


def search(topic: str) -> list[dict]:
    params = {"search": topic, "filter": "is_oa:true,publication_year:>1950", "per_page": 50, "select": FIELDS}
    response = requests.get("https://api.openalex.org/works", params=params, timeout=60)
    response.raise_for_status()
    return [dict(w, topic=topic) for w in response.json()["results"]]


def row(work: dict) -> dict:
    oa, loc = work.get("best_oa_location") or {}, work.get("primary_location") or {}
    return {
        "doi": (work.get("doi") or "").replace("https://doi.org/", "").lower(),
        "title": work.get("title"),
        "year": work.get("publication_year"),
        "type": work.get("type"),
        "authors": "; ".join(a["author"]["display_name"] for a in work.get("authorships", [])),
        "venue": ((loc.get("source") or {}).get("display_name")),
        "language": work.get("language"),
        "cited_by_count": work.get("cited_by_count"),
        "oa_status": (work.get("open_access") or {}).get("oa_status"),
        "pdf_url": oa.get("pdf_url"),
        "landing_url": oa.get("landing_page_url"),
        "license": oa.get("license"),
        "topic": work["topic"],
        "openalex_id": work["id"],
    }


def main() -> None:
    with ThreadPoolExecutor(6) as pool:
        hits = [w for ws in tqdm(pool.map(search, TOPICS), total=len(TOPICS), desc="OpenAlex topics") for w in ws]
    rows = {}
    for r in map(row, hits):
        if r["doi"] in KNOWN_DOIS or not r["title"]:
            continue
        rows.setdefault(r["openalex_id"], r)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(next(iter(rows.values()))))
        writer.writeheader()
        writer.writerows(sorted(rows.values(), key=lambda r: -(r["cited_by_count"] or 0)))
    print(f"{len(hits)} hits, {len(rows)} distinct new works, {sum(bool(r['pdf_url']) for r in rows.values())} with a PDF link -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
