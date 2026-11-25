"""Build data/ming/database/ming.duckdb: every Ming table in one DuckDB file, typed by the data model.

Tables
  rule              MingRule: the primary-source rules (data/ming/extracted/by_work/*.json) and the article rules
                    (the Ming Dataset sheet: extracted/rules_sheet_snapshot_2026-11-25.csv + extracted/batch2/rules.csv)
  work              Work: the 59 primary works of the sheet, with their versions and chosen version
  work_version      WorkVersion: every version found (data/ming/works/versions/*.json)
  article           Article: the modern articles the article rules were read from
  meta_category     the meta-categories of group / right / rule labels (data/ming/meta/<field>_categories.json)
  meta_assignment   each label's meta-category (data/ming/meta/<field>_assignments.csv)
  rule_meta         (view) each rule with the meta-category of its group, right and rule labels
  extraction_usage  tokens and cost of every DeepSeek request (extracted/by_work/usage.csv)

Usage: python scripts/ming/build_database.py
"""

import csv
import json
import re
import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "ming")]
from datamodel import Article, Author, Date, Group, MentionedPolityTime, Polity, Resource, Right, TargetedGroup, Work, WorkVersion  # noqa: E402
from schema import create_table, insert_rows  # noqa: E402

from datamodel_ming import MingRule  # noqa: E402

DATA = ROOT / "data" / "ming"
DB = DATA / "database" / "ming.duckdb"
SPLIT = re.compile(r";\s*(?![^()]*\))")  # ";" between cited works, not inside "(1509; rev. 1587)"
PERIODS = {"early": (1368, 1435), "mid": (1435, 1567), "late": (1567, 1644), "all Ming": (1368, 1644), "late imperial": (1368, 1911)}
CHECK = {"Named in the quote", "Named near the quote: check", "Not tied to this passage: unverified", "Checked by hand"}


def period(name: str | None) -> Polity | None:
    if name not in PERIODS:
        return None
    lo, hi = PERIODS[name]
    return Polity(name=f"{name} Ming ({lo}–{hi})" if name != "late imperial" else f"late imperial ({lo}–{hi})",
                  inception_date=Date(year=lo, precision="year"), dissolution_date=Date(year=hi, precision="year"))


def year_of(text: str | None) -> int | None:
    m = re.search(r"\b(1[0-9]{3})\b", text or "")
    return int(m.group(1)) if m else None


# ---------- works and versions ----------

def read_works() -> tuple[list[Work], list[WorkVersion], dict[str, str]]:
    """The 59 works: ids and versions from data/ming/works/, descriptive fields from the sheet (first batch export
    and batch 2 primary_sources.csv). Returns works, versions, and a map from every 'cited as' form to work_id."""
    listed = json.loads((DATA / "works" / "works_to_find.json").read_text())
    first = {w["sheet_row"]: w for w in json.loads((DATA / "sheet_export" / "work_first_batch.json").read_text())}
    batch2 = {r["cited_as"]: r for r in csv.DictReader((DATA / "extracted" / "batch2" / "primary_sources.csv").open())}
    works, versions, cited_as = [], [], {}
    for item in listed:
        vdata = json.loads((DATA / "works" / "versions" / f"{item['key']}.json").read_text())
        vs = [WorkVersion(**{k: v.get(k) for k in WorkVersion.model_fields if k in v}) for v in vdata["versions"]]
        versions += vs
        chosen = next((v for v in vs if v.version_id == vdata.get("chosen_version_id")), None)
        if item["row"] in first:
            s = first[item["row"]]
            fields = dict(title=s["title"], kind=s["kind"], description=s["description"], date_as_written=s["date_as_written"],
                          date_type=s["date_type"], period_covered=s["period_covered"], original_title=s["original_title"],
                          english_translation=s["english_translation"], wikidata_id=s["wikidata_id"], cited_in=tuple(s["cited_in"]),
                          cited_as=tuple(s["cited_as"]), authors=tuple(Author(name=a["name"], wikidata_id=a["wikidata_id"]) for a in s["authors"]))
        else:
            s = batch2[item["work_id"]]
            fields = dict(title=s["english_title"], kind=s["kind"], description=s["description"], date_as_written=s["date_as_written"] or None,
                          date_type=s["date_type"] or None, period_covered=s["period_covered"] or None, original_title=s["original_title"] or None,
                          english_translation=s["english_translation"] or None, cited_in=tuple(s["cited_in"].split("; ")), cited_as=(s["cited_as"],),
                          authors=tuple(Author(name=a.strip()) for a in s["authors"].split(";") if a.strip()))
        year = year_of(fields["date_as_written"])
        works.append(Work(work_id=item["work_id"], **fields, date=Date(year=year, precision="year") if year else None,
                          version=chosen, versions=tuple(vs),
                          polity_mentioned=MentionedPolityTime(polities=(Polity(name="Ming dynasty"),))))
        for form in (item["work_id"], *fields["cited_as"]):
            cited_as[form] = item["work_id"]
    return works, versions, cited_as


# ---------- articles ----------

def read_articles() -> list[Article]:
    candidates = {r["openalex_id"]: r for r in csv.DictReader((DATA / "candidates" / "openalex_candidates.csv").open())}
    shortlist = {r["key"]: r["openalex_id"] for r in csv.DictReader((DATA / "candidates" / "shortlist.csv").open())}
    by_doi = {r["doi"]: r for r in candidates.values() if r["doi"]}
    articles = []
    for a in json.loads((DATA / "sheet_export" / "articles_first_batch.json").read_text()):
        c = by_doi.get(a["doi"] or "", {})
        articles.append(Article(article_id=a["article_id"], kind="dissertation" if "dissertation" in a["journal"] else "journal article",
                                title=a["title"], authors=tuple(Author(name=n, role="author") for n in a["authors"]), year=a["year"],
                                journal=a["journal"], doi=a["doi"], url=a["url"] or (f"https://doi.org/{a['doi']}" if a["doi"] else None),
                                openalex_id=(c.get("openalex_id") or "").rsplit("/", 1)[-1] or None,
                                openalex_cited_by_count=int(c["cited_by_count"]) if c.get("cited_by_count") else None))
    for r in csv.DictReader((DATA / "extracted" / "batch2" / "articles.csv").open()):
        c = next((candidates[o] for k, o in shortlist.items() if candidates.get(o, {}).get("doi") == r["DOI"] and r["DOI"]), {})
        articles.append(Article(article_id=r["Article"], kind="journal article", title=r["Title"],
                                authors=tuple(Author(name=n.strip(), role="author") for n in r["Author"].split(",") if n.strip()),
                                year=int(r["Year"]), journal=r["Journal / venue"], doi=r["DOI"] or None, url=r["URL"] or None,
                                licence=r["Licence"] or None, language="en",
                                openalex_id=(c.get("openalex_id") or "").rsplit("/", 1)[-1] or None,
                                openalex_cited_by_count=int(r["OpenAlex citations"]) if r["OpenAlex citations"] else None))
    return articles


# ---------- rules ----------

def primary_rules() -> list[MingRule]:
    rules = []
    for path in sorted((DATA / "extracted" / "by_work").glob("*.json")):
        for r in json.loads(path.read_text())["rules"]:
            if "invalid" in r:
                continue
            rules.append(MingRule(**{k: v for k, v in r.items() if k in MingRule.model_fields}, read_from="primary source"))
    return rules


def article_rules(cited_as: dict[str, str]) -> list[MingRule]:
    rows = list(csv.DictReader((DATA / "extracted" / "rules_sheet_snapshot_2026-11-25.csv").open()))
    rows += list(csv.DictReader((DATA / "extracted" / "batch2" / "rules.csv").open()))
    rules = []
    for r in rows:
        cited = [c.strip() for c in SPLIT.split(r["Cited primary source"] or "") if c.strip()]
        check = r["Source check"] if r["Source check"] in CHECK else None
        rules.append(MingRule(
            rule_id=f"article::{r['Source']}::{int(float(r['#']))}", article_id=r["Source"], read_from="article",
            cited_work_ids=tuple(cited_as.get(c, c) for c in cited), cited_work_check=check,
            claim_type=r["Claim"] if r["Claim"] in ("stated rule", "practice", "interpretation") else None,
            rule_name=r["Rule"], period=period(r["Period"]), rule_polity=Polity(name="Ming dynasty"),
            criteria=(r["Criterion"],), verbatim=(r["Verbatim"],),
            targeted_group=TargetedGroup(group=Group(name=r["Group (as in text)"], canonical_groups=(r["Group"],)),
                                         directionality="LESS" if r["Dir."].strip() in ("−", "-") else "MORE"),
            resource=Resource(name=r["Resource"], resource_types=(r["Resource type"],)),
            right=Right(name=r["Right"], category=r["Right category"] or None),
            verified=True, former_group=r["Former group"] or None, cited_work_evidence=r["Where the paper names the source"] or None))
    return rules


def main() -> None:
    works, versions, cited_as = read_works()
    articles = read_articles()
    rules = primary_rules() + article_rules(cited_as)
    DB.parent.mkdir(parents=True, exist_ok=True)
    DB.unlink(missing_ok=True)
    con = duckdb.connect(str(DB))
    for table, model, rows in [("rule", MingRule, rules), ("work", Work, works), ("work_version", WorkVersion, versions), ("article", Article, articles)]:
        create_table(con, f'"{table}"', model)
        insert_rows(con, f'"{table}"', rows)
    meta = DATA / "meta"
    cats = [dict(field=f.stem.replace("_categories", ""), **{k: c.get(k) for k in ("name", "definition")}, examples="; ".join(c.get("examples", [])))
            for f in sorted(meta.glob("*_categories.json")) for c in json.loads(f.read_text())["categories"]] if meta.exists() else []
    assigns = [pd.read_csv(f).assign(field=f.stem.replace("_assignments", "")) for f in sorted(meta.glob("*_assignments.csv"))] if meta.exists() else []
    if cats:
        con.register("cats_df", pd.DataFrame(cats))
        con.execute("CREATE TABLE meta_category AS SELECT * FROM cats_df")
        con.unregister("cats_df")
    if assigns:
        con.register("assign_df", pd.concat(assigns))
        con.execute("CREATE TABLE meta_assignment AS SELECT field, label, count, category, reason FROM assign_df")
        con.unregister("assign_df")
        # each rule with the meta-category of its group, right and rule labels (labels are matched lower-cased)
        con.execute("""CREATE VIEW rule_meta AS
            SELECT r.rule_id, r.read_from, r.work_id, r.article_id, r.verified,
                   r.targeted_group.group.name AS group_label, g.category AS group_category,
                   r.right.name AS right_label, rt.category AS right_category,
                   r.rule_name AS rule_label, ru.category AS rule_category
            FROM rule r
            LEFT JOIN meta_assignment g ON g.field = 'group' AND g.label = lower(trim(r.targeted_group.group.name))
            LEFT JOIN meta_assignment rt ON rt.field = 'right' AND rt.label = lower(trim(r.right.name))
            LEFT JOIN meta_assignment ru ON ru.field = 'rule' AND ru.label = lower(trim(r.rule_name))""")
    usage = [json.loads(f.read_text())["usage_row"] for f in sorted((DATA / "extracted" / "by_work" / "raw").glob("*/*.json"))]
    if usage:  # one row per passage kept (usage.csv also holds the rows of reruns and of discarded answers)
        con.register("usage_df", pd.DataFrame(usage))
        con.execute("CREATE TABLE extraction_usage AS SELECT * FROM usage_df")
        con.unregister("usage_df")
    for (t,) in con.execute("SHOW TABLES").fetchall():
        print(f"{t:18} {con.execute(f'SELECT count(*) FROM \"{t}\"').fetchone()[0]:>6} rows")
    con.close()
    print(f"-> {DB.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
