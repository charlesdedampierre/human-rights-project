import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from database import definitions
from database.datamodel import ArchetypeGroup, Criterion, RightCategory
from database.schema import create_table, insert_rows

DB_PATH = ROOT / "data" / "database" / "human_rights.duckdb"


def read_criteria() -> list[Criterion]:
    return [
        Criterion(
            label=c["label"],
            group_field=c["axis"].replace("c_", "criterion_", 1),
            positive_value=c["positive"],
            negative_values=c["negative"],
            position=position,
        )
        for position, c in enumerate(definitions.CRITERIA, start=1)
    ]


def read_right_categories() -> list[RightCategory]:
    rights = [(category, right) for category, names in definitions.RIGHTS_CATEGORIES.items() for right in names]
    return [RightCategory(right=right, category=category, position=position) for position, (category, right) in enumerate(rights, start=1)]


def read_archetype_groups() -> list[ArchetypeGroup]:
    return [
        ArchetypeGroup(name=name, polity=definitions.POLITY, criteria=criteria, population=definitions.POPULATION.get(name))
        for name, criteria in definitions.ARCHETYPE_GROUPS.items()
    ]


def main() -> None:
    tables = {
        "criterion": (Criterion, read_criteria()),
        "right_category": (RightCategory, read_right_categories()),
        "archetype_group": (ArchetypeGroup, read_archetype_groups()),
    }
    con = duckdb.connect(str(DB_PATH))
    for table, (model, rows) in tables.items():
        create_table(con, table, model)
        insert_rows(con, table, rows)
    con.close()
    print("definitions:", {table: len(rows) for table, (_, rows) in tables.items()})


if __name__ == "__main__":
    main()
