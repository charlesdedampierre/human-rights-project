import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from database.schema import create_table, insert_rows
from database.datamodel import CulturaIndividual
from database.dates import date_from_iso
from database.polities import polity_with_id

CULTURA_DB = ROOT.parent / "cultura" / "cultura_database" / "data" / "humans_clean.duckdb"
AUTHORS_TSV = ROOT / "data" / "clean" / "perseus" / "perseus_authors_cleaned.tsv"
DB_PATH = ROOT / "data" / "database" / "human_rights.duckdb"

INDIVIDUALS_QUERY = """
WITH polities AS (
    SELECT wikidata_id,
           list(polity_name ORDER BY overlap_years DESC, polity_name) AS polity_names,
           list(polity_id ORDER BY overlap_years DESC, polity_name) AS polity_ids,
           list(overlap_years ORDER BY overlap_years DESC, polity_name) AS polity_overlap_years
    FROM individuals_cliopatria
    WHERE wikidata_id IN (SELECT qid FROM author_qids)
    GROUP BY wikidata_id
),
enwiki AS (
    SELECT wikidata_id, min(url) AS enwiki_url
    FROM wikimedia_links
    WHERE site = 'en.wikipedia.org' AND wikidata_id IN (SELECT qid FROM author_qids)
    GROUP BY wikidata_id
)
SELECT i.wikidata_id, i.name_en, i.description_en, i.occupations_en,
       i.birthdate, i.birthdate_precision, i.deathdate, i.deathdate_precision,
       f.floruit_period_start, f.floruit_period_end, f.method AS floruit_method,
       p.polity_names, p.polity_ids, p.polity_overlap_years,
       e.enwiki_url
FROM individuals i
LEFT JOIN individuals_floruit_period f USING (wikidata_id)
LEFT JOIN polities p USING (wikidata_id)
LEFT JOIN enwiki e USING (wikidata_id)
WHERE i.wikidata_id IN (SELECT qid FROM author_qids)
"""


def author_qids() -> list[str]:
    authors = pd.read_csv(AUTHORS_TSV, sep="\t")
    return sorted(q for q in authors.wikidata_id.dropna().unique() if q.startswith("Q"))


def read_cultura_individuals() -> list[CulturaIndividual]:
    con = duckdb.connect(str(CULTURA_DB), read_only=True)
    con.register("author_qids", pd.DataFrame({"qid": author_qids()}))
    cursor = con.execute(INDIVIDUALS_QUERY)
    names = [column[0] for column in cursor.description]
    rows = cursor.fetchall()
    con.close()
    return [individual(dict(zip(names, row))) for row in rows]


def individual(row: dict) -> CulturaIndividual:
    row["birth_date"] = date_from_iso(row.pop("birthdate"), row.pop("birthdate_precision"))
    row["death_date"] = date_from_iso(row.pop("deathdate"), row.pop("deathdate_precision"))
    source = {"raw": ("cultura humans_clean.duckdb: individuals_cliopatria.polity_name",)}
    row["polities"] = [polity_with_id(i, name, source) for name, i in zip(row.pop("polity_names") or (), row.get("polity_ids") or ())]
    return CulturaIndividual(**{name: value for name, value in row.items() if value is not None})


def main() -> None:
    qids = author_qids()
    individuals = read_cultura_individuals()
    con = duckdb.connect(str(DB_PATH))
    create_table(con, "cultura_individual", CulturaIndividual)
    insert_rows(con, "cultura_individual", individuals)
    con.close()
    missing = sorted(set(qids) - {i.wikidata_id for i in individuals})
    print(f"cultura_individual: {len(individuals)} of {len(qids)} author qids found in Cultura. Not found: {missing}")


if __name__ == "__main__":
    main()
