"""Extract rules from the Ming primary sources themselves with DeepSeek V4.1 Flash (1017) through OpenRouter.

Each downloaded work text (data/ming/works/versions/*.json -> file_path) is cut into passages small enough that a
request's input never exceeds MAX_TOKENS_PER_QUERY tokens (prompt + passage); the answer is not capped. Every passage is sent once with the
prompt prompts/ming/01_rule_extraction/primary_source_prompt.md; the answer is cached per passage, so a stopped run
resumes where it left off. A passage whose answer is cut off (the model's own output limit) is split in two and sent
again. Each rule's verbatim is located in the work text deterministically (align_verbatim): an exact match is kept,
a match found only after ignoring whitespace / Unicode variants or punctuation is replaced by the exact source span,
no match leaves the rule unverified — so a verified verbatim is always an exact substring of the text — and the rules are written as data-model Rule records.

  python scripts/ming/extract_rules_primary.py --dry-run            # passages, tokens and expected cost, no API call
  python scripts/ming/extract_rules_primary.py --works great_ming_code_1397 --max-passages 2   # pilot
  python scripts/ming/extract_rules_primary.py                      # everything

Outputs, in data/ming/extracted/by_work/:
  raw/<key>/<passage>.json   the model's answer and usage for one passage
  <key>.json                 the work's rules as Rule records, each with `verified`
  usage.csv                  tokens and cost per passage
"""

import argparse
import csv
import json
import os
import re
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import requests
from dotenv import load_dotenv
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from datamodel import Date, Group, Polity, Provenance, Resource, Right, Rule, TargetedGroup  # noqa: E402

load_dotenv(ROOT / ".env")
MODEL = "deepseek/deepseek-v4.1-flash-1017"
PRICE_IN, PRICE_OUT = 0.15 / 1e6, 0.60 / 1e6  # USD per token, OpenRouter, read 2026-11-25
MAX_TOKENS_PER_QUERY = 50_000  # input: prompt + passage; the answer is not capped
PROMPT_FILE = ROOT / "prompts" / "ming" / "01_rule_extraction" / "primary_source_prompt.md"
PROMPT = PROMPT_FILE.read_text()
VERSIONS = ROOT / "data" / "ming" / "works" / "versions"
OUT = ROOT / "data" / "ming" / "extracted" / "by_work"
# texts held in full inside another file, or replaced by a preferred version
SKIP_FILES = {"ming_shilu_compiled_reign_by_reign_14181630s_xuanzong__zh.wikisource.txt",  # inside the whole 明實錄 tree
              "chixiu_baizhang_qinggui_1335_repr_1424__zh.wikisource.txt"}  # the English translation is read instead
PERIODS = {"early": (1368, 1435), "mid": (1435, 1567), "late": (1567, 1644), "all Ming": (1368, 1644)}


def tokens(text: str) -> int:
    """Measured on the pilot (2026-11-25): ~0.95 token per Chinese character, not DeepSeek's documented 0.6; 1.0 is
    used to stay safely under the per-query limit. Other characters ~0.35."""
    zh = len(re.findall(r"[一-鿿]", text))
    return int(zh * 1.0 + (len(text) - zh) * 0.35)


PASSAGE_TOKENS = MAX_TOKENS_PER_QUERY - tokens(PROMPT) - 1_000  # margin for the wrapper and the token estimate


def passages(text: str, limit: int = PASSAGE_TOKENS) -> list[str]:
    """Cut on paragraph breaks into passages of at most `limit` tokens; a paragraph longer than that is cut on 。"""
    out, cur, n = [], [], 0
    for para in re.split(r"\n\s*\n", text):
        pieces = [para] if tokens(para) <= limit else re.split(r"(?<=。)", para)
        for piece in pieces:
            t = tokens(piece)
            if n + t > limit and cur:
                out.append("\n\n".join(cur))
                cur, n = [], 0
            cur.append(piece)
            n += t
    if cur:
        out.append("\n\n".join(cur))
    return [p for p in out if p.strip()]


def works() -> list[dict]:
    """One entry per distinct downloaded text, with the work it belongs to (the first work that uses the file)."""
    seen = {}
    for f in sorted(VERSIONS.glob("*.json")):
        d = json.loads(f.read_text())
        chosen = d.get("chosen_version_id")
        for v in d["versions"]:
            fp = v.get("file_path")
            if not fp or Path(fp).name in SKIP_FILES or fp in seen:
                continue
            if chosen and v["version_id"] != chosen and Path(fp).name not in {"ming_shilu_compiled_reign_by_reign_14181630s__zh.wikisource.txt"}:
                continue
            seen[fp] = {"key": Path(fp).name.split("__")[0], "work_id": d["work_id"], "version_id": v["version_id"], "file_path": fp,
                        "also_serves": []}
    for f in sorted(VERSIONS.glob("*.json")):  # a file belongs to the work it is named after (great_ming_code_1397__...)
        d = json.loads(f.read_text())
        for v in d["versions"]:
            w = seen.get(v.get("file_path"))
            if w and d["key"] == w["key"]:
                w["work_id"], w["version_id"] = d["work_id"], v["version_id"]
    for f in sorted(VERSIONS.glob("*.json")):  # works whose text is another work's file (the code for rows 3-5)
        d = json.loads(f.read_text())
        for v in d["versions"]:
            w = seen.get(v.get("file_path"))
            if w and w["work_id"] != d["work_id"] and d["work_id"] not in w["also_serves"]:
                w["also_serves"].append(d["work_id"])
    return list(seen.values())


def ask(passage: str, work: dict) -> dict:
    response = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={"Authorization": f"Bearer {os.environ['OPEN_ROUTER_API']}"},
        json={"model": MODEL, "temperature": 0, "response_format": {"type": "json_object"},
              "usage": {"include": True},
              "messages": [{"role": "system", "content": PROMPT},
                           {"role": "user", "content": f"Work: {work['work_id']}\n\nPassage:\n\n{passage}"}]},
        timeout=600)
    response.raise_for_status()
    return response.json()


def run_passage(job: tuple) -> list[dict]:
    """Send one passage (cached); split it in two if the answer was cut off. Returns the usage rows."""
    work, name, passage = job
    path = OUT / "raw" / work["key"] / f"{name}.json"
    if path.exists():
        return [json.loads(path.read_text())["usage_row"]]
    answer = ask(passage, work)
    choice = answer["choices"][0]
    if choice.get("finish_reason") == "length" and tokens(passage) > 2_000:
        halves = passages(passage, tokens(passage) // 2 + 1)
        return [row for i, half in enumerate(halves) for row in run_passage((work, f"{name}.{i}", half))]
    usage = answer.get("usage", {})
    row = {"key": work["key"], "passage": name, "prompt_tokens": usage.get("prompt_tokens"), "completion_tokens": usage.get("completion_tokens"),
           "cost_usd": usage.get("cost"), "finish_reason": choice.get("finish_reason")}
    try:
        rules = json.loads(choice["message"]["content"]).get("rules", [])
    except (json.JSONDecodeError, TypeError):
        rules, row["finish_reason"] = [], "unparsable"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"passage": passage, "rules": rules, "usage_row": row}, ensure_ascii=False, indent=1))
    return [row]


PUNCT = set("，。、；：？！「」『』（）《》〈〉【】…—·,.;:?!()[]\"'“”‘’-")


def projected(text: str, drop_punct: bool) -> tuple[str, list[int]]:
    """The text with whitespace (and punctuation) removed and NFKC-folded, plus the index in `text` of each kept char."""
    chars, index = [], []
    for i, c in enumerate(text):
        c = unicodedata.normalize("NFKC", c).lower()
        if not c.strip() or c == "­" or (drop_punct and c in PUNCT):
            continue
        chars.append(c)
        index.append(i)
    return "".join(chars), index


def align_verbatim(verbatim: str, source: str, views: dict) -> tuple[str, str, int | None]:
    """Locate the verbatim in the source, deterministically. Returns (the exact source span, or the verbatim when not
    found; how it matched; its start offset in the source)."""
    if not verbatim:
        return verbatim, "empty", None
    start = source.find(verbatim)
    if start >= 0:
        return verbatim, "exact", start
    for label, drop in (("exact after ignoring whitespace and Unicode variants", False), ("exact after ignoring punctuation", True)):
        text, index = views[drop]
        needle, _ = projected(verbatim, drop)
        at = text.find(needle) if needle else -1
        if at >= 0:
            a, b = index[at], index[at + len(needle) - 1] + 1
            return source[a:b], label, a
    return verbatim, "not found", None


def to_rule(r: dict, rule_id: str, work: dict, source: str, views: dict) -> dict:
    run = Provenance(ai_answer={"model_name": MODEL, "prompt_id": PROMPT_FILE.name})
    lo, hi = PERIODS.get(r.get("period"), (None, None))
    period = Polity(name=f"{r['period']} Ming ({lo}–{hi})", inception_date=Date(year=lo, precision="year"), dissolution_date=Date(year=hi, precision="year")) if lo else None
    year = r.get("rule_year") if isinstance(r.get("rule_year"), int) else None
    verbatim, check, offset = align_verbatim(r.get("verbatim") or "", source, views)
    rule = Rule(
        rule_id=rule_id, work_id=work["work_id"], rule_name=r.get("rule") or "", period=period, rule_polity=Polity(name="Ming dynasty"),
        rule_date=Date(year=year, precision="year") if year else None, criteria=tuple(filter(None, [r.get("criterion")])),
        verbatim=(verbatim,), verbatim_english=tuple(filter(None, [r.get("verbatim_english")])),
        location_in_text=r.get("location_in_text"), claim_type=r.get("claim_type") if r.get("claim_type") in ("stated rule", "practice") else None,
        targeted_group=TargetedGroup(group=Group(name=r.get("group") or "", emic_label=r.get("group_as_in_text")),
                                     directionality="LESS" if str(r.get("direction")).upper() in ("LESS", "-", "−") else "MORE"),
        resource=Resource(name=r.get("resource") or "", resource_types=tuple(filter(None, [r.get("resource_type")]))),
        right=Right(name=r.get("right")),
        field_provenance={"*": run})
    return dict(rule.model_dump(mode="json"), verified=check not in ("not found", "empty"), verbatim_check=check, verbatim_offset=offset,
                verbatim_as_answered=r.get("verbatim") if verbatim != r.get("verbatim") else None,
                version_id=work["version_id"], also_serves=work["also_serves"])


def collect(work: dict) -> tuple[int, int]:
    """Turn a work's cached answers into Rule records and check every verbatim against the text."""
    source = (ROOT / work["file_path"]).read_text(errors="ignore")
    views = {drop: projected(source, drop) for drop in (False, True)}
    records = []
    for path in sorted((OUT / "raw" / work["key"]).glob("*.json")):
        for i, r in enumerate(json.loads(path.read_text())["rules"]):
            try:
                records.append(to_rule(r, f"{work['key']}::{path.stem}::{i}", work, source, views))
            except Exception as error:  # an answer that does not fit the model is reported, not dropped silently
                records.append({"rule_id": f"{work['key']}::{path.stem}::{i}", "invalid": str(error)[:300], "raw": r})
    (OUT / f"{work['key']}.json").write_text(json.dumps({"work_id": work["work_id"], "version_id": work["version_id"], "model": MODEL,
                                                        "prompt": PROMPT_FILE.name, "retrieved_on": str(date.today()), "rules": records},
                                                       ensure_ascii=False, indent=1))
    return len(records), sum(r.get("verified", False) for r in records)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--works", help="comma-separated keys")
    parser.add_argument("--exclude", default="", help="comma-separated keys to leave out")
    parser.add_argument("--max-passages", type=int, help="per work, for a pilot")
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    todo = [w for w in works() if (not args.works or w["key"] in args.works.split(",")) and w["key"] not in args.exclude.split(",")]
    jobs = []
    for w in todo:
        ps = passages((ROOT / w["file_path"]).read_text(errors="ignore"))[: args.max_passages]
        jobs += [(w, f"{i:04d}", p) for i, p in enumerate(ps)]
    text_tokens = sum(tokens(p) for _, _, p in jobs)
    in_tokens = text_tokens + len(jobs) * (tokens(PROMPT) + 50)
    print(f"{len(todo)} texts, {len(jobs)} requests, ~{in_tokens:,} input tokens (prompt + passage <= {MAX_TOKENS_PER_QUERY:,} tokens, answers not capped)")
    for out_per_request in (5_000, 10_000, 20_000):
        cost = in_tokens * PRICE_IN + len(jobs) * out_per_request * PRICE_OUT
        print(f"  if answers average {out_per_request:,} tokens: ${cost:.2f}")
    if args.dry_run:
        return
    OUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(args.workers) as pool:
        rows = [row for rs in tqdm(pool.map(run_passage, jobs), total=len(jobs), desc="passages") for row in rs]
    with (OUT / "usage.csv").open("a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        if f.tell() == 0:
            writer.writeheader()
        writer.writerows(rows)
    for w in todo:
        n, ok = collect(w)
        print(f"{w['key']:60} {ok}/{n} rules verified")
    print(f"tokens in {sum(r['prompt_tokens'] or 0 for r in rows):,}, out {sum(r['completion_tokens'] or 0 for r in rows):,}, cost ${sum(r['cost_usd'] or 0 for r in rows):.2f}")


if __name__ == "__main__":
    main()
