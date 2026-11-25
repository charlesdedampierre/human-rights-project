import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "greeks")]

from shared.schema import create_table, insert_rows
from database.datamodel_raw import CulturaIndividual

CULTURA_DB = ROOT.parent / "cultura" / "cultura_database" / "data" / "humans_clean.duckdb"
AUTHORS_TSV = ROOT / "data" / "greeks" / "clean" / "perseus" / "perseus_authors_cleaned.tsv"
WORKS_TSV = ROOT / "data" / "greeks" / "clean" / "perseus" / "perseus_works_wikidata.tsv"
CANONICAL_AUTHOR = {"tlg0062": "Lucian of Samosata", "tlg0061": "Pseudo-Lucian"}
DB_PATH = ROOT / "data" / "greeks" / "database" / "human_rights.duckdb"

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


def read_cultura_rows() -> dict[str, dict]:
    con = duckdb.connect(str(CULTURA_DB), read_only=True)
    con.register("author_qids", pd.DataFrame({"qid": author_qids()}))
    cursor = con.execute(INDIVIDUALS_QUERY)
    names = [column[0] for column in cursor.description]
    rows = {row[0]: dict(zip(names, row)) for row in cursor.fetchall()}
    con.close()
    return rows


def project_author_fields() -> dict[str, dict]:
    authors = pd.read_csv(AUTHORS_TSV, sep="\t")
    works = pd.read_csv(WORKS_TSV, sep="\t").drop_duplicates("author_code").set_index("author_code")
    fields = {}
    for author in authors.itertuples(index=False):
        impact_date = pd.to_numeric(author.impact_date, errors="coerce")
        work = works.loc[author.author_code] if author.author_code in works.index else None
        fields[author.author_code] = {
            "perseus_author_code": author.author_code,
            "wikidata_id": author.wikidata_id if str(author.wikidata_id).startswith("Q") else None,
            "perseus_name": CANONICAL_AUTHOR.get(author.author_code, work.perseus_author if work is not None else author.perseus_author),
            "impact_date": None if pd.isna(impact_date) else int(impact_date),
            "impact_date_precision": None if pd.isna(author.impact_date_precision) else author.impact_date_precision,
            "cliopatria_polity": None if pd.isna(author.cliopatria_polity) else author.cliopatria_polity,
            "is_historian": None if work is None else bool(work.historian),
        }
    return fields


def read_authors() -> dict[str, CulturaIndividual]:
    cultura = read_cultura_rows()
    authors = {}
    for code, fields in project_author_fields().items():
        row = {**cultura.get(fields["wikidata_id"], {}), **fields}
        authors[code] = CulturaIndividual(**{name: value for name, value in row.items() if value is not None})
    return authors


def read_cultura_individuals() -> list[CulturaIndividual]:
    return [author for author in read_authors().values() if author.wikidata_id and author.name_en]


def main() -> None:
    qids = author_qids()
    individuals = read_cultura_individuals()
    con = duckdb.connect(str(DB_PATH))
    create_table(con, "cultura_individual", CulturaIndividual)
    insert_rows(con, "cultura_individual", individuals)
    con.close()
    missing = sorted(set(qids) - {i.wikidata_id for i in individuals})
    print(f"cultura_individual: {len(individuals)} authors found in Cultura, of {len(qids)} author qids. Not found: {missing}")


if __name__ == "__main__":
    main()
