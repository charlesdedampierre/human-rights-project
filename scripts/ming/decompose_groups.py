"""Break each raw group label of the political rules into its members (core status, relation, lasting attribute), or drop it,
then check each label -> group assignment in a second pass (keep only "yes": every person in the label is a member).

  python scripts/ming/decompose_groups.py

Reads data/ming/meta/political_classification_political_power.csv (status rules on a political right).
Prompts: prompts/ming/03_meta_categories/group_decompose.md, then group_verify.md.
Writes data/ming/meta/group_decomposition_political_power.csv (one row per label and member; dropped labels have no core).
Batch answers are cached in data/ming/meta/group_decompose_v2_raw_political_power/ and group_verify_raw_political_power/.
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
PROMPTS = ROOT / "prompts/ming/03_meta_categories"
RULES = META / "political_classification_political_power.csv"
RAW = META / "group_decompose_v2_raw_political_power"
VERIFY_RAW = META / "group_verify_raw_political_power"
CORE_NAME = {"Official, rank unspecified": "Official (rank not stated)"}  # display name
OUT = META / "group_decomposition_political_power.csv"
MODEL = "google/gemini-3-flash-preview"  # project model, see MODEL.md
BATCH = 40
WORKERS = 8
EXAMPLES = 2  # rules shown per label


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


def group_name(core: str, relation: str, attribute: str) -> str:
    core = CORE_NAME.get(core, core)
    name = core if not relation else f"{relation.capitalize()} {core[0].lower() + core[1:]}"
    return name + (f" ({attribute})" if attribute else "")


def ask(client: OpenAI, prompt: str, batch: list[dict]) -> list[dict]:
    listing = "\n".join(json.dumps(b, ensure_ascii=False) for b in batch)
    reply = client.chat.completions.create(model=MODEL, temperature=0, response_format={"type": "json_object"},
                                           messages=[{"role": "user", "content": prompt + "\n\n## Items\n\n" + listing}])
    text = re.sub(r"^```(json)?|```$", "", reply.choices[0].message.content.strip()).strip()
    answer = json.loads(text)
    return answer if isinstance(answer, list) else next(iter(answer.values()))  # the model sometimes drops the wrapper


def run(client: OpenAI, prompt: str, raw: Path, i: int, batch: list[dict]) -> list[dict]:
    path = raw / f"{i:04d}.json"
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


def ask_all(client: OpenAI, prompt_name: str, raw: Path, items: list[dict], desc: str) -> dict:
    raw.mkdir(parents=True, exist_ok=True)
    prompt = (PROMPTS / f"{prompt_name}.md").read_text()
    batches = [items[i:i + BATCH] for i in range(0, len(items), BATCH)]
    with ThreadPoolExecutor(WORKERS) as pool:
        answers = list(tqdm(pool.map(lambda ib: run(client, prompt, raw, *ib), enumerate(batches)), total=len(batches), desc=desc))
    return {a["id"]: a for chunk in answers for a in chunk if isinstance(a, dict) and "id" in a}


def main() -> None:
    load_dotenv(ROOT / ".env")
    client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=os.environ["OPEN_ROUTER_API"])
    labels = load_labels()
    found = ask_all(client, "group_decompose", RAW, labels, "decompose")
    rows = []
    for lab in labels:
        a = found.get(lab["id"], {"keep": False, "drop_reason": "unanswered"})
        members = a.get("members") or [] if a.get("keep") else []
        if not members:
            rows.append({"label": lab["label"], "keep": False, "drop_reason": a.get("drop_reason") or "unsure",
                         "core": None, "relation": None, "attribute": None})
        for m in members:
            rows.append({"label": lab["label"], "keep": True, "drop_reason": "",
                         "core": m.get("core"), "relation": m.get("relation") or "", "attribute": m.get("attribute") or ""})
    df = pd.DataFrame(rows)
    df["group"] = [group_name(c, r, a) if k else "" for c, r, a, k in zip(df["core"], df["relation"], df["attribute"], df["keep"])]
    rules_of = {lab["label"]: lab["rules"][0] for lab in labels}
    checks = [{"id": f"V{i:04d}", "label": r.label, "rule": rules_of[r.label], "assigned_group": r.group}
              for i, r in enumerate(df.itertuples()) if r.keep]
    verdicts = ask_all(client, "group_verify", VERIFY_RAW, checks, "verify")
    member = {(c["label"], c["assigned_group"]): verdicts.get(c["id"], {}).get("member", "unsure") for c in checks}
    df["member"] = [member.get((l, g), "") for l, g in zip(df["label"], df["group"])]
    df.to_csv(OUT, index=False)
    print(df[df["keep"]]["member"].value_counts().to_string())
    print(f"{len(labels)} labels -> {len(df)} rows -> {OUT}")
    print(df.drop_duplicates("label")["drop_reason"].value_counts().to_string())


if __name__ == "__main__":
    main()
