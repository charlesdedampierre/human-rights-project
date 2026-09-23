import json
import sys
from collections import Counter
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from database.schema import create_table, insert_rows
from datamodel import Rule

ANSWERS = ROOT / "data" / "clean" / "classifications"
FINAL_RULES_TSV = ROOT / "data" / "rules_dataset_april_2026.tsv"
FINAL_WITH_CRITERIA_TSV = ROOT / "data" / "clean" / "final" / "rules_with_criteria.tsv"
FINAL_GRANULAR_TSV = ROOT / "data" / "clean" / "final" / "rule_resource_granular.tsv"
FINAL_TEXT_CRITERIA_TSV = ROOT / "data" / "clean" / "final" / "rule_criterion_vectors.tsv"
DB_PATH = ROOT / "data" / "database" / "human_rights.duckdb"

EXTRACTION_RUNS = ["core_v1", "core_v1_random100", "core_v1_random20"]
DIMENSIONS = {
    "resource_materiality": "materiality_reasoning",
    "resource_generality": "generality_reasoning",
    "resource_persistence": "persistence_reasoning",
    "group_immutability": "immutability_reasoning",
    "rule_contemporarity": "contemporarity_reasoning",
    "opinion_vs_fact": "opinion_vs_fact_reasoning",
    "tautology": "tautology_reasoning",
}
TEXT_CRITERIA = ["c_sex", "c_age", "c_ownership_status", "c_ancestry", "c_residence", "c_wealth", "c_occupation"]
GROUP_CRITERIA = ["c_sex", "c_age", "c_ownership_status", "c_ancestry", "c_residence", "c_wealth", "c_kinship_role", "c_occupation", "requires_rights_definition"]


def batches(folder_pattern: str) -> list[dict]:
    return [json.loads(p.read_text()) for p in sorted(ANSWERS.glob(f"{folder_pattern}/_batch_*.json"))]


def answers_by_rule(folder_pattern: str, id_key: str) -> dict[str, dict]:
    return {rule_id: answer for batch in batches(folder_pattern) if id_key in batch for rule_id, answer in zip(batch[id_key], batch["scores"])}


def answers_by_label(folder_pattern: str, answer_key: str) -> dict[str, object]:
    by_label = {}
    for batch in batches(folder_pattern):
        labels = {item["i"]: item["value"] for item in batch["items"]}
        for answer in batch.get("parsed") or []:
            by_label[labels[answer["i"]]] = answer[answer_key]
    return by_label


def group_criteria_by_pair() -> dict[tuple[str, str], dict]:
    return {tuple(pair): answer for batch in batches("group_criteria") for pair, answer in zip(batch["pair_keys"], batch["scores"])}


def extractions() -> dict[str, dict]:
    rules = {}
    for run in EXTRACTION_RUNS:
        for path in sorted((ANSWERS / run).glob("tlg*.json")):
            answer = json.loads(path.read_text())
            for index, rule in enumerate(answer["extracted_rules"]):
                rules[f"{answer['_file_id']}::{index}"] = {**rule, "_file_id": answer["_file_id"], "_model": answer["_model"], "_prompt": answer["_prompt"]}
    return rules


def criterion(value, reasoning: str | None) -> dict:
    reading = {"value": value.get("value"), "evidence": value.get("evidence")} if isinstance(value, dict) else {"value": value}
    return {"value": reading, "reasoning": reasoning}


def build_rule(rule_id: str, extraction: dict, answers: dict) -> Rule:
    dimensions = answers["dimensions"].get(rule_id, {})
    polity_time = answers["polity_time"].get(rule_id, {})
    granular = answers["granular"].get(rule_id)
    text_criteria = answers["text_criteria"].get(rule_id)
    resource_meta = answers["resource_meta"].get(extraction["resource"])
    polity = polity_time.get("rule_polity")
    group_criteria = answers["group_criteria"].get((extraction["group"], polity))
    fields = {
        "rule_id": rule_id,
        "file_id": extraction["_file_id"],
        "extraction_model": extraction["_model"],
        "extraction_prompt": extraction["_prompt"],
        "rule": {"value": extraction["rule"], "reasoning": extraction.get("reasoning")},
        "criteria": extraction.get("criteria") or (),
        "group": extraction["group"],
        "resource": extraction["resource"],
        "directionality": extraction["directionality"],
        "verbatim": extraction.get("verbatim") or (),
        "contemporary": extraction.get("contemporary"),
        "factuality": extraction.get("factuality"),
        "confidence": extraction.get("confidence"),
        "group_meta": answers["group_meta"].get(extraction["group"]) or (),
        "resource_meta": resource_meta,
        "resource_type": answers["resource_type"].get(resource_meta) or (),
    }
    if granular:
        fields["right"] = {"value": {"name": granular.get("right"), "parent_meta": granular.get("parent_meta"), "is_new": granular.get("is_new")}, "reasoning": granular.get("reasoning")}
    if polity_time:
        fields["rule_polity"] = {"value": polity, "reasoning": polity_time.get("rule_polity_reasoning")}
        fields["rule_date"] = {"value": polity_time.get("rule_date"), "reasoning": polity_time.get("rule_time_reasoning")}
    for score, reasoning in DIMENSIONS.items():
        if score in dimensions:
            fields[score] = {"value": dimensions[score], "reasoning": dimensions.get(reasoning)}
    if text_criteria:
        for name in TEXT_CRITERIA:
            if name in text_criteria:
                fields[name] = criterion(text_criteria[name], text_criteria.get("criterion_reasoning"))
        fields["emic_label_in_text"] = {"value": text_criteria.get("emic_label_in_text"), "reasoning": text_criteria.get("criterion_reasoning")}
    if group_criteria:
        for name in GROUP_CRITERIA:
            fields[f"group_{name}"] = {"value": None if group_criteria.get(name) is None else str(group_criteria[name]), "reasoning": group_criteria.get("criterion_reasoning")}
        fields["group_emic_label"] = {"value": group_criteria.get("emic_label"), "reasoning": group_criteria.get("criterion_reasoning")}
    return Rule(**fields)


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


def compare_with_final(rules: list[Rule]) -> Counter:
    final = pd.read_csv(FINAL_WITH_CRITERIA_TSV, sep="\t").set_index("rule_id")
    granular = pd.read_csv(FINAL_GRANULAR_TSV, sep="\t").set_index("rule_id")
    text_criteria = pd.read_csv(FINAL_TEXT_CRITERIA_TSV, sep="\t").set_index("rule_id")
    value = lambda answer: getattr(answer, "value", None) if answer is not None else None
    checks = {
        "group_meta": lambda r: r.group_meta,
        "resource_meta": lambda r: r.resource_meta,
        "resource_type": lambda r: r.resource_type,
        "rule_polity": lambda r: value(r.rule_polity),
        "rule_date": lambda r: value(r.rule_date),
        **{score: (lambda r, s=score: value(getattr(r, s))) for score in DIMENSIONS if score != "rule_contemporarity"},
        "rule_contemporarity": lambda r: None if value(r.rule_contemporarity) is None else 1 - value(r.rule_contemporarity),
        **{name: (lambda r, n=name: value(getattr(r, f"group_{n}"))) for name in GROUP_CRITERIA},
        "emic_label": lambda r: value(r.group_emic_label),
    }
    mismatches = Counter()
    for rule in rules:
        for column, read in checks.items():
            if as_text(read(rule)) != as_text(final.at[rule.rule_id, column]):
                mismatches[column] += 1
        if rule.right is not None and as_text(rule.right.value.name) != as_text(granular.at[rule.rule_id, "resource_granular"]):
            mismatches["resource_granular"] += 1
        for name in TEXT_CRITERIA:
            reading = value(getattr(rule, name))
            if as_text(reading.value if reading else None) != as_text(text_criteria.at[rule.rule_id, name]):
                mismatches[f"text_{name}"] += 1
    return mismatches


def main() -> None:
    final_ids = pd.read_csv(FINAL_RULES_TSV, sep="\t").rule_id.tolist()
    all_extractions = extractions()
    answers = {
        "dimensions": answers_by_rule("core_v1*_dimensions", "rule_uids"),
        "polity_time": answers_by_rule("rule_polity_time*", "rule_uids"),
        "granular": answers_by_rule("resource_granular", "rule_ids"),
        "text_criteria": answers_by_rule("rule_criteria_text", "rule_ids"),
        "group_meta": answers_by_label("group_meta_v3", "group_meta"),
        "resource_meta": answers_by_label("resource_meta_v3", "resource_meta"),
        "resource_type": answers_by_label("resource_type_v1", "resource_type"),
        "group_criteria": group_criteria_by_pair(),
    }
    rules = [build_rule(rule_id, all_extractions[rule_id], answers) for rule_id in final_ids]

    con = duckdb.connect(str(DB_PATH))
    create_table(con, "rule", Rule)
    insert_rows(con, "rule", rules)
    con.close()

    print(f"rule: {len(rules)} final rules loaded from the raw answers")
    filled = Counter(name for rule in rules for name, v in rule if v not in (None, ()))
    print("filled:", {name: filled[name] for name in Rule.model_fields if filled[name] < len(rules)})
    print("mismatches with the final TSVs:", dict(compare_with_final(rules)) or "none")


if __name__ == "__main__":
    main()
