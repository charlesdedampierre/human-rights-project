"""Turn the verified extractions of a batch of articles into rows for the Ming Dataset sheets.

Reads data/ming/extracted/by_text/<key>.verified.json for every key of data/ming/candidates/shortlist.csv
that has one, keeps the rules whose verbatim was found in the text, and writes to data/ming/extracted/batch2/:
  rules.csv            the 18 columns of the 'Extracted rules' sheet ('#' continues after FIRST_NUMBER)
  articles.csv         the 'Articles' sheet columns, metadata from OpenAlex
  primary_sources.csv  one row per primary source cited, merged on its 'cited as' form

Source check, as in srccheck.py: the cited source is looked for in the article text; named inside the verbatim
-> 'Named in the quote', within 1,500 characters -> 'Named near the quote: check', elsewhere or nowhere ->
'Not tied to this passage: unverified'.

Usage: python scripts/ming/build_sheet_rows.py [FIRST_NUMBER]
"""

import csv
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEXTS = ROOT / "data" / "ming" / "books" / "texts"
BY_TEXT = ROOT / "data" / "ming" / "extracted" / "by_text"
CANDIDATES = ROOT / "data" / "ming" / "candidates"
OUT = ROOT / "data" / "ming" / "extracted" / "batch2"

RULE_COLUMNS = ["#", "Group (as in text)", "Group", "Former group", "Criterion", "Rule", "Right", "Resource", "Resource type", "Right category", "Dir.", "Period", "Claim", "Source", "Cited primary source", "Verbatim", "Source check", "Where the paper names the source"]
SPLIT = re.compile(r";\s*(?![^()]*\))")  # ";" between sources, not inside "(1509; rev. 1587)"
STOP = {"the", "of", "and", "a", "in", "on", "for", "to", "ming", "da", "rev", "c"}


def prep(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).replace("\u00ad", "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = re.sub(r"[-‐‑]\s*\n\s*(?=[a-z])", "", s)
    s = re.sub(r"[‐-―−]", "-", s)
    return re.sub(r"\s+", " ", s)


def name_pattern(cited: str) -> str:
    """The cited source's distinctive words, e.g. 'Great Ming Code (1397)' -> great|code."""
    title = re.sub(r"\(.*?\)", "", cited).lower()
    words = [w for w in re.findall(r"[a-zü]+", title) if w not in STOP and len(w) > 2]
    return "|".join(rf"\b{re.escape(w)}\b" for w in words[:3]) or re.escape(cited.lower())


def source_check(text: str, verbatim: str, cited: str) -> tuple[str | None, str]:
    if not cited:
        return None, ""
    low, v = text.lower(), prep(verbatim).lower()
    start = low.find(v)
    end = start + len(v)
    best = None
    for part in SPLIT.split(cited):
        for m in re.finditer(name_pattern(part.strip()), low):
            d = 0 if start <= m.start() <= end else min(abs(m.start() - start), abs(m.start() - end))
            if best is None or d < best[0]:
                best = (d, m.start(), m.end())
    if best is None:
        return "Not tied to this passage: unverified", ""
    d, a, b = best
    snippet = ("…" if a > 90 else "") + text[max(0, a - 90):b + 90].strip() + "…"
    label = "Named in the quote" if d == 0 else "Named near the quote: check" if d <= 1500 else "Not tied to this passage: unverified"
    return label, snippet


def main(first_number: int) -> None:
    works = {r["openalex_id"]: r for r in csv.DictReader((CANDIDATES / "openalex_candidates.csv").open())}
    shortlist = [r for r in csv.DictReader((CANDIDATES / "shortlist.csv").open()) if (BY_TEXT / f"{r['key']}.verified.json").exists()]
    rules, articles, sources = [], [], {}
    for item in shortlist:
        data = json.loads((BY_TEXT / f"{item['key']}.verified.json").read_text())
        text = prep((TEXTS / f"{item['key']}.txt").read_text(errors="ignore"))
        kept = [r for r in data["rules"] if r.get("verified")]
        label = kept[0]["source"] if kept else item["key"].replace("_", " ")
        for r in kept:
            check, where = source_check(text, r["verbatim"], r.get("cited_primary_source", ""))
            rules.append([None, r["group_as_in_text"], "Other (outside the ten groups)" if r["group"] == "Other" else r["group"], r["former_group"], r["criterion"], r["rule"], r["right"], r["resource"], r["resource_type"], r["right_category"], r["direction"].replace("-", "−"), r["period"], r["claim_type"], r["source"], r.get("cited_primary_source", ""), r["verbatim"], check, where])
        w = works[item["openalex_id"]]
        articles.append({"Article": label, "Author": w["authors"].replace("; ", ", "), "Title": w["title"], "Journal / venue": w["venue"], "Year": int(label.split()[-1]) if label.split()[-1].isdigit() else w["year"], "DOI": w["doi"], "URL": w["pdf_url"], "Licence": w["license"], "OpenAlex citations": w["cited_by_count"], "Rules extracted": len(kept), "Rules dropped (verbatim not found)": len(data["rules"]) - len(kept)})
        cited_here = {c.strip() for r in kept for c in SPLIT.split(r.get("cited_primary_source", "")) if c.strip()}
        for s in data.get("primary_sources", []):
            if s.get("cited_as") not in cited_here:
                continue
            entry = sources.setdefault(s["cited_as"], dict(s, cited_in=[]))
            entry["cited_in"].append(label)
    for i, row in enumerate(rules):
        row[0] = first_number + i
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "rules.csv").open("w", newline="") as f:
        csv.writer(f).writerows([RULE_COLUMNS] + rules)
    with (OUT / "articles.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(articles[0]))
        writer.writeheader()
        writer.writerows(articles)
    fields = ["cited_as", "english_title", "original_title", "kind", "date_as_written", "date_type", "period_covered", "description", "authors", "english_translation", "cited_in"]
    with (OUT / "primary_sources.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for s in sources.values():
            writer.writerow(dict(s, authors="; ".join(s.get("authors") or []), cited_in="; ".join(sorted(set(s["cited_in"])))))
    print(f"{len(rules)} rules from {len(articles)} articles, {len(sources)} primary sources -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 164)
