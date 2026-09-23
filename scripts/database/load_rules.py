import json
import sys
from collections import Counter
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from database.schema import create_table, insert_rows
from database.datamodel import Rule
from database.definitions import RIGHTS_CATEGORIES

ANSWERS = ROOT / "data" / "clean" / "classifications"
FINAL_RULES_TSV = ROOT / "data" / "rules_dataset_april_2026.tsv"
FINAL_WITH_CRITERIA_TSV = ROOT / "data" / "clean" / "final" / "rules_with_criteria.tsv"
FINAL_GRANULAR_TSV = ROOT / "data" / "clean" / "final" / "rule_resource_granular.tsv"
DB_PATH = ROOT / "data" / "database" / "human_rights.duckdb"

CATEGORY_OF_RIGHT = {right: category for category, rights in RIGHTS_CATEGORIES.items() for right in rights}
EXTRACTION_RUNS = ["core_v1", "core_v1_random100", "core_v1_random20"]
EXTRACTION_FIELDS = {
    "rule": "rule_name",
    "criteria": "criteria",
    "verbatim": "verbatim",
    "contemporary": "verbatim_contemporary",
    "factuality": "verbatim_factuality",
    "confidence": "rule_confidence",
}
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
FINAL_TEXT_CRITERIA_TSV = ROOT / "data" / "clean" / "final" / "rule_criterion_vectors.tsv"


def run_log(folder: Path) -> dict:
    log = json.loads((folder / "_run_log.json").read_text())
    return {"model": log["model"], "prompt": log["prompt"]}


def answer(value, reasoning: str | None, run: dict) -> dict:
    return {"value": value, "reasoning": reasoning, **run}


def answers_by_rule(folder_pattern: str, id_key: str) -> dict[str, tuple[dict, dict]]:
    found = {}
    for folder in sorted(ANSWERS.glob(folder_pattern)):
        run = run_log(folder)
        for path in sorted(folder.glob("_batch_*.json")):
            batch = json.loads(path.read_text())
            for rule_id, scores in zip(batch.get(id_key, []), batch["scores"]):
                found[rule_id] = (scores, run)
    return found


def answers_by_label(folder: str, answer_key: str) -> dict[str, dict]:
    run = run_log(ANSWERS / folder)
    found = {}
    for path in sorted((ANSWERS / folder).glob("_batch_*.json")):
        batch = json.loads(path.read_text())
        labels = {item["i"]: item["value"] for item in batch["items"]}
        for parsed in batch.get("parsed") or []:
            found[labels[parsed["i"]]] = answer(parsed[answer_key], None, run)
    return found


def group_criteria_by_pair() -> dict[tuple[str, str], tuple[dict, dict]]:
    run = run_log(ANSWERS / "group_criteria")
    found = {}
    for path in sorted((ANSWERS / "group_criteria").glob("_batch_*.json")):
        batch = json.loads(path.read_text())
        for pair, scores in zip(batch["pair_keys"], batch["scores"]):
            found[tuple(pair)] = (scores, run)
    return found


def extractions() -> dict[str, tuple[dict, str, dict]]:
    found = {}
    for name in EXTRACTION_RUNS:
        run = run_log(ANSWERS / name)
        for path in sorted((ANSWERS / name).glob("tlg*.json")):
            extraction = json.loads(path.read_text())
            for index, rule in enumerate(extraction["extracted_rules"]):
                found[f"{extraction['_file_id']}::{index}"] = (rule, extraction["_file_id"], run)
    return found


def build_rule(rule_id: str, sources: dict) -> Rule:
    extracted, file_id, extraction_run = sources["extractions"][rule_id]
    fields = {
        "rule_id": rule_id,
        "perseus_id": file_id.rsplit(".", 1)[0],
        "file_id": file_id,
        **{field: answer(extracted.get(key), extracted.get("reasoning"), extraction_run) for key, field in EXTRACTION_FIELDS.items()},
    }
    group = {
        "name": answer(extracted["group"], extracted.get("reasoning"), extraction_run),
        "canonical_groups": sources["group_meta"].get(extracted["group"]),
    }
    directionality = answer(extracted["directionality"], extracted.get("reasoning"), extraction_run)
    resource = {"name": answer(extracted["resource"], extracted.get("reasoning"), extraction_run)}
    canonical_resource = sources["resource_meta"].get(extracted["resource"])
    if canonical_resource:
        resource["canonical_resource"] = canonical_resource
        resource["resource_types"] = sources["resource_type"].get(canonical_resource["value"])

    if rule_id in sources["granular"]:
        granular, run = sources["granular"][rule_id]
        fields["right"] = {
            "name": answer(granular.get("right"), granular.get("reasoning"), run),
            "canonical_resource": answer(granular.get("parent_meta"), granular.get("reasoning"), run),
            "is_new_right": answer(granular.get("is_new"), granular.get("reasoning"), run),
            "category": CATEGORY_OF_RIGHT.get(granular.get("right")),
        }

    polity = None
    if rule_id in sources["polity_time"]:
        polity_time, run = sources["polity_time"][rule_id]
        polity = polity_time.get("rule_polity")
        fields["rule_polity"] = answer(polity, polity_time.get("rule_polity_reasoning"), run)
        fields["rule_date"] = answer(polity_time.get("rule_date"), polity_time.get("rule_time_reasoning"), run)

    if rule_id in sources["dimensions"]:
        dimensions, run = sources["dimensions"][rule_id]
        for score, (field, reasoning) in RULE_DIMENSIONS.items():
            fields[field] = answer(dimensions.get(score), dimensions.get(reasoning), run)
        group["immutability"] = answer(dimensions.get("group_immutability"), dimensions.get("immutability_reasoning"), run)
        for score, (field, reasoning) in RESOURCE_DIMENSIONS.items():
            resource[field] = answer(dimensions.get(score), dimensions.get(reasoning), run)

    group["polity"] = polity
    if (extracted["group"], polity) in sources["group_criteria"]:
        criteria, run = sources["group_criteria"][(extracted["group"], polity)]
        reasoning = criteria.get("criterion_reasoning")
        group["criteria"] = [{"name": name, **answer(criteria.get(key), reasoning, run)} for key, name in CRITERIA.items() if key in criteria]
        group["requires_rights_definition"] = answer(criteria.get("requires_rights_definition"), reasoning, run)
        group["emic_label"] = answer(criteria.get("emic_label"), reasoning, run)

    targeted_group = {"group": group, "directionality": directionality}
    if rule_id in sources["text_criteria"]:
        criteria, run = sources["text_criteria"][rule_id]
        reasoning = criteria.get("criterion_reasoning")
        targeted_group["criteria_from_text"] = [{"name": name, **answer(text_value(criteria.get(key)), reasoning, run)} for key, name in CRITERIA.items() if key in criteria]
        targeted_group["emic_label_in_text"] = answer(criteria.get("emic_label_in_text"), reasoning, run)
    return Rule(**fields, targeted_group=targeted_group, resource=resource)


def text_value(reading) -> str | None:
    return reading.get("value") if isinstance(reading, dict) else reading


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


def compare_with_final(rules: list[Rule]) -> Counter:
    final = pd.read_csv(FINAL_WITH_CRITERIA_TSV, sep="\t").set_index("rule_id")
    granular = pd.read_csv(FINAL_GRANULAR_TSV, sep="\t").set_index("rule_id")
    text_criteria = pd.read_csv(FINAL_TEXT_CRITERIA_TSV, sep="\t").set_index("rule_id")
    value = lambda ai: ai.value if ai is not None else None
    checks = {
        "rule": lambda r: value(r.rule_name),
        "group": lambda r: value(r.targeted_group.group.name),
        "directionality": lambda r: value(r.targeted_group.directionality),
        "group_meta": lambda r: value(r.targeted_group.group.canonical_groups),
        "group_immutability": lambda r: value(r.targeted_group.group.immutability),
        "resource": lambda r: value(r.resource.name),
        "resource_meta": lambda r: value(r.resource.canonical_resource),
        "resource_type": lambda r: value(r.resource.resource_types),
        **{score: (lambda r, f=field: value(getattr(r.resource, f))) for score, (field, _) in RESOURCE_DIMENSIONS.items()},
        "rule_polity": lambda r: value(r.rule_polity),
        "rule_date": lambda r: value(r.rule_date),
        **{score: (lambda r, f=field: value(getattr(r, f))) for score, (field, _) in RULE_DIMENSIONS.items() if score != "rule_contemporarity"},
        "rule_contemporarity": lambda r: None if value(r.rule_contemporarity) is None else 1 - value(r.rule_contemporarity),
        **{key: (lambda r, n=name: criterion_value(r.targeted_group.group.criteria, n)) for key, name in CRITERIA.items()},
        "requires_rights_definition": lambda r: value(r.targeted_group.group.requires_rights_definition),
        "emic_label": lambda r: value(r.targeted_group.group.emic_label),
    }
    mismatches = Counter()
    for rule in rules:
        for column, read in checks.items():
            if as_text(read(rule)) != as_text(final.at[rule.rule_id, column]):
                mismatches[column] += 1
        if as_text(value(rule.right.name if rule.right else None)) != as_text(granular.at[rule.rule_id, "resource_granular"]):
            mismatches["resource_granular"] += 1
        for key, name in CRITERIA.items():
            if key in text_criteria.columns and as_text(criterion_value(rule.targeted_group.criteria_from_text, name)) != as_text(text_criteria.at[rule.rule_id, key]):
                mismatches[f"text_{key}"] += 1
    return mismatches


def read_rules() -> list[Rule]:
    sources = {
        "extractions": extractions(),
        "dimensions": answers_by_rule("core_v1*_dimensions", "rule_uids"),
        "polity_time": answers_by_rule("rule_polity_time*", "rule_uids"),
        "granular": answers_by_rule("resource_granular", "rule_ids"),
        "text_criteria": answers_by_rule("rule_criteria_text", "rule_ids"),
        "group_meta": answers_by_label("group_meta_v3", "group_meta"),
        "resource_meta": answers_by_label("resource_meta_v3", "resource_meta"),
        "resource_type": answers_by_label("resource_type_v1", "resource_type"),
        "group_criteria": group_criteria_by_pair(),
    }
    final_ids = pd.read_csv(FINAL_RULES_TSV, sep="\t").rule_id.tolist()
    return [build_rule(rule_id, sources) for rule_id in final_ids]


def main() -> None:
    rules = read_rules()
    con = duckdb.connect(str(DB_PATH))
    create_table(con, "rule", Rule)
    insert_rows(con, "rule", rules)
    con.close()
    print(f"rule: {len(rules)} final rules loaded from the raw answers")
    print("mismatches with the final TSVs:", dict(compare_with_final(rules)) or "none")


if __name__ == "__main__":
    main()
