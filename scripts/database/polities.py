from pathlib import Path

import duckdb

from database.dates import date_from_year

CULTURA_DB = Path(__file__).resolve().parents[3] / "cultura" / "cultura_database" / "data" / "humans_clean.duckdb"
CLIOPATRIA_QUERY = """
SELECT p.id, p.name, min(t.from_year) AS inception, max(t.to_year) AS dissolution
FROM polities_cliopatria p
LEFT JOIN polities_periods_cliopatria t ON t.polity_id = p.id
GROUP BY p.id, p.name
"""
CLIOPATRIA_RAW = ("cultura humans_clean.duckdb: polities_cliopatria.id, polities_periods_cliopatria.from_year, .to_year",)


def read_cliopatria() -> dict[str, dict]:
    con = duckdb.connect(str(CULTURA_DB), read_only=True)
    rows = con.execute(CLIOPATRIA_QUERY).fetchall()
    con.close()
    return {"by_id": {r[0]: r for r in rows}, "by_name": {r[1]: r for r in rows}}


CLIOPATRIA = read_cliopatria()


def cliopatria_fields(row: tuple, how: str) -> dict:
    cliopatria_id, _, inception, dissolution = row
    source = {"raw": CLIOPATRIA_RAW, "rule": how}
    return {
        "cliopatria_id": cliopatria_id,
        "inception_date": date_from_year(inception),
        "dissolution_date": date_from_year(dissolution),
        "field_provenance": {"cliopatria_id": source, "inception_date": {**source, "rule": f"{how} Earliest start of its periods."}, "dissolution_date": {**source, "rule": f"{how} Latest end of its periods."}},
    }


def polity_named(name: str | None, name_source: dict) -> dict | None:
    if not name:
        return None
    polity = {"name": name, "field_provenance": {"name": name_source}}
    row = CLIOPATRIA["by_name"].get(name)
    if row:
        matched = cliopatria_fields(row, "Found in Cliopatria by exact name.")
        polity.update({k: v for k, v in matched.items() if k != "field_provenance"})
        polity["field_provenance"].update(matched["field_provenance"])
    return polity


def polity_with_id(cliopatria_id: int, name: str, name_source: dict) -> dict:
    polity = {"name": name, "field_provenance": {"name": name_source}}
    row = CLIOPATRIA["by_id"].get(cliopatria_id)
    if row:
        matched = cliopatria_fields(row, "Cultura's own match to Cliopatria.")
        polity.update({k: v for k, v in matched.items() if k != "field_provenance"})
        polity["field_provenance"].update(matched["field_provenance"])
    return polity
