import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from database import definitions
from database.datamodel import AIAnswer, Criterion, Group, Right
from database.schema import create_table, insert_rows

DB_PATH = ROOT / "data" / "database" / "human_rights.duckdb"


def read_criteria() -> list[Criterion]:
    return [Criterion(name=criterion["name"], value=value) for criterion in definitions.CRITERIA for value in (criterion["values"] or [None])]


def read_archetype_groups() -> list[Group]:
    return [
        Group(
            name=AIAnswer(value=name),
            criteria=[Criterion(name=criterion, value=value) for criterion, value in criteria.items()],
            polity=definitions.POLITY,
        )
        for name, criteria in definitions.ARCHETYPE_GROUPS.items()
    ]


def read_rights() -> list[Right]:
    return [
        Right(name=AIAnswer(value=right), category=category)
        for category, rights in definitions.RIGHTS_CATEGORIES.items()
        for right in rights
    ]


def main() -> None:
    tables = {
        "criterion": (Criterion, read_criteria()),
        "archetype_group": (Group, read_archetype_groups()),
        "right": (Right, read_rights()),
    }
    con = duckdb.connect(str(DB_PATH))
    con.execute("DROP TABLE IF EXISTS right_category")
    for table, (model, rows) in tables.items():
        create_table(con, f'"{table}"', model)
        insert_rows(con, f'"{table}"', rows)
    con.close()
    print("definitions:", {table: len(rows) for table, (_, rows) in tables.items()})


if __name__ == "__main__":
    main()
