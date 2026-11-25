import json
from functools import lru_cache
import sys
from collections import Counter
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "greeks")]

from database.datamodel import GreekRule
from shared.dates import date_from_year
from database.load_cultura import read_authors
from database.polities import period_of_year, polity_named
from shared.schema import create_table, insert_rows

CLEAN = ROOT / "data" / "greeks" / "clean"
ANSWERS = CLEAN / "classifications"
FINAL_RULES_TSV = ROOT / "data" / "greeks" / "rules_dataset_april_2026.tsv"
FINAL_WITH_CRITERIA_TSV = CLEAN / "final" / "rules_with_criteria.tsv"
FINAL_GRANULAR_TSV = CLEAN / "final" / "rule_resource_granular.tsv"
DB_PATH = ROOT / "data" / "greeks" / "database" / "human_rights.duckdb"

EXTRACTION_RUNS = ["core_v1", "core_v1_random100", "core_v1_random20"]
EXTRACTION_FIELDS = {
    "rule": "rule_name",
    "criteria": "criteria",
    "verbatim": "verbatim",
    "contemporary": "verbatim_contemporary",
    "factuality": "verbatim_factuality",
    "confidence": "rule_confidence",
}
LIST_FIELDS = {"criteria", "verbatim", "canonical_groups", "resource_types"}
RESOURCE_DIMENSIONS = {
    "resource_materiality": ("materiality", "materiality_reasoning"),
    "resource_generality": ("generality", "generality_reasoning"),
    "resource_persistence": ("persistence", "persistence_reasoning"),
}
RULE_DIMENSIONS = {
    "rule_contemporarity": ("rule_contemporarity", "contemporarity_reasoning"),
    "opinion_vs_fact": ("verbatim_opinion_vs_fact", "opinion_vs_fact_reasoning"),
    "tautology": ("rule_tautology", "tautology_reasoning"),
}
CRITERIA = {
    "c_sex": "Sex",
    "c_age": "Age",
    "c_ownership_status": "Ownership status",
    "c_ancestry": "Ancestry",
    "c_residence": "Residence",
    "c_wealth": "Wealth",
    "c_kinship_role": "Kinship role",
    "c_occupation": "Occupation",
}


def run_log(folder: Path) -> dict:
    log = json.loads((folder / "_run_log.json").read_text())
    return {"model_name": log["model"], "prompt_id": log["prompt"]}


def provenance(raw: str, run: dict, reasoning: str | None = None) -> dict:
    return {"raw": (raw,), "ai_answer": {**run, "reasoning": reasoning}}


def put(target: dict, field: str, value, source: dict) -> None:
    target[field] = (value or ()) if field in LIST_FIELDS else value
    target.setdefault("field_provenance", {})[field] = source


def located(path: Path, key: str) -> str:
    return f"{path.relative_to(CLEAN)}: {key}"


def answers_by_rule(folder_pattern: str, id_key: str) -> dict[str, tuple[dict, dict, str]]:
    found = {}
    for folder in sorted(ANSWERS.glob(folder_pattern)):
        run = run_log(folder)
        for path in sorted(folder.glob("_batch_*.json")):
            batch = json.loads(path.read_text())
            for index, (rule_id, scores) in enumerate(zip(batch.get(id_key, []), batch["scores"])):
                found[rule_id] = (scores, run, located(path, f"scores[{index}]"))
    return found


def answers_by_label(folder: str, answer_key: str) -> dict[str, tuple[object, dict, str]]:
    run = run_log(ANSWERS / folder)
    found = {}
    for path in sorted((ANSWERS / folder).glob("_batch_*.json")):
        batch = json.loads(path.read_text())
        labels = {item["i"]: item["value"] for item in batch["items"]}
        for index, parsed in enumerate(batch.get("parsed") or []):
            found[labels[parsed["i"]]] = (parsed[answer_key], run, located(path, f"parsed[{index}].{answer_key}"))
    return found


def group_criteria_by_pair() -> dict[tuple[str, str], tuple[dict, dict, str]]:
    folder = ANSWERS / "group_criteria"
    run = run_log(folder)
    found = {}
    for path in sorted(folder.glob("_batch_*.json")):
        batch = json.loads(path.read_text())
        for index, (pair, scores) in enumerate(zip(batch["pair_keys"], batch["scores"])):
            found[tuple(pair)] = (scores, run, located(path, f"scores[{index}]"))
    return found


def right_categories() -> dict[str, tuple[str, dict, str, str]]:
    folder = ANSWERS / "right_category"
    if not (folder / "_run_log.json").exists():
        return {}
    run = run_log(folder)
    found = {}
    for path in sorted(folder.glob("_batch_*.json")):
        batch = json.loads(path.read_text())
        rights = {item["i"]: item["right"] for item in batch["items"]}
        for index, answer in enumerate(batch["parsed"]):
            category = None if answer.get("category") in (None, "null", "None") else answer["category"]
            found[rights[answer["i"]]] = (category, run, located(path, f"parsed[{index}].category"), answer.get("reasoning"))
    return found


def consolidated_groups() -> dict[str, tuple[str, dict, str, str]]:
    folder = ANSWERS / "group_meta_consolidated"
    if not (folder / "_run_log.json").exists():
        return {}
    run = run_log(folder)
    found = {}
    for path in sorted(folder.glob("_batch_*.json")):
        batch = json.loads(path.read_text())
        labels = {item["i"]: item["group"] for item in batch["items"]}
        for index, answer in enumerate(batch["parsed"]):
            group_meta = None if answer.get("group_meta") in (None, "null", "None") else answer["group_meta"]
            found[labels[answer["i"]]] = (group_meta, run, located(path, f"parsed[{index}].group_meta"), answer.get("reasoning"))
    return found


def extractions() -> dict[str, tuple[dict, str, dict, str]]:
    found = {}
    for name in EXTRACTION_RUNS:
        run = run_log(ANSWERS / name)
        for path in sorted((ANSWERS / name).glob("tlg*.json")):
            extraction = json.loads(path.read_text())
            for index, rule in enumerate(extraction["extracted_rules"]):
                found[f"{extraction['_file_id']}::{index}"] = (rule, extraction["_file_id"], run, located(path, f"extracted_rules[{index}]"))
    return found


def criteria_list(answer: dict, run: dict, where: str) -> list[dict]:
    reasoning = answer.get("criterion_reasoning")
    return [
        {"name": name, "value": answer[key], "field_provenance": {"value": provenance(f"{where}.{key}", run, reasoning)}}
        for key, name in CRITERIA.items()
        if key in answer
    ]


def build_rule(rule_id: str, sources: dict) -> GreekRule:
    extracted, file_id, run, where = sources["extractions"][rule_id]
    reasoning = extracted.get("reasoning")
    rule = {"rule_id": rule_id, "work_id": file_id.rsplit(".", 1)[0], "file_id": file_id}
    author = sources["authors"].get(file_id.split(".")[0])
    rule["period"] = period_of_year(author.impact_date if author else None)
    rule["field_provenance"] = {
        "rule_id": {"raw": (where,), "rule": "'<file_id>::<index>', the rule's position in the extraction answer."},
        "file_id": {"raw": (f"{where.split(':')[0]}: _file_id",)},
        "work_id": {"inputs": ("Rule.file_id",), "rule": "file_id less its version: the Perseus work id."},
        "period": {"inputs": ("CulturaIndividual.impact_date",), "raw": ("database/definitions.py: PERIODS",), "rule": "The window the author's impact date falls in. The windows are arbitrary, set by Charles de Dampierre."},
    }
    for key, field in EXTRACTION_FIELDS.items():
        put(rule, field, extracted.get(key), provenance(f"{where}.{key}", run, reasoning))

    group, targeted_group, resource = {}, {}, {}
    put(group, "name", extracted["group"], provenance(f"{where}.group", run, reasoning))
    put(targeted_group, "directionality", extracted["directionality"], provenance(f"{where}.directionality", run, reasoning))
    put(resource, "name", extracted["resource"], provenance(f"{where}.resource", run, reasoning))

    if extracted["group"] in sources["group_meta"]:
        value, label_run, label_where = sources["group_meta"][extracted["group"]]
        put(group, "canonical_groups", value, provenance(label_where, label_run))
    if extracted["group"] in sources["group_meta_consolidated"]:
        value, label_run, label_where, label_reasoning = sources["group_meta_consolidated"][extracted["group"]]
        put(group, "group_meta", value, provenance(label_where, label_run, label_reasoning))
    if extracted["resource"] in sources["resource_meta"]:
        canonical, label_run, label_where = sources["resource_meta"][extracted["resource"]]
        put(resource, "canonical_resource", canonical, provenance(label_where, label_run))
        if canonical in sources["resource_type"]:
            value, type_run, type_where = sources["resource_type"][canonical]
            put(resource, "resource_types", value, provenance(type_where, type_run))

    if rule_id in sources["granular"]:
        granular, answer_run, answer_where = sources["granular"][rule_id]
        right = {}
        for key, field in [("right", "name"), ("parent_meta", "canonical_resource"), ("is_new", "is_new_right")]:
            put(right, field, granular.get(key), provenance(f"{answer_where}.{key}", answer_run, granular.get("reasoning")))
        if granular.get("right") in sources["right_category"]:
            category, category_run, category_where, category_reasoning = sources["right_category"][granular.get("right")]
            put(right, "category", category, provenance(category_where, category_run, category_reasoning))
        rule["right"] = right

    polity = None
    if rule_id in sources["polity_time"]:
        answer, answer_run, answer_where = sources["polity_time"][rule_id]
        polity = answer.get("rule_polity")
        polity_source = provenance(f"{answer_where}.rule_polity", answer_run, answer.get("rule_polity_reasoning"))
        put(rule, "rule_polity", polity_named(polity, polity_source), polity_source)
        put(rule, "rule_date", date_from_year(answer.get("rule_date")), provenance(f"{answer_where}.rule_date", answer_run, answer.get("rule_time_reasoning")))

    if rule_id in sources["dimensions"]:
        answer, answer_run, answer_where = sources["dimensions"][rule_id]
        for score, (field, reason_key) in RULE_DIMENSIONS.items():
            put(rule, field, answer.get(score), provenance(f"{answer_where}.{score}", answer_run, answer.get(reason_key)))
        for score, (field, reason_key) in RESOURCE_DIMENSIONS.items():
            put(resource, field, answer.get(score), provenance(f"{answer_where}.{score}", answer_run, answer.get(reason_key)))
        put(group, "immutability", answer.get("group_immutability"), provenance(f"{answer_where}.group_immutability", answer_run, answer.get("immutability_reasoning")))

    group["polity"] = polity_named(polity, {"inputs": ("Rule.rule_polity",), "rule": "The rule polity."})
    group.setdefault("field_provenance", {})["polity"] = {"inputs": ("Rule.rule_polity",), "rule": "The rule polity: the group's criteria were judged for the group label within it."}
    if (extracted["group"], polity) in sources["group_criteria"]:
        answer, answer_run, answer_where = sources["group_criteria"][(extracted["group"], polity)]
        group["criteria"] = criteria_list(answer, answer_run, answer_where)
        for key, field in [("requires_rights_definition", "requires_rights_definition"), ("emic_label", "emic_label")]:
            put(group, field, answer.get(key), provenance(f"{answer_where}.{key}", answer_run, answer.get("criterion_reasoning")))

    targeted_group["group"] = group
    return GreekRule(**rule, targeted_group=targeted_group, resource=resource)


def as_text(value) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    if isinstance(value, (list, tuple)):
        return ";".join(str(v).strip() for v in value)
    if isinstance(value, str) and ";" in value:
        return ";".join(v.strip() for v in value.split(";"))
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def criterion_value(criteria, name: str):
    return next((c.value for c in criteria if c.name == name), None)


def compare_with_final(rules: list[GreekRule]) -> Counter:
    final = pd.read_csv(FINAL_WITH_CRITERIA_TSV, sep="\t").set_index("rule_id")
    granular = pd.read_csv(FINAL_GRANULAR_TSV, sep="\t").set_index("rule_id")
    checks = {
        "rule": lambda r: r.rule_name,
        "period": lambda r: r.period.name if r.period else None,
        "group": lambda r: r.targeted_group.group.name,
        "directionality": lambda r: r.targeted_group.directionality,
        "group_meta": lambda r: r.targeted_group.group.canonical_groups,
        "group_immutability": lambda r: r.targeted_group.group.immutability,
        "resource": lambda r: r.resource.name,
        "resource_meta": lambda r: r.resource.canonical_resource,
        "resource_type": lambda r: r.resource.resource_types,
        **{score: (lambda r, f=field: getattr(r.resource, f)) for score, (field, _) in RESOURCE_DIMENSIONS.items()},
        "rule_polity": lambda r: r.rule_polity.name if r.rule_polity else None,
        "rule_date": lambda r: r.rule_date.year if r.rule_date else None,
        **{score: (lambda r, f=field: getattr(r, f)) for score, (field, _) in RULE_DIMENSIONS.items() if score != "rule_contemporarity"},
        "rule_contemporarity": lambda r: None if r.rule_contemporarity is None else 1 - r.rule_contemporarity,
        **{key: (lambda r, n=name: criterion_value(r.targeted_group.group.criteria, n)) for key, name in CRITERIA.items()},
        "requires_rights_definition": lambda r: r.targeted_group.group.requires_rights_definition,
        "emic_label": lambda r: r.targeted_group.group.emic_label,
    }
    mismatches = Counter()
    for rule in rules:
        for column, read in checks.items():
            if as_text(read(rule)) != as_text(final.at[rule.rule_id, column]):
                mismatches[column] += 1
        if as_text(rule.right.name if rule.right else None) != as_text(granular.at[rule.rule_id, "resource_granular"]):
            mismatches["resource_granular"] += 1
    return mismatches


@lru_cache(maxsize=1)
def read_rules() -> tuple[GreekRule, ...]:
    sources = {
        "extractions": extractions(),
        "dimensions": answers_by_rule("core_v1*_dimensions", "rule_uids"),
        "polity_time": answers_by_rule("rule_polity_time*", "rule_uids"),
        "granular": answers_by_rule("resource_granular", "rule_ids"),
        "group_meta": answers_by_label("group_meta_v3", "group_meta"),
        "resource_meta": answers_by_label("resource_meta_v3", "resource_meta"),
        "resource_type": answers_by_label("resource_type_v1", "resource_type"),
        "group_criteria": group_criteria_by_pair(),
        "authors": read_authors(),
        "right_category": right_categories(),
        "group_meta_consolidated": consolidated_groups(),
    }
    final_ids = pd.read_csv(FINAL_RULES_TSV, sep="\t").rule_id.tolist()
    return tuple(build_rule(rule_id, sources) for rule_id in final_ids)


def main() -> None:
    rules = read_rules()
    con = duckdb.connect(str(DB_PATH))
    create_table(con, "rule", GreekRule)
    insert_rows(con, "rule", rules)
    con.close()
    print(f"rule: {len(rules)} final rules loaded from the raw answers")
    print("mismatches with the final TSVs:", dict(compare_with_final(rules)) or "none")


if __name__ == "__main__":
    main()
