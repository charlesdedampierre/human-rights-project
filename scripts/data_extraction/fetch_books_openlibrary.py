"""Enrich the hand-curated list of scholarly books on Greek polities with Open Library, and their citations with OpenAlex, into data/clean/books/books.json."""

import csv
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import requests
from dotenv import load_dotenv
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from database.datamodel_raw import Book

SEED = ROOT / "data" / "clean" / "books" / "books_seed.tsv"
OUT = ROOT / "data" / "clean" / "books" / "books.json"
SEARCH = "https://openlibrary.org/search.json"
OPENALEX = "https://api.openalex.org/works"
load_dotenv(ROOT / ".env")
OPENALEX_KEY = {"api_key": os.environ["OPENALEX_API_KEY"]} if os.environ.get("OPENALEX_API_KEY") else {}
CITATION_RULE = (
    "Sum of cited_by_count over the OpenAlex records found by a title search that either list one of our authors and have a title starting like ours, "
    "or list no author at all and have our full title — the book's own record often has none. OpenAlex splits a book's citations across editions, reprints "
    "and translations, hence the sum. Records by other authors, reviews mostly, are left out."
)
FIELDS = "key,title,subtitle,author_name,first_publish_year,publisher,isbn,number_of_pages_median,edition_count,subject"
SEED_FIELDS = ("title", "authors", "first_published", "polities", "period_start", "period_end", "language")
OPENLIBRARY_FIELDS = {"subtitle": "subtitle", "publishers": "publisher", "isbn_13": "isbn", "number_of_pages": "number_of_pages_median", "edition_count": "edition_count", "subjects": "subject", "openlibrary_work": "key"}
CLAUDE = {
    "model_name": "claude-opus-5-5",
    "reasoning": (
        "Written by Claude from memory, when Charles de Dampierre asked for a list of contemporary academic books on the polities of ancient Greece, such as Josiah Ober's. "
        "No search was run to find the books — no keywords, no catalogue, no inclusion criteria: Claude listed the scholars and themes it associates with the field "
        "(Athenian democracy, Sparta, oligarchy, tyranny, federal states, citizenship and slavery, histories of the polis). "
        "The list is therefore neither exhaustive nor reproducible, leans to well-known English-language books, and the polities and periods are Claude's estimates. "
        "Open Library was queried afterwards, only to enrich books already chosen."
    ),
}
MATCH_RULES = {
    "pinned": "The work set by hand in books_seed.tsv openlibrary_work, the search having landed on the wrong one.",
    "title_author": "First result of a search on the title before any colon and one author's surname, kept when its title starts like ours.",
    "free_text": "First result of a free-text search on the title and first author's surname; can be the work in its original language.",
    "none": "Nothing found.",
}


def provenance(match: str, found: bool) -> dict:
    today = date.today()
    prov = {f: {"raw": (f"books/books_seed.tsv: {f}",), "ai_answer": CLAUDE} for f in SEED_FIELDS}
    prov["openlibrary_match"] = {"rule": MATCH_RULES[match]}
    if found:
        for field, key in OPENLIBRARY_FIELDS.items():
            prov[field] = {"raw": (f"{SEARCH}: {key}",), "rule": MATCH_RULES[match], "retrieved_on": today}
    if match == "pinned":
        prov["openlibrary_work"] = {"raw": ("books/books_seed.tsv: openlibrary_work",), "ai_answer": CLAUDE, "rule": "Checked by Claude against the work's authors and title on Open Library."}
    return prov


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


def normalize(text: str) -> str:
    return " ".join(re.sub(r"[^\w\s]", " ", text.lower()).split())


def is_our_book(record: dict, title: str, surnames: list[str]) -> bool:
    names = [(a["author"]["display_name"] or "").lower() for a in record["authorships"]]
    if not names:
        return normalize(record["title"]).startswith(normalize(title))
    return same_title(title, record["title"]) and any(s.lower() in n for n in names for s in surnames)


def openalex_citations(title: str, surnames: list[str]) -> tuple[int | None, tuple[str, ...]]:
    params = {"filter": f"title.search:{normalize(title)}", "per_page": 50, "select": "id,title,cited_by_count,authorships"}
    answer = requests.get(OPENALEX, params=params | OPENALEX_KEY, timeout=30).json()
    if "results" not in answer:
        raise RuntimeError(f"OpenAlex refused '{title}': {answer.get('message', answer)}")
    records = answer["results"]
    kept = [r for r in records if r["title"] and is_our_book(r, title, surnames)]
    if not kept:
        return None, ()
    return sum(r["cited_by_count"] for r in kept), tuple(r["id"].removeprefix("https://openalex.org/") for r in kept)


def rank_by_citations(books: list[dict]) -> None:
    counts = sorted((b["citation_count"] for b in books if b["citation_count"] is not None), reverse=True)
    for b in books:
        if b["citation_count"] is not None:
            b["popularity_ranking"] = counts.index(b["citation_count"]) + 1
            b["field_provenance"]["popularity_ranking"] = {"inputs": ("Book.citation_count",), "rule": "Rank of the book's citation_count among the books, 1 the most cited; ties share a rank."}


def to_book(row: dict) -> Book:
    authors = tuple(row["authors"].split(";"))
    surnames = [a.split()[-1] for a in authors]
    doc, match = search(row["title"], surnames, row["openlibrary_work"])
    citation_count, openalex_works = openalex_citations(row["title"], surnames)
    book = {
        "title": row["title"],
        "authors": authors,
        "first_published": int(row["first_published"]),
        "polities": tuple(row["polities"].split(";")),
        "period_start": int(row["period_start"]),
        "period_end": int(row["period_end"]),
        "language": row["language"],
        "retrieved_on": date.today(),
        "citation_count": citation_count,
        "openalex_works": openalex_works,
        "field_provenance": provenance(match, doc is not None),
    }
    if openalex_works:
        citations = {"raw": (f"{OPENALEX}: cited_by_count",), "rule": CITATION_RULE, "retrieved_on": date.today()}
        book["field_provenance"] |= {"citation_count": citations, "openalex_works": {**citations, "raw": (f"{OPENALEX}: id",)}}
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
    with ThreadPoolExecutor(4) as pool:
        raw = list(tqdm(pool.map(to_book, rows), total=len(rows), desc="Open Library + OpenAlex"))
    rank_by_citations(raw)
    for b in raw:
        year = b.pop("openlibrary_first_publish_year", None)
        if year and year != b["first_published"]:
            print(f"year differs: {b['title']} — seed {b['first_published']}, Open Library {year}")
    books = [Book(**b) for b in raw]
    OUT.write_text(json.dumps([b.model_dump(mode="json") for b in books], ensure_ascii=False, indent=1))
    missing = [b.title for b in books if b.openlibrary_match == "none"]
    print(f"{len(books)} books, {len(books) - len(missing)} found on Open Library. Not found: {missing}")
    print(f"No citations on OpenAlex: {[b.title for b in books if b.citation_count is None]}")


if __name__ == "__main__":
    main()
