import json
import re
import sys
import unicodedata
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "greeks")]

from shared.schema import create_table, insert_rows
from database.datamodel_raw import Book

BOOKS_JSON = ROOT / "data" / "greeks" / "clean" / "books" / "books.json"
BOOKS_DIR = ROOT / "data" / "greeks" / "books"
DB_PATH = ROOT / "data" / "greeks" / "database" / "human_rights.duckdb"


def file_stem(book: dict) -> str:
    """'ober_1989_mass_and_elite_in_democratic_athens': first author's surname, first edition year, title."""
    text = f"{book['authors'][0].split()[-1]} {book['first_published']} {book['title']}"
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return "_".join(re.findall(r"[a-z0-9]+", ascii_text.lower()))


def link_to_file(book: dict) -> str | None:
    path = BOOKS_DIR / f"{file_stem(book)}.pdf"
    return str(path.relative_to(ROOT)) if path.exists() else None


def read_books() -> list[Book]:
    return [Book(**book, link_to_file=link_to_file(book)) for book in json.loads(BOOKS_JSON.read_text())]


def main() -> None:
    books = read_books()
    con = duckdb.connect(str(DB_PATH))
    create_table(con, "book", Book)
    insert_rows(con, "book", books)
    con.close()
    print(f"book: {len(books)} books, {sum(b.openalex_citation_count is not None for b in books)} with OpenAlex citations, {sum(b.link_to_file is not None for b in books)} with a file")


if __name__ == "__main__":
    main()
