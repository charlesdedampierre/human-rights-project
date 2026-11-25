"""Classify every distinct group label of the rules into one of seven groups —
Citizens, Wealthy citizens, Slaves, Women, Foreigners, The poor, Minors — or none when none fits.

The labels are the groups of the 1 011 final rules (Rule.targeted_group.group.name).
The seven groups are the ten most cited labels, merged: The wealthy, The rich and
Wealthy citizens into Wealthy citizens; Metics and Foreigners into Foreigners.

Reads:
  - the rules, rebuilt by scripts/database/load_rules.py
  - scripts/classification/prompt/prompt_group_meta_consolidated.md
Writes:
  - data/clean/classifications/group_meta_consolidated/_batch_NNNN.json   per-batch answers
  - data/clean/classifications/group_meta_consolidated/_run_log.json      model, prompt, tokens, cost
"""

import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "greeks")]

from database.load_rules import read_rules

PROMPT_FILE = ROOT / "scripts" / "greeks" / "classification" / "prompt" / "prompt_group_meta_consolidated.md"
OUT_DIR = ROOT / "data" / "greeks" / "clean" / "classifications" / "group_meta_consolidated"
GROUPS = {"Citizens", "Wealthy citizens", "Slaves", "Women", "Foreigners", "The poor", "Minors", None}
MODEL = "google/gemini-3-flash-preview"
PRICE_IN = 0.50
PRICE_OUT = 3.00
MAX_OUTPUT_TOKENS = 8_000
BATCH_SIZE = 50
MAX_PARALLEL = 4


def groups_to_classify() -> list[dict]:
    labels = sorted({rule.targeted_group.group.name for rule in read_rules()})
    return [{"i": i, "group": label} for i, label in enumerate(labels)]


def parse(raw: str) -> list[dict]:
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1].rsplit("```", 1)[0]
    parsed = json.loads(raw)
    return parsed["results"] if isinstance(parsed, dict) else parsed


def classify_batch(client: OpenAI, prompt: str, index: int, batch: list[dict]) -> dict:
    path = OUT_DIR / f"_batch_{index:04d}.json"
    if path.exists():
        return json.loads(path.read_text())
    response = client.chat.completions.create(
        model=MODEL,
        max_tokens=MAX_OUTPUT_TOKENS,
        messages=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": f"Classify these {len(batch)} group labels. Return JSON only.\n\n{json.dumps(batch, ensure_ascii=False)}"},
        ],
    )
    result = {
        "batch_idx": index,
        "items": batch,
        "parsed": parse(response.choices[0].message.content or ""),
        "input_tokens": response.usage.prompt_tokens,
        "output_tokens": response.usage.completion_tokens,
    }
    path.write_text(json.dumps(result, indent=1, ensure_ascii=False))
    return result


def main() -> None:
    load_dotenv(ROOT / ".env")
    client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=os.environ["OPEN_ROUTER_API"])
    prompt = PROMPT_FILE.read_text()
    items = groups_to_classify()
    batches = [items[i:i + BATCH_SIZE] for i in range(0, len(items), BATCH_SIZE)]
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    started = time.time()
    with ThreadPoolExecutor(MAX_PARALLEL) as pool:
        results = list(tqdm(pool.map(lambda args: classify_batch(client, prompt, *args), enumerate(batches)), total=len(batches), desc="Group meta"))

    answers = [a for r in results for a in r["parsed"]]
    invalid = [a for a in answers if a.get("group_meta") not in GROUPS and a.get("group_meta") != "null"]
    missing = sorted({item["i"] for item in items} - {a["i"] for a in answers})
    input_tokens = sum(r["input_tokens"] for r in results)
    output_tokens = sum(r["output_tokens"] for r in results)
    cost = input_tokens * PRICE_IN / 1e6 + output_tokens * PRICE_OUT / 1e6
    log = {
        "model": MODEL,
        "prompt": PROMPT_FILE.name,
        "n_groups": len(items),
        "n_batches": len(batches),
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cost_usd": round(cost, 4),
        "elapsed_sec": round(time.time() - started, 1),
        "invalid_groups": invalid,
        "missing_items": missing,
    }
    (OUT_DIR / "_run_log.json").write_text(json.dumps(log, indent=1, ensure_ascii=False))
    print(json.dumps({k: v for k, v in log.items() if k not in ("invalid_groups",)}, indent=1), f"\ninvalid: {len(invalid)}")


if __name__ == "__main__":
    main()
