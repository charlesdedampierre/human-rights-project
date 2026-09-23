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
from datamodel import Work

ANSWERS = ROOT / "data" / "clean" / "classifications"
WORKS_WIKIDATA_TSV = ROOT / "data" / "clean" / "perseus" / "perseus_works_wikidata.tsv"
DB_PATH = ROOT / "data" / "database" / "human_rights.duckdb"
FACTUALITY_RUN = {"model": "google/gemini-2.5-flash", "prompt": "classify_factuality_works.py, SYSTEM_PROMPT"}
MYTHOLOGICAL_RUN = {"model": None, "prompt": None}
POLITY_TIME_RUN = {"model": "google/gemini-3-flash-preview", "prompt": "prompt_work_polity_time.md"}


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


def rules_by_work() -> dict[str, list[str]]:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    rows = con.execute("""
        SELECT perseus_id, list(rule_id ORDER BY file_id, CAST(split_part(rule_id, '::', 2) AS INTEGER))
        FROM rule
        GROUP BY perseus_id
    """).fetchall()
    con.close()
    return dict(rows)


def answer(value, reasoning: str | None, run: dict) -> dict:
    return {"value": value, "reasoning": reasoning, **run}


def work_answers() -> dict[str, dict]:
    answers: dict[str, dict] = {}
    for perseus_id, a in json.loads((ANSWERS / "factuality_works_mapping.json").read_text()).items():
        answers.setdefault(perseus_id, {})["factuality"] = answer(a["factuality"], a["reason"], FACTUALITY_RUN)
    for perseus_id, a in json.loads((ANSWERS / "mythological_mapping.json").read_text()).items():
        answers.setdefault(perseus_id, {})["is_mythological"] = answer(a["is_mythological"], a["reason"], MYTHOLOGICAL_RUN)
    for file_id, a in json.loads((ANSWERS / "works_polity_time_mapping_v2.json").read_text()).items():
        time_reasoning = a["mentioned_time_reasoning"]
        answers.setdefault(file_id.rsplit(".", 1)[0], {}).update(
            file_id=file_id,
            mentioned_polities=answer(a["mentioned_polities_in_work"], a["mentioned_polity_reasoning"], POLITY_TIME_RUN),
            mentioned_time_reference=answer(a["mentioned_time_reference"], time_reasoning, POLITY_TIME_RUN),
            mentioned_time_start=answer(a["mentioned_time_start_in_work"], time_reasoning, POLITY_TIME_RUN),
            mentioned_time_end=answer(a["mentioned_time_end_in_work"], time_reasoning, POLITY_TIME_RUN),
        )
    return answers


def main() -> None:
    individuals = {i.wikidata_id: i for i in read_cultura_individuals()}
    wikidata_works = {w.qid: w for w in read_wikidata_works()}
    author_qids = author_qid_by_code()
    work_qids = wikidata_qid_by_work()
    answers = work_answers()
    rules = rules_by_work()

    works = [
        Work(
            perseus_id=perseus_id,
            creator=individuals.get(author_qids.get(author_code)),
            wikidata_work=wikidata_works.get(work_qids.get(perseus_id)),
            rules_id=rules.get(perseus_id, ()),
            **answers.get(perseus_id, {}),
        )
        for perseus_id, author_code in perseus_works()
    ]

    con = duckdb.connect(str(DB_PATH))
    create_table(con, "work", Work)
    insert_rows(con, "work", works)
    con.close()

    orphan_answers = sorted(set(answers) - {w.perseus_id for w in works})
    creator_in_p50 = sum(1 for w in works if w.creator and w.wikidata_work and w.creator.wikidata_id in w.wikidata_work.authors)
    both = sum(1 for w in works if w.creator and w.wikidata_work and w.wikidata_work.authors)
    print(f"work: {len(works)} works | creator {sum(w.creator is not None for w in works)} | wikidata_work {sum(w.wikidata_work is not None for w in works)} | with rules {sum(bool(w.rules_id) for w in works)}, {sum(len(w.rules_id) for w in works)} rules")
    print(f"answers: factuality {sum(w.factuality is not None for w in works)}, is_mythological {sum(w.is_mythological is not None for w in works)}, polity/time {sum(w.mentioned_polities is not None for w in works)} | answers for a work not in perseus: {orphan_answers}")
    print(f"creator is among the Wikidata item's P50 authors: {creator_in_p50} of {both}")


if __name__ == "__main__":
    main()
