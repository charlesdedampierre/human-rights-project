"""Code each raw group label of the political status rules on the 26 criteria of the doc's criteria table, with its
immutability (1-5) and the features no criterion covers (a label with one is dropped).

  python scripts/ming/code_group_criteria.py

Reads data/ming/meta/political_classification_political_power.csv (status rules on a political right).
Prompt: prompts/ming/03_meta_categories/group_criteria.md.
Writes data/ming/meta/group_criteria_v3_political_power.csv (one row per label: several_groups, temporary,
immutability, one column per criterion). Each batch answer is cached in data/ming/meta/group_criteria_v3_raw_political_power/.
"""

import json
import os
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from openai import OpenAI
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[2]
META = ROOT / "data/ming/meta"
PROMPT = ROOT / "prompts/ming/03_meta_categories/group_criteria.md"
RULES = META / "political_classification_political_power.csv"
RAW = META / "group_criteria_v3_raw_political_power"   # v3: the 26 criteria of the doc, finer values not uncovered
OUT = META / "group_criteria_v3_political_power.csv"
MODEL = "google/gemini-3-flash-preview"  # project model, see MODEL.md
BATCH = 40
WORKERS = 8
EXAMPLES = 2  # rules shown per label
CRITERIA = ["Gender", "Age", "Health", "Bodily condition", "Main ethnicity", "Lineage", "Kinship role", "Marital status",
            "Freedom", "Legal caste", "Criminal record", "Citizenship", "Household registration", "Political origin",
            "Nobility", "Official rank", "Occupation or office", "Education", "Merit or honours",
            "Proximity to the throne", "Wealth / Property", "Native place", "Residence", "Religion", "Orthodoxy",
            "Literacy, language"]


def load_labels() -> list[dict]:
    rules = pd.read_csv(RULES)
    rules = rules[(rules["basis"] == "status") & (rules["right"] != "Other")].copy()
    rules["label"] = rules["group"].str.strip().str.lower()
    labels = []
    for i, (label, g) in enumerate(rules.groupby("label")):
        shortest = g.loc[g["verbatim_english"].str.len().sort_values().index[:EXAMPLES]]
        labels.append({"id": f"L{i:04d}", "label": label,
                       "rules": [f"{r.rule}: {r.verbatim_english[:300]}" for r in shortest.itertuples()]})
    return labels


def ask(client: OpenAI, prompt: str, batch: list[dict]) -> list[dict]:
    listing = "\n".join(json.dumps(b, ensure_ascii=False) for b in batch)
    reply = client.chat.completions.create(model=MODEL, temperature=0, response_format={"type": "json_object"},
                                           messages=[{"role": "user", "content": prompt + "\n\n## Labels\n\n" + listing}])
    text = re.sub(r"^```(json)?|```$", "", reply.choices[0].message.content.strip()).strip()
    answer = json.loads(text)
    return answer if isinstance(answer, list) else answer["labels"]


def run(client: OpenAI, prompt: str, i: int, batch: list[dict]) -> list[dict]:
    path = RAW / f"{i:04d}.json"
    if path.exists():
        return json.loads(path.read_text())
    for _ in range(3):
        try:
            answer = ask(client, prompt, batch)
            path.write_text(json.dumps(answer, ensure_ascii=False))
            return answer
        except Exception as error:  # a malformed answer is retried, then reported
            last = error
    print(f"batch {i} failed: {last}")
    return []


def main() -> None:
    load_dotenv(ROOT / ".env")
    client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=os.environ["OPEN_ROUTER_API"])
    RAW.mkdir(parents=True, exist_ok=True)
    prompt = PROMPT.read_text()
    labels = load_labels()
    batches = [labels[i:i + BATCH] for i in range(0, len(labels), BATCH)]
    with ThreadPoolExecutor(WORKERS) as pool:
        answers = list(tqdm(pool.map(lambda ib: run(client, prompt, *ib), enumerate(batches)), total=len(batches), desc="criteria"))
    found = {a["id"]: a for chunk in answers for a in chunk if isinstance(a, dict) and "id" in a}
    rows = []
    for lab in labels:
        a = found.get(lab["id"], {})
        crit = a.get("criteria") or {}
        rows.append({"label": lab["label"], "answered": bool(a), "several_groups": a.get("several_groups"),
                     "temporary": a.get("temporary"), "uncovered": "; ".join(a.get("uncovered") or []), "immutability": a.get("immutability"),
                     **{c: (crit.get(c) or "").strip() for c in CRITERIA}})
    df = pd.DataFrame(rows)
    df.to_csv(OUT, index=False)
    print(f"{len(df)} labels -> {OUT}; unanswered: {(~df.answered).sum()}")
    print("several groups:", df.several_groups.sum(), " temporary:", df.temporary.sum(), " uncovered feature:", (df.uncovered != "").sum())
    print(df.immutability.value_counts().sort_index().to_string())


if __name__ == "__main__":
    main()
