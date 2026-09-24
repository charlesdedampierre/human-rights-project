"""Enrich the hand-curated list of scholarly books on Greek polities with Open Library, into data/clean/books/books.json."""

import csv
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import requests
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from database.datamodel_raw import Book

SEED = ROOT / "data" / "clean" / "books" / "books_seed.tsv"
OUT = ROOT / "data" / "clean" / "books" / "books.json"
SEARCH = "https://openlibrary.org/search.json"
FIELDS = "key,title,subtitle,author_name,first_publish_year,publisher,isbn,number_of_pages_median,edition_count,subject"


def first_doc(**params) -> dict | None:
    docs = requests.get(SEARCH, params={**params, "limit": 1, "fields": FIELDS}, timeout=30).json()["docs"]
    return docs[0] if docs else None


def same_title(ours: str, theirs: str) -> bool:
    ours, theirs = ours.lower(), theirs.lower()
    return theirs.startswith(ours.split(":")[0]) or ours.startswith(theirs)


def search(title: str, surnames: list[str], pinned: str) -> tuple[dict | None, str]:
    if pinned:
        return first_doc(q=f"key:/works/{pinned}"), "pinned"
    for surname in surnames:
        doc = first_doc(title=title.split(":")[0], author=surname)
        if doc and same_title(title, doc["title"]):
            return doc, "title_author"
    doc = first_doc(q=f"{title.split(':')[0]} {surnames[0]}")
    return (doc, "free_text") if doc else (None, "none")


def to_book(row: dict) -> Book:
    authors = tuple(row["authors"].split(";"))
    doc, match = search(row["title"], [a.split()[-1] for a in authors], row["openlibrary_work"])
    book = {
        "title": row["title"],
        "authors": authors,
        "first_published": int(row["first_published"]),
        "polities": tuple(row["polities"].split(";")),
        "period_start": int(row["period_start"]),
        "period_end": int(row["period_end"]),
        "language": row["language"],
        "retrieved_on": date.today(),
    }
    if doc:
        book |= {
            "subtitle": doc.get("subtitle"),
            "publishers": tuple(doc.get("publisher", [])),
            "isbn_13": tuple(sorted(i for i in doc.get("isbn", []) if len(i) == 13)),
            "number_of_pages": doc.get("number_of_pages_median"),
            "edition_count": doc.get("edition_count"),
            "subjects": tuple(doc.get("subject", [])),
            "openlibrary_work": doc["key"].removeprefix("/works/"),
            "openlibrary_match": match,
            "openlibrary_first_publish_year": doc.get("first_publish_year"),
        }
    return book


def main() -> None:
    rows = list(csv.DictReader(SEED.open(), delimiter="\t"))
    with ThreadPoolExecutor(8) as pool:
        raw = list(tqdm(pool.map(to_book, rows), total=len(rows), desc="Open Library"))
    for b in raw:
        year = b.pop("openlibrary_first_publish_year", None)
        if year and year != b["first_published"]:
            print(f"year differs: {b['title']} — seed {b['first_published']}, Open Library {year}")
    books = [Book(**b) for b in raw]
    OUT.write_text(json.dumps([b.model_dump(mode="json") for b in books], ensure_ascii=False, indent=1))
    missing = [b.title for b in books if b.openlibrary_match == "none"]
    print(f"{len(books)} books, {len(books) - len(missing)} found on Open Library. Not found: {missing}")


if __name__ == "__main__":
    main()
