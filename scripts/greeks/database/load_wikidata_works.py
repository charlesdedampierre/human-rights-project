import json
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "greeks")]

from shared.schema import create_table, insert_rows
from database.datamodel_raw import WikidataWork

WIKIDATA_JSON = ROOT / "data" / "greeks" / "clean" / "wikidata" / "wikidata_works.json"
DB_PATH = ROOT / "data" / "greeks" / "database" / "human_rights.duckdb"


def read_wikidata_works() -> list[WikidataWork]:
    payload = json.loads(WIKIDATA_JSON.read_text())
    return [WikidataWork(qid=qid, retrieved_on=payload["retrieved_on"], **item) for qid, item in payload["items"].items()]


def main() -> None:
    works = read_wikidata_works()
    con = duckdb.connect(str(DB_PATH))
    create_table(con, "wikidata_work", WikidataWork)
    insert_rows(con, "wikidata_work", works)
    con.close()
    print(f"wikidata_work: {len(works)} items, retrieved {works[0].retrieved_on}")


if __name__ == "__main__":
    main()
