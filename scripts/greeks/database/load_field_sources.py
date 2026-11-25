import re
import sys
from pathlib import Path

import duckdb
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "greeks")]

from database.datamodel import GreekFieldSource as FieldSource
from database.datamodel_raw import CulturaIndividual, Perseus, WikidataWork
from database.load_reference_tables import read_criteria, read_groups, read_periods, read_rights
from database.load_rules import read_rules
from database.load_works import read_works
from shared.schema import create_table, insert_rows

DB_PATH = ROOT / "data" / "greeks" / "database" / "human_rights.duckdb"
EXPORT_TSV = ROOT / "docs" / "greeks" / "field_sources.tsv"
STEPS = {1: "Perseus", 2: "Wikidata", 3: "Project curation", 4: "AI", 5: "Hand-written definitions"}
CURATION_FILES = ("perseus/perseus_works_wikidata.tsv", "perseus/perseus_authors_cleaned.tsv", "final/final_dataset_for_criteria.tsv")
PUBLIC_DOMAIN_FIELDS = {"text_source", "public_domain_label", "public_domain_urls", "public_domain_reason"}
CULTURA_PROJECT_FIELDS = {"perseus_author_code", "perseus_name", "impact_date", "impact_date_precision", "cliopatria_polity", "is_historian"}
NESTED_TABLES = {"creator": "cultura_individual", "wikidata_work": "wikidata_work", "rules": "rule"}


def generalise(raw: str) -> str:
    raw = re.sub(r"\[\d+\]", "[]", raw)
    raw = re.sub(r"_batch_\d+", "_batch_*", raw)
    raw = re.sub(r"(core_v1|rule_polity_time)[a-z0-9_]*/", r"\1*/", raw)
    raw = re.sub(r"tlg\d+\.tlg\d+[a-z]?\.[\w.-]+?\.json", "<file_id>.json", raw)
    return re.sub(r": tlg\d+\.tlg\d+[a-z]?(\.[\w-]+)?\.", ": <id>.", raw)


def step_of(origins: set[str], ai: bool, inputs: set[str], steps_so_far: dict[str, int]) -> int:
    steps = [4] if ai else []
    for origin in origins:
        if origin.startswith(("canonical-greekLit", "perseus/public_domain")):
            steps.append(1)
        elif origin.startswith("wikidata/"):
            steps.append(2)
        elif origin.startswith("database/definitions.py"):
            steps.append(5)
        elif origin.startswith(CURATION_FILES):
            steps.append(3)
        elif origin.startswith("cultura"):
            steps.append(2)
        elif origin.startswith("classifications/"):
            steps.append(4)
    for field in inputs:
        nested = [step for name, step in steps_so_far.items() if name == field or name.startswith(field + ".") or name.startswith(field + "[]")]
        steps += nested or ([4] if field.startswith("Rule.") else [])
    return max(steps) if steps else 3


def collect(model: BaseModel, prefix: str, found: dict) -> None:
    provenance = getattr(model, "field_provenance", {}) or {}
    for name in type(model).model_fields:
        if name == "field_provenance":
            continue
        path = f"{prefix}{name}"
        entry = found.setdefault(path, {"origins": set(), "inputs": set(), "rules": set(), "models": set(), "prompts": set(), "ai": False, "type": type(model), "name": name})
        source = provenance.get(name)
        if source is not None:
            entry["origins"] |= {generalise(r) for r in source.raw}
            entry["inputs"] |= set(source.inputs)
            if source.rule:
                entry["rules"].add(source.rule)
            if source.ai_answer is not None:
                entry["ai"] = True
                entry["models"] |= {source.ai_answer.model_name} - {None}
                entry["prompts"] |= {source.ai_answer.prompt_id} - {None}
        if name in NESTED_TABLES and prefix == "":
            continue
        value = getattr(model, name)
        for item in (value if isinstance(value, tuple) else [value]):
            if isinstance(item, BaseModel):
                collect(item, f"{path}[]." if isinstance(value, tuple) else f"{path}.", found)


def from_provenance(table: str, rows: list[BaseModel], steps_so_far: dict[str, int]) -> list[FieldSource]:
    found: dict[str, dict] = {}
    for row in rows:
        collect(row, "", found)
    sources = []
    for path, e in found.items():
        if path.split(".")[0].split("[")[0] in NESTED_TABLES and "." not in path and "[" not in path:
            nested = NESTED_TABLES[path]
            sources.append(FieldSource(step=steps_so_far.get(f"{nested}.*", 3), source=f"The {nested} table", table_name=table, field=path, method="read", origin=tuple(sorted(e["origins"])), inputs=tuple(sorted(e["inputs"])), rule="; ".join(sorted(e["rules"])) or None, description=e["type"].model_fields[e["name"]].description))
            continue
        if not (e["origins"] or e["inputs"] or e["ai"]):
            continue
        method = "AI" if e["ai"] else ("computed" if e["rules"] or e["inputs"] else "read")
        step = step_of(e["origins"], e["ai"], e["inputs"], steps_so_far)
        source = "Gemini classifier" if e["ai"] and e["models"] else ("Language model, unrecorded" if e["ai"] else STEPS[step])
        sources.append(FieldSource(
            step=step, source=source, table_name=table, field=path, method=method,
            origin=tuple(sorted(e["origins"])), inputs=tuple(sorted(e["inputs"])), rule="; ".join(sorted(e["rules"])) or None,
            model_names=tuple(sorted(e["models"])), prompt_ids=tuple(sorted(e["prompts"])),
            description=e["type"].model_fields[e["name"]].description,
        ))
    return sources


def raw_table(table: str, model: type[BaseModel], source_of) -> list[FieldSource]:
    return [
        FieldSource(table_name=table, field=name, method="read", description=field.description, **source_of(name))
        for name, field in model.model_fields.items()
    ]


def perseus_source(name: str) -> dict:
    if name in PUBLIC_DOMAIN_FIELDS:
        return {"step": 1, "source": "Wikisource and Project Gutenberg", "origin": ("perseus/public_domain_translations.tsv",)}
    return {"step": 1, "source": "Perseus canonical-greekLit", "origin": ("canonical-greekLit/data: __cts__.xml and TEI files",)}


def cultura_source(name: str) -> dict:
    if name in CULTURA_PROJECT_FIELDS:
        return {"step": 3, "source": "Project curation", "origin": ("perseus/perseus_authors_cleaned.tsv", "perseus/perseus_works_wikidata.tsv")}
    return {"step": 2, "source": "Cultura (Wikidata, Cliopatria)", "origin": ("cultura/cultura_database/data/humans_clean.duckdb",)}


def wikidata_source(name: str) -> dict:
    return {"step": 2, "source": "Wikidata", "origin": ("wikidata/wikidata_works.json, from the Wikidata SPARQL endpoint",)}


def main() -> None:
    sources = raw_table("perseus", Perseus, perseus_source) + raw_table("cultura_individual", CulturaIndividual, cultura_source) + raw_table("wikidata_work", WikidataWork, wikidata_source)
    steps = {f"{s.table_name}.*": s.step for s in sources}
    steps |= {f"{type_name}.{s.field}": s.step for s in sources for type_name in ["CulturaIndividual"] if s.table_name == "cultura_individual"}
    steps |= {"CulturaIndividual.*": 2, "WikidataWork.*": 2}

    rules = read_rules()
    rule_sources = from_provenance("rule", rules, steps)
    steps |= {f"Rule.{s.field}": s.step for s in rule_sources} | {"rule.*": 4}

    works = read_works(rules)
    sources += rule_sources + from_provenance("work", works, steps)
    sources += from_provenance("criterion", read_criteria(rules), steps) + from_provenance("group", read_groups(rules), steps) + from_provenance("right", read_rights(rules), steps) + from_provenance("polity", read_periods(), steps)

    con = duckdb.connect(str(DB_PATH))
    create_table(con, "field_source", FieldSource)
    insert_rows(con, "field_source", sources)
    con.execute(f"COPY (SELECT step, source, table_name, field, method, array_to_string(origin, ' | ') AS origin, array_to_string(inputs, ' | ') AS inputs, rule, array_to_string(model_names, ' | ') AS model_names, array_to_string(prompt_ids, ' | ') AS prompt_ids FROM field_source ORDER BY step, table_name, field) TO '{EXPORT_TSV}' (DELIMITER '\t', HEADER)")
    counts = con.execute("SELECT step, count(*) FROM field_source GROUP BY step ORDER BY step").fetchall()
    con.close()
    print("field_source:", {f"{step} {STEPS[step]}": n for step, n in counts}, f"-> {EXPORT_TSV.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
