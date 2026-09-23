import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from database import definitions
from database.datamodel import ArchetypeGroup, Criterion, RightCategory
from database.schema import create_table, insert_rows

DB_PATH = ROOT / "data" / "database" / "human_rights.duckdb"


def polarity(criterion: dict, value: str) -> str | None:
    if criterion["positive_value"] is None:
        return None
    if value == criterion["positive_value"]:
        return "positive"
    return "negative" if value in criterion["negative_values"] else "neutral"


def criterion_row(criterion: dict, value: str | None, position: int) -> Criterion:
    return Criterion(
        name=criterion["name"],
        value=value,
        polarity=polarity(criterion, value),
        label=criterion["positive_label"] if value == criterion["positive_value"] else None,
        group_field=criterion["group_field"],
        position=position,
    )


def read_criteria() -> list[Criterion]:
    return [
        criterion_row(criterion, value, position)
        for position, criterion in enumerate(definitions.CRITERIA, start=1)
        for value in (criterion["values"] or [None])
    ]


def read_right_categories() -> list[RightCategory]:
    rights = [(category, right) for category, names in definitions.RIGHTS_CATEGORIES.items() for right in names]
    return [RightCategory(right=right, category=category, position=position) for position, (category, right) in enumerate(rights, start=1)]


def read_archetype_groups() -> list[ArchetypeGroup]:
    by_name = {criterion["name"]: criterion for criterion in definitions.CRITERIA}
    positions = {criterion["name"]: position for position, criterion in enumerate(definitions.CRITERIA, start=1)}
    return [
        ArchetypeGroup(
            name=name,
            polity=definitions.POLITY,
            criteria=[criterion_row(by_name[name], value, positions[name]) for name, value in criteria.items()],
            population=definitions.POPULATION.get(name),
        )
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
