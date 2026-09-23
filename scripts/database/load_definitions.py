import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from database import definitions
from database.datamodel import Criterion, Group, Right
from database.polities import polity_named
from database.schema import create_table, insert_rows

DB_PATH = ROOT / "data" / "database" / "human_rights.duckdb"
HAND_WRITTEN = "Written by hand, copied from notebook 29."


def defined_in(constant: str) -> dict:
    return {"raw": (f"database/definitions.py: {constant}",), "rule": HAND_WRITTEN}


def read_criteria() -> list[Criterion]:
    return [
        Criterion(name=criterion["name"], value=value, field_provenance={"value": defined_in("CRITERIA")})
        for criterion in definitions.CRITERIA
        for value in (criterion["values"] or [None])
    ]


def read_archetype_groups() -> list[Group]:
    return [
        Group(
            name=name,
            criteria=[Criterion(name=criterion, value=value, field_provenance={"value": defined_in("ARCHETYPE_GROUPS")}) for criterion, value in criteria.items()],
            polity=polity_named(definitions.POLITY, defined_in("POLITY")),
            field_provenance={"name": defined_in("ARCHETYPE_GROUPS"), "criteria": defined_in("ARCHETYPE_GROUPS"), "polity": defined_in("POLITY")},
        )
        for name, criteria in definitions.ARCHETYPE_GROUPS.items()
    ]


def read_rights() -> list[Right]:
    return [
        Right(name=right, category=category, field_provenance={"name": defined_in("RIGHTS_CATEGORIES"), "category": defined_in("RIGHTS_CATEGORIES")})
        for category, rights in definitions.RIGHTS_CATEGORIES.items()
        for right in rights
    ]


def main() -> None:
    tables = {
        "criterion": (Criterion, read_criteria()),
        "group": (Group, read_archetype_groups()),
        "right": (Right, read_rights()),
    }
    con = duckdb.connect(str(DB_PATH))
    con.execute("DROP TABLE IF EXISTS right_category")
    con.execute("DROP TABLE IF EXISTS archetype_group")
    for table, (model, rows) in tables.items():
        create_table(con, f'"{table}"', model)
        insert_rows(con, f'"{table}"', rows)
    con.close()
    print("definitions:", {table: len(rows) for table, (_, rows) in tables.items()})


if __name__ == "__main__":
    main()
