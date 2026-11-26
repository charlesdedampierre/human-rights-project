"""Re-code the right of each political status rule as a concrete right to a resource ("Right to hold office" ...), or None.

  python scripts/ming/classify_political_rights.py

Reads data/ming/meta/political_classification_political_power.csv (status rules on a political right).
Prompt: prompts/ming/03_meta_categories/political_rights_concrete.md.
Writes data/ming/meta/political_rights_concrete_v3.csv (id, right_concrete, held_concrete, reason_concrete).
Each batch answer is cached in data/ming/meta/political_rights_concrete_v3_raw/.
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
PROMPT = ROOT / "prompts/ming/03_meta_categories/political_rights_concrete.md"
RULES = META / "political_classification_political_power.csv"
RAW = META / "political_rights_concrete_v3_raw"   # v3: 22 rights; conditions on a held right coded None
OUT = META / "political_rights_concrete_v3.csv"
MODEL = "google/gemini-3-flash-preview"  # project model, see MODEL.md
BATCH = 40
WORKERS = 8
FIELDS = ["id", "rule", "group", "direction", "right_label", "resource", "verbatim_english"]


def ask(client: OpenAI, prompt: str, batch: list[dict]) -> list[dict]:
    listing = "\n".join(json.dumps(r, ensure_ascii=False) for r in batch)
    reply = client.chat.completions.create(model=MODEL, temperature=0, response_format={"type": "json_object"},
                                           messages=[{"role": "user", "content": prompt + "\n\n## Rules\n\n" + listing}])
    text = re.sub(r"^```(json)?|```$", "", reply.choices[0].message.content.strip()).strip()
    answer = json.loads(text)
    return answer if isinstance(answer, list) else answer["rules"]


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
    rules = pd.read_csv(RULES)
    rules = rules[(rules["basis"] == "status") & (rules["right"] != "Other")]
    items = rules[FIELDS].fillna("").to_dict("records")
    batches = [items[i:i + BATCH] for i in range(0, len(items), BATCH)]
    prompt = PROMPT.read_text()
    with ThreadPoolExecutor(WORKERS) as pool:
        answers = list(tqdm(pool.map(lambda ib: run(client, prompt, *ib), enumerate(batches)), total=len(batches), desc="rights"))
    found = {a["id"]: a for chunk in answers for a in chunk if isinstance(a, dict) and "id" in a}
    df = pd.DataFrame([{"id": r["id"],
                        "right_concrete": found.get(r["id"], {}).get("right"),
                        "held_concrete": found.get(r["id"], {}).get("held"),
                        "reason_concrete": found.get(r["id"], {}).get("reason")} for r in items])
    df.to_csv(OUT, index=False)
    print(f"{len(df)} rules -> {OUT}; unanswered: {df.right_concrete.isna().sum()}")
    print(df.right_concrete.value_counts(dropna=False).to_string())


if __name__ == "__main__":
    main()
