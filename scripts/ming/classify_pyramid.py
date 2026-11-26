"""Classify each primary-source rule for the pyramid (Guttman) test: status groups, right, held or denied, status or conduct.

  python scripts/ming/classify_pyramid.py                                   # all verified rules
  python scripts/ming/classify_pyramid.py --resource-type "Political power"  # only rules with that resource type
  python scripts/ming/classify_pyramid.py --resource-type "Political power" --prompt political_classify  # 30 groups, 20 political rights

Reads the verified rules in data/ming/extracted/by_work/*.json. Prompt: prompts/ming/03_meta_categories/pyramid_classify.md.
Writes data/ming/meta/pyramid_classification[_<type>].csv (one row per rule). Each batch answer is cached in
data/ming/meta/pyramid_raw[_<type>]/, so a rerun resumes where it left off.
"""

import argparse
import glob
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
PROMPTS = ROOT / "prompts/ming/03_meta_categories"
META = ROOT / "data/ming/meta"
MODEL = "google/gemini-3-flash-preview"  # project model, see MODEL.md
BATCH = 40
WORKERS = 8


def load_rules(resource_type: str | None) -> list[dict]:
    rules = []
    for path in sorted(glob.glob(str(ROOT / "data/ming/extracted/by_work/*.json"))):
        for r in json.load(open(path))["rules"]:
            if r.get("verified") is False:
                continue
            if resource_type and resource_type not in (r["resource"]["resource_types"] or []):
                continue
            rules.append({"id": r["rule_id"],
                          "work": r["work_id"],
                          "rule": r["rule_name"],
                          "group": r["targeted_group"]["group"]["name"],
                          "direction": r["targeted_group"]["directionality"],
                          "right_label": r["right"]["name"],
                          "resource": r["resource"]["name"],
                          "claim_type": r["claim_type"],
                          "resource_types": "; ".join(r["resource"]["resource_types"] or []),
                          "verbatim_english": " ".join(r["verbatim_english"] or [])})
    return rules


def ask(client: OpenAI, prompt: str, batch: list[dict]) -> list[dict]:
    listing = "\n".join(json.dumps({k: r[k] for k in ("id", "rule", "group", "direction", "right_label", "resource",
                                                      "verbatim_english")}, ensure_ascii=False) for r in batch)
    reply = client.chat.completions.create(model=MODEL, temperature=0, response_format={"type": "json_object"},
                                           messages=[{"role": "user", "content": prompt + "\n\n## Rules\n\n" + listing}])
    text = re.sub(r"^```(json)?|```$", "", reply.choices[0].message.content.strip()).strip()
    answer = json.loads(text)
    return answer if isinstance(answer, list) else answer["rules"]  # the model sometimes drops the wrapper


def run(client: OpenAI, prompt: str, raw: Path, i: int, batch: list[dict]) -> list[dict]:
    path = raw / f"{i:04d}.json"
    if path.exists():
        return json.loads(path.read_text())
    for attempt in range(3):
        try:
            answer = ask(client, prompt, batch)
            path.write_text(json.dumps(answer, ensure_ascii=False))
            return answer
        except Exception as error:  # a malformed answer is retried, then reported
            last = error
    print(f"batch {i} failed: {last}")
    return []


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--resource-type", help='keep only rules with this resource type, e.g. "Political power"')
    parser.add_argument("--prompt", default="pyramid_classify", help="prompt file in prompts/ming/03_meta_categories, without .md")
    args = parser.parse_args()
    prompt = (PROMPTS / f"{args.prompt}.md").read_text()
    suffix = "_" + args.resource_type.lower().replace(" ", "_") if args.resource_type else ""
    name = "pyramid" if args.prompt == "pyramid_classify" else args.prompt.removesuffix("_classify")
    raw, out = META / f"{name}_raw{suffix}", META / f"{name}_classification{suffix}.csv"
    load_dotenv(ROOT / ".env")
    client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=os.environ["OPEN_ROUTER_API"])
    raw.mkdir(parents=True, exist_ok=True)
    rules = load_rules(args.resource_type)
    batches = [rules[i:i + BATCH] for i in range(0, len(rules), BATCH)]
    with ThreadPoolExecutor(WORKERS) as pool:
        answers = list(tqdm(pool.map(lambda ib: run(client, prompt, raw, *ib), enumerate(batches)), total=len(batches), desc="classify"))
    found = {a["id"]: a for chunk in answers for a in chunk if isinstance(a, dict) and "id" in a}
    rows = [{**r,
             "groups": "; ".join(found.get(r["id"], {}).get("groups") or []),
             "right": found.get(r["id"], {}).get("right"),
             "held": found.get(r["id"], {}).get("held"),
             "basis": found.get(r["id"], {}).get("basis"),
             "reason": found.get(r["id"], {}).get("reason")} for r in rules]
    df = pd.DataFrame(rows)
    df.to_csv(out, index=False)
    print(f"{len(df)} rules -> {out}; unanswered: {df.right.isna().sum()}")
    print(df.basis.value_counts(dropna=False).to_string())
    print(df.right.value_counts(dropna=False).to_string())


if __name__ == "__main__":
    main()
