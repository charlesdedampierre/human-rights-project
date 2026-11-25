"""Find meta-categories for the open labels of the Ming rules (group, right or rule), in two steps.

  python scripts/ming/meta_categories.py induce group     # the model proposes categories from all distinct labels
  python scripts/ming/meta_categories.py assign group     # each label is put into one category (or Other)
  python scripts/ming/meta_categories.py labels group     # list the distinct labels and counts, no API call

Edit data/ming/meta/<field>_categories.json between the two steps if you want to rename, merge or split
categories: `assign` uses the file as it is. Prompts: prompts/ming/03_meta_categories/{induce,assign}.md.

Reads the rules in data/ming/extracted/by_work/*.json (override with --rules "<glob>"). Writes, in data/ming/meta/:
  <field>_categories.json    the categories (name, definition, examples), with model and date
  <field>_assignments.csv    label, count, category, reason
"""

import argparse
import collections
import datetime as dt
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
OUT = ROOT / "data/ming/meta"
MODEL = "google/gemini-3-flash-preview"  # project model, see MODEL.md
BATCH = 60  # labels per assign call
WORKERS = 8

FIELDS = {
    "group": "A **group** label names the people a rule is about, e.g. \"bondservants\", \"military households\".",
    "right": "A **right** label names the right or duty at stake, e.g. \"exemption from corvée\".",
    "rule": "A **rule** label summarises a whole rule in a few words, e.g. \"Commoners forbidden to own slaves\".",
}


def label_of(rule: dict, field: str) -> str:
    """The label in a flat rule (the article extractions) or in a data-model Rule record (the primary sources)."""
    if "targeted_group" in rule:
        return {"group": ((rule.get("targeted_group") or {}).get("group") or {}).get("name"),
                "right": (rule.get("right") or {}).get("name"),
                "rule": rule.get("rule_name")}[field] or ""
    return rule.get(field) or ""


def load_labels(field: str, pattern: str) -> collections.Counter:
    labels = collections.Counter()
    for path in sorted(glob.glob(pattern)):
        data = json.load(open(path))
        for rule in data["rules"] if isinstance(data, dict) else data:
            if rule.get("verified") is False or "invalid" in rule:  # a rule whose verbatim is not in the text is left out
                continue
            label = label_of(rule, field).strip().lower()
            if label:
                labels[label] += 1
    if not labels:
        raise SystemExit(f"no '{field}' labels in {pattern}")
    return labels


def ask(client: OpenAI, prompt: str) -> dict:
    reply = client.chat.completions.create(model=MODEL, temperature=0, response_format={"type": "json_object"},
                                           messages=[{"role": "user", "content": prompt}])
    text = reply.choices[0].message.content
    return json.loads(re.sub(r"^```(json)?|```$", "", text.strip()).strip())


def fill(name: str, **values) -> str:
    text = (PROMPTS / name).read_text()
    for key, value in values.items():
        text = text.replace("{" + key + "}", str(value))
    return text


def induce(client: OpenAI, field: str, labels: collections.Counter, k_min: int, k_max: int, out: Path) -> None:
    listing = "\n".join(f"{n}\t{label}" for label, n in labels.most_common())
    prompt = fill("induce.md", field=field, field_definition=FIELDS[field], k_min=k_min, k_max=k_max)
    result = ask(client, prompt + "\n\n## Labels\n\n" + listing)
    for _ in range(3):  # the number of categories is forced into [k_min, k_max]
        n = len(result.get("categories", []))
        if k_min <= n <= k_max:
            break
        result = ask(client, prompt + f"\n\nYour previous answer had {n} categories. Give between {k_min} and {k_max}, no fewer, no more."
                     + "\n\n## Labels\n\n" + listing)
    else:
        raise SystemExit(f"{field}: {len(result.get('categories', []))} categories after 3 tries, outside {k_min}-{k_max}")
    result.update(field=field, model=MODEL, date=dt.date.today().isoformat(), n_labels=len(labels),
                  n_rules=sum(labels.values()))
    path = out / f"{field}_categories.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=1))
    print(f"{len(result['categories'])} categories -> {path}")
    for c in result["categories"]:
        print(f"  {c['name']}: {c['definition']}")


def assign(client: OpenAI, field: str, labels: collections.Counter, out: Path) -> None:
    categories = json.loads((out / f"{field}_categories.json").read_text())["categories"]
    names = {c["name"] for c in categories} | {"Other"}
    listing = "\n".join(f"- **{c['name']}**: {c['definition']}" for c in categories)
    prompt = fill("assign.md", field=field, field_definition=FIELDS[field], categories=listing)
    todo = [label for label, _ in labels.most_common()]
    batches = [todo[i:i + BATCH] for i in range(0, len(todo), BATCH)]

    def run(batch: list[str]) -> list[dict]:
        result = ask(client, prompt + "\n\n## Labels\n\n" + "\n".join(batch))
        return [a for a in result["assignments"] if a.get("label", "").strip().lower() in batch]

    with ThreadPoolExecutor(WORKERS) as pool:
        found = {a["label"].strip().lower(): a for chunk in tqdm(pool.map(run, batches), total=len(batches),
                                                                desc=f"assign {field}") for a in chunk}
    rows = []
    for label, n in labels.most_common():
        a = found.get(label, {})
        category = a.get("category") if a.get("category") in names else None  # missing or invented -> empty
        rows.append({"label": label, "count": n, "category": category, "reason": a.get("reason")})
    df = pd.DataFrame(rows)
    path = out / f"{field}_assignments.csv"
    df.to_csv(path, index=False)
    print(f"{len(df)} labels -> {path}; unassigned: {df.category.isna().sum()}")
    print(df.groupby("category", dropna=False)["count"].sum().sort_values(ascending=False).to_string())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("step", choices=["labels", "induce", "assign"])
    parser.add_argument("field", choices=list(FIELDS))
    parser.add_argument("--rules", default=str(ROOT / "data/ming/extracted/by_work/*.json"))
    parser.add_argument("--out", default=str(OUT), help="output folder (default data/ming/meta)")
    parser.add_argument("--k-min", type=int, default=10)
    parser.add_argument("--k-max", type=int, default=30)
    args = parser.parse_args()

    labels = load_labels(args.field, args.rules)
    if args.step == "labels":
        print(f"{len(labels)} distinct labels, {sum(labels.values())} rules")
        for label, n in labels.most_common():
            print(f"{n}\t{label}")
        return
    load_dotenv(ROOT / ".env")
    client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=os.environ["OPEN_ROUTER_API"])
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    if args.step == "induce":
        induce(client, args.field, labels, args.k_min, args.k_max, out)
    else:
        assign(client, args.field, labels, out)


if __name__ == "__main__":
    main()
