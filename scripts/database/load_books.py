import json
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from database.schema import create_table, insert_rows
from database.datamodel_raw import Book

BOOKS_JSON = ROOT / "data" / "clean" / "books" / "books.json"
DB_PATH = ROOT / "data" / "database" / "human_rights.duckdb"


def read_books() -> list[Book]:
    return [Book(**book) for book in json.loads(BOOKS_JSON.read_text())]


def main() -> None:
    books = read_books()
    con = duckdb.connect(str(DB_PATH))
    create_table(con, "book", Book)
    insert_rows(con, "book", books)
    con.close()
    print(f"book: {len(books)} books, {sum(b.openalex_citation_count is not None for b in books)} with OpenAlex citations")


if __name__ == "__main__":
    main()
