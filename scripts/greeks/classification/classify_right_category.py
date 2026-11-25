"""Classify every distinct right of the rules into one of five categories —
Political, Legal, Economic, Religious & family, Military — or none when none fits.

The rights are the granular rights a model assigned to the 1 011 final rules
(Rule.right.name), each given with the canonical resource it sits under.

Reads:
  - the rules, rebuilt by scripts/database/load_rules.py
  - scripts/classification/prompt/prompt_right_category.md
Writes:
  - data/clean/classifications/right_category/_batch_NNNN.json   per-batch answers
  - data/clean/classifications/right_category/_run_log.json      model, prompt, tokens, cost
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

from database.load_reference_tables import read_rights
from database.load_rules import read_rules

PROMPT_FILE = ROOT / "scripts" / "greeks" / "classification" / "prompt" / "prompt_right_category.md"
OUT_DIR = ROOT / "data" / "greeks" / "clean" / "classifications" / "right_category"
CATEGORIES = {"Political", "Legal", "Economic", "Religious & family", "Military", None}
MODEL = "google/gemini-3-flash-preview"
PRICE_IN = 0.50
PRICE_OUT = 3.00
MAX_OUTPUT_TOKENS = 8_000
BATCH_SIZE = 45
MAX_PARALLEL = 4


def rights_to_classify() -> list[dict]:
    return [{"i": i, "right": r.name, "canonical_resource": r.canonical_resource} for i, r in enumerate(read_rights(read_rules()))]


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
            {"role": "user", "content": f"Classify these {len(batch)} rights. Return JSON only.\n\n{json.dumps(batch, ensure_ascii=False)}"},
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
    items = rights_to_classify()
    batches = [items[i:i + BATCH_SIZE] for i in range(0, len(items), BATCH_SIZE)]
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    started = time.time()
    with ThreadPoolExecutor(MAX_PARALLEL) as pool:
        results = list(tqdm(pool.map(lambda args: classify_batch(client, prompt, *args), enumerate(batches)), total=len(batches), desc="Right categories"))

    answers = [a for r in results for a in r["parsed"]]
    invalid = [a for a in answers if a.get("category") not in CATEGORIES and a.get("category") != "null"]
    missing = sorted({item["i"] for item in items} - {a["i"] for a in answers})
    input_tokens = sum(r["input_tokens"] for r in results)
    output_tokens = sum(r["output_tokens"] for r in results)
    cost = input_tokens * PRICE_IN / 1e6 + output_tokens * PRICE_OUT / 1e6
    log = {
        "model": MODEL,
        "prompt": PROMPT_FILE.name,
        "n_rights": len(items),
        "n_batches": len(batches),
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cost_usd": round(cost, 4),
        "elapsed_sec": round(time.time() - started, 1),
        "invalid_categories": invalid,
        "missing_items": missing,
    }
    (OUT_DIR / "_run_log.json").write_text(json.dumps(log, indent=1, ensure_ascii=False))
    print(json.dumps({k: v for k, v in log.items() if k not in ("invalid_categories",)}, indent=1), f"\ninvalid: {len(invalid)}")


if __name__ == "__main__":
    main()
