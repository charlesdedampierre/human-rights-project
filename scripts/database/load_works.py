import json
import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from database.load_cultura import AUTHORS_TSV, read_cultura_individuals
from database.load_wikidata_works import read_wikidata_works
from database.schema import create_table, insert_rows
from database.datamodel import Work
from database.dates import date_from_year
from database.polities import polity_named
from classify_source_type import CATEGORIES as SOURCE_TYPES, classify as classify_source_type

ANSWERS = ROOT / "data" / "clean" / "classifications"
WORKS_WIKIDATA_TSV = ROOT / "data" / "clean" / "perseus" / "perseus_works_wikidata.tsv"
DB_PATH = ROOT / "data" / "database" / "human_rights.duckdb"
FACTUALITY_RUN = {"model_name": "google/gemini-2.5-flash", "prompt_id": "classify_factuality_works.py, SYSTEM_PROMPT"}
MYTHOLOGICAL_RUN = {"model_name": None, "prompt_id": None}
POLITY_TIME_RUN = {"model_name": "google/gemini-3-flash-preview", "prompt_id": "prompt_work_polity_time.md"}
WORKS_TSV = "perseus/perseus_works_wikidata.tsv"
AUTHORS = "perseus/perseus_authors_cleaned.tsv"
CURATED_PROVENANCE = {
    "title": {"raw": (f"{WORKS_TSV}: perseus_title",), "rule": "The row of the selected English translation, else the work's first file."},
    "author_name": {"raw": (f"{WORKS_TSV}: perseus_author",), "rule": "Notebook 05's corrections applied: tlg0062 is 'Lucian of Samosata', tlg0061 'Pseudo-Lucian'."},
    "author_impact_date": {"raw": (f"{AUTHORS}: impact_date", f"{AUTHORS}: impact_date_precision"), "rule": "The year read as an integer, with its precision; 'DEPENDS ON THE TEXT' left empty."},
    "author_cliopatria_polity": {"raw": (f"{AUTHORS}: cliopatria_polity",)},
    "period": {"inputs": ("Work.author_impact_date.year",), "rule": "The window of notebook 05 the year falls in."},
    "is_historian": {"raw": (f"{WORKS_TSV}: historian",)},
    "is_scientific": {"raw": (f"{WORKS_TSV}: is_scientific",)},
    "polity_group": {"raw": (f"{WORKS_TSV}: polity_group",)},
    "keep_greek_focus": {"raw": (f"{WORKS_TSV}: keep_greek_focus",)},
    "selected_file_id": {"raw": (f"{WORKS_TSV}: selected_english_translation",), "rule": "The file flagged as the selected English translation."},
    "in_final_dataset": {"raw": ("final/final_dataset_for_criteria.tsv: perseus_id",), "rule": "True when the work is listed there."},
    "source_type": {"inputs": ("Work.author_name", "Work.title"), "raw": (f"{WORKS_TSV}: genre, form_of_creative_work, instance_of",), "rule": "classify_source_type.classify, hand-written rules on author, title and genre."},
    "source_type_description": {"inputs": ("Work.source_type",), "rule": "classify_source_type.CATEGORIES."},
    "creator": {"raw": (f"{AUTHORS}: wikidata_id",), "inputs": ("CulturaIndividual.wikidata_id",), "rule": "The author's qid, looked up in cultura_individual."},
    "wikidata_work": {"raw": (f"{WORKS_TSV}: wikidata_work_id, confidence",), "inputs": ("WikidataWork.qid",), "rule": "The item matched with the highest confidence among the work's files, then the one most files share."},
    "rules_id": {"inputs": ("Rule.perseus_id", "Rule.rule_id"), "rule": "Every rule of the work, in extraction order."},
}
FINAL_DATASET_TSV = ROOT / "data" / "clean" / "final" / "final_dataset_for_criteria.tsv"
FINAL_RULES_TSV = ROOT / "data" / "rules_dataset_april_2026.tsv"
CANONICAL_AUTHOR = {"tlg0062": "Lucian of Samosata", "tlg0061": "Pseudo-Lucian"}
PERIODS = [
    ("Classical (500–360 BCE)", -500, -360),
    ("Late Classical (354–165 BCE)", -354, -165),
    ("Hellenistic & Early Roman (165 BCE – 105 CE)", -165, 105),
    ("High Roman Empire (135–230 CE)", 135, 230),
]


def perseus_works() -> list[tuple[str, str]]:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    rows = con.execute("SELECT DISTINCT perseus_id, author_code FROM perseus ORDER BY perseus_id").fetchall()
    con.close()
    return rows


def author_qid_by_code() -> dict[str, str]:
    authors = pd.read_csv(AUTHORS_TSV, sep="\t")
    return dict(zip(authors.author_code, authors.wikidata_id))


def wikidata_qid_by_work() -> dict[str, str]:
    matches = pd.read_csv(WORKS_WIKIDATA_TSV, sep="\t").dropna(subset=["wikidata_work_id"])
    ranked = (matches.groupby(["perseus_id", "wikidata_work_id"])
                     .agg(best_confidence=("confidence", "max"), n_files=("file_id", "count"))
                     .reset_index()
                     .sort_values(["perseus_id", "best_confidence", "n_files"], ascending=[True, False, False]))
    return ranked.drop_duplicates("perseus_id").set_index("perseus_id").wikidata_work_id.to_dict()


def period_of(year: int | None) -> str | None:
    return next((name for name, start, end in PERIODS if year is not None and start <= year <= end), None)


def curated_fields() -> dict[str, dict]:
    authors = pd.read_csv(AUTHORS_TSV, sep="\t").set_index("author_code")
    files = pd.read_csv(WORKS_WIKIDATA_TSV, sep="\t").sort_values(["perseus_id", "selected_english_translation", "file_id"], ascending=[True, False, True])
    final = pd.read_csv(FINAL_DATASET_TSV, sep="\t")
    fields = {}
    for perseus_id, work_files in files.groupby("perseus_id", sort=False):
        first = work_files.iloc[0]
        author = authors.loc[first.author_code] if first.author_code in authors.index else None
        impact_date = pd.to_numeric(author.impact_date, errors="coerce") if author is not None else None
        year = None if impact_date is None or pd.isna(impact_date) else int(impact_date)
        source_type = classify_source_type(first.replace({float("nan"): None}).fillna(""))
        fields[perseus_id] = {
            "title": first.perseus_title,
            "author_name": CANONICAL_AUTHOR.get(first.author_code, first.perseus_author),
            "author_impact_date": date_from_year(year, None if author is None or pd.isna(author.impact_date_precision) else author.impact_date_precision),
            "author_cliopatria_polity": None if author is None or pd.isna(author.cliopatria_polity) else author.cliopatria_polity,
            "period": period_of(year),
            "is_historian": bool(first.historian),
            "is_scientific": bool(first.is_scientific),
            "polity_group": None if pd.isna(first.polity_group) else first.polity_group,
            "keep_greek_focus": None if pd.isna(first.keep_greek_focus) else bool(first.keep_greek_focus),
            "selected_file_id": first.file_id if first.selected_english_translation == 1 else None,
            "in_final_dataset": perseus_id in set(final.perseus_id),
            "source_type": source_type.split("_", 1)[1] if source_type else None,
            "source_type_description": SOURCE_TYPES.get(source_type),
        }
    return fields


def compare_with_notebook_inputs(works: list[Work]) -> dict[str, int]:
    final = pd.read_csv(FINAL_DATASET_TSV, sep="\t").set_index("perseus_id")
    rules = pd.read_csv(FINAL_RULES_TSV, sep="\t")
    rules["perseus_id"] = rules.rule_id.str.split("::").str[0].str.rsplit(".", n=1).str[0]
    by_work = rules.groupby("perseus_id")[["source_type", "period", "perseus_author"]].first()
    mismatches = {}
    for w in works:
        if w.perseus_id in final.index:
            row = final.loc[w.perseus_id]
            checks = {
                "period": w.period,
                "perseus_author": w.author_name,
                "perseus_title": w.title,
                "year": w.author_impact_date.year if w.author_impact_date else None,
                "file_id": w.selected_file_id,
            }
            for column, value in checks.items():
                if str(value) != str(row[column]):
                    mismatches[column] = mismatches.get(column, 0) + 1
        if w.perseus_id in by_work.index and w.source_type != by_work.at[w.perseus_id, "source_type"]:
            mismatches["source_type"] = mismatches.get("source_type", 0) + 1
    return mismatches


def rules_by_work() -> dict[str, list[str]]:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    rows = con.execute("""
        SELECT perseus_id, list(rule_id ORDER BY file_id, CAST(split_part(rule_id, '::', 2) AS INTEGER))
        FROM rule
        GROUP BY perseus_id
    """).fetchall()
    con.close()
    return dict(rows)


def provenance(raw: str, run: dict, reasoning: str | None, rule: str | None = None) -> dict:
    return {"raw": (raw,), "rule": rule, "ai_answer": {**run, "reasoning": reasoning}}


def work_answers() -> dict[str, dict]:
    answers: dict[str, dict] = {}
    for perseus_id, a in json.loads((ANSWERS / "factuality_works_mapping.json").read_text()).items():
        work = answers.setdefault(perseus_id, {"field_provenance": {}})
        work["factuality"] = a["factuality"]
        work["field_provenance"]["factuality"] = provenance(f"classifications/factuality_works_mapping.json: {perseus_id}.factuality", FACTUALITY_RUN, a["reason"])
    for perseus_id, a in json.loads((ANSWERS / "mythological_mapping.json").read_text()).items():
        work = answers.setdefault(perseus_id, {"field_provenance": {}})
        work["is_mythological"] = a["is_mythological"]
        work["field_provenance"]["is_mythological"] = provenance(f"classifications/mythological_mapping.json: {perseus_id}.is_mythological", MYTHOLOGICAL_RUN, a["reason"])
    for file_id, a in json.loads((ANSWERS / "works_polity_time_mapping_v2.json").read_text()).items():
        where = f"classifications/works_polity_time_mapping_v2.json: {file_id}"
        time_reasoning = a["mentioned_time_reasoning"]
        work = answers.setdefault(file_id.rsplit(".", 1)[0], {"field_provenance": {}})
        work["polity_mentioned"] = {
            "file_id": file_id,
            "polities": [polity_named(p.strip(), {"raw": (f"{where}.mentioned_polities_in_work",), "rule": "Split on ';'."}) for p in (a["mentioned_polities_in_work"] or "").split(";") if p.strip()],
            "time_reference": a["mentioned_time_reference"],
            "time_start": date_from_year(int(a["mentioned_time_start_in_work"])),
            "time_end": date_from_year(int(a["mentioned_time_end_in_work"])),
            "field_provenance": {
                "polities": provenance(f"{where}.mentioned_polities_in_work", POLITY_TIME_RUN, a["mentioned_polity_reasoning"], "Split on ';'."),
                "time_reference": provenance(f"{where}.mentioned_time_reference", POLITY_TIME_RUN, time_reasoning),
                "time_start": provenance(f"{where}.mentioned_time_start_in_work", POLITY_TIME_RUN, time_reasoning, "Read as an integer."),
                "time_end": provenance(f"{where}.mentioned_time_end_in_work", POLITY_TIME_RUN, time_reasoning, "Read as an integer."),
            },
        }
    return answers


def main() -> None:
    individuals = {i.wikidata_id: i for i in read_cultura_individuals()}
    wikidata_works = {w.qid: w for w in read_wikidata_works()}
    author_qids = author_qid_by_code()
    work_qids = wikidata_qid_by_work()
    answers = work_answers()
    rules = rules_by_work()
    curated = curated_fields()

    works = []
    for perseus_id, author_code in perseus_works():
        work_answer = dict(answers.get(perseus_id, {}))
        field_provenance = {**CURATED_PROVENANCE, **work_answer.pop("field_provenance", {})}
        works.append(Work(
            perseus_id=perseus_id,
            **curated.get(perseus_id, {}),
            creator=individuals.get(author_qids.get(author_code)),
            wikidata_work=wikidata_works.get(work_qids.get(perseus_id)),
            rules_id=rules.get(perseus_id, ()),
            **work_answer,
            field_provenance=field_provenance,
        ))

    con = duckdb.connect(str(DB_PATH))
    create_table(con, "work", Work)
    insert_rows(con, "work", works)
    con.close()

    orphan_answers = sorted(set(answers) - {w.perseus_id for w in works})
    creator_in_p50 = sum(1 for w in works if w.creator and w.wikidata_work and w.creator.wikidata_id in w.wikidata_work.authors)
    both = sum(1 for w in works if w.creator and w.wikidata_work and w.wikidata_work.authors)
    print(f"work: {len(works)} works | creator {sum(w.creator is not None for w in works)} | wikidata_work {sum(w.wikidata_work is not None for w in works)} | with rules {sum(bool(w.rules_id) for w in works)}, {sum(len(w.rules_id) for w in works)} rules")
    print(f"answers: factuality {sum(w.factuality is not None for w in works)}, is_mythological {sum(w.is_mythological is not None for w in works)}, polity/time {sum(w.polity_mentioned is not None for w in works)} | answers for a work not in perseus: {orphan_answers}")
    print(f"creator is among the Wikidata item's P50 authors: {creator_in_p50} of {both}")
    print(f"curated: in_final_dataset {sum(w.in_final_dataset for w in works)}, selected_file_id {sum(w.selected_file_id is not None for w in works)}, period {sum(w.period is not None for w in works)}, source_type {sum(w.source_type is not None for w in works)}")
    print("mismatches with the notebook inputs:", compare_with_notebook_inputs(works) or "none")


if __name__ == "__main__":
    main()
