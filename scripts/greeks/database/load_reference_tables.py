import sys
from collections import Counter
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "greeks")]

from database import definitions
from database.datamodel import GreekGroup, GreekRight, GreekRule
from shared.datamodel import Criterion, Polity
from database.load_rules import read_rules
from database.polities import period_polity
from shared.schema import create_table, insert_rows

DB_PATH = ROOT / "data" / "greeks" / "database" / "human_rights.duckdb"


def from_rules(fields: tuple[str, ...], rule: str) -> dict:
    return {"inputs": fields, "rule": rule}


def most_frequent(values: list):
    counted = Counter(v for v in values if v is not None)
    return counted.most_common(1)[0][0] if counted else None


def read_criteria(rules: tuple[GreekRule, ...]) -> list[Criterion]:
    seen = {(c.name, c.value) for rule in rules for c in rule.targeted_group.group.criteria}
    source = from_rules(("Rule.targeted_group.group.criteria",), "Every distinct criterion value found among the rules' groups.")
    return [Criterion(name=name, value=value, field_provenance={"name": source, "value": source}) for name, value in sorted(seen, key=lambda nv: (nv[0], nv[1] or ""))]


def read_groups(rules: tuple[GreekRule, ...]) -> list[GreekGroup]:
    by_key: dict[tuple, list[GreekGroup]] = {}
    for rule in rules:
        group = rule.targeted_group.group
        by_key.setdefault((group.name, group.polity.name if group.polity else None), []).append(group)
    source = from_rules(("Rule.targeted_group.group",), "One row per distinct pair of group label and rule polity; the canonical groups and criteria are answered once per label and pair, so every rule of the pair carries the same.")
    immutability = from_rules(("Rule.targeted_group.group.immutability",), "The most frequent score among the rules of the pair, the model scoring each rule on its own.")
    groups = []
    for (_, _), instances in sorted(by_key.items(), key=lambda kv: (kv[0][0], kv[0][1] or "")):
        first = instances[0]
        groups.append(GreekGroup(
            name=first.name,
            emic_label=first.emic_label,
            canonical_groups=first.canonical_groups,
            group_meta=first.group_meta,
            criteria=first.criteria,
            immutability=most_frequent([g.immutability for g in instances]),
            polity=first.polity,
            requires_rights_definition=first.requires_rights_definition,
            field_provenance={field: source for field in ["name", "emic_label", "canonical_groups", "criteria", "polity", "requires_rights_definition"]} | {"immutability": immutability} | ({"group_meta": first.field_provenance["group_meta"]} if "group_meta" in first.field_provenance else {}),
        ))
    return groups


def read_rights(rules: tuple[GreekRule, ...]) -> list[GreekRight]:
    by_name: dict[str, list[GreekRight]] = {}
    for rule in rules:
        if rule.right and rule.right.name:
            by_name.setdefault(rule.right.name, []).append(rule.right)
    source = from_rules(("Rule.right.name",), "Every distinct right a model assigned to a rule.")
    most = from_rules(("Rule.right.canonical_resource", "Rule.right.is_new_right"), "The most frequent answer among the rules of the right.")
    return [
        GreekRight(
            name=name,
            canonical_resource=most_frequent([r.canonical_resource for r in rights]),
            is_new_right=most_frequent([r.is_new_right for r in rights]),
            category=rights[0].category,
            field_provenance={"name": source, "canonical_resource": most, "is_new_right": most} | ({"category": rights[0].field_provenance["category"]} if "category" in rights[0].field_provenance else {}),
        )
        for name, rights in sorted(by_name.items())
    ]


def read_periods() -> list[Polity]:
    return [Polity(**period_polity(*period)) for period in definitions.PERIODS]


def main() -> None:
    rules = read_rules()
    tables = {
        "criterion": (Criterion, read_criteria(rules)),
        "group": (GreekGroup, read_groups(rules)),
        "right": (GreekRight, read_rights(rules)),
        "polity": (Polity, read_periods()),
    }
    con = duckdb.connect(str(DB_PATH))
    for table, (model, rows) in tables.items():
        create_table(con, f'"{table}"', model)
        insert_rows(con, f'"{table}"', rows)
    con.close()
    print("reference tables:", {table: len(rows) for table, (_, rows) in tables.items()})


if __name__ == "__main__":
    main()
