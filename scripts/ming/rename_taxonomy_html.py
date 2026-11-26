"""Rename the groups of the Ming taxonomy page (ming_taxonomy.html) from their criteria values ("palace eunuch ·
castrated · palace staff") to their name in data/ming/meta/political_criteria_groups.csv: the raw label of the sources
with the most rules (study7 notebook).

Usage: .venv/bin/python scripts/ming/rename_taxonomy_html.py <page in> <page out>
"""
import json
import sys

import pandas as pd

src, out = sys.argv[1], sys.argv[2]
groups = pd.read_csv("data/ming/meta/political_criteria_groups.csv")
old_name = lambda crit: " · ".join(part.split(": ", 1)[1] for part in crit.split("; "))
mapping = {old_name(c): g for c, g in zip(groups["criteria"], groups["group"])}

page = open(src, encoding="utf-8").read()
renamed = 0
for old, new in sorted(mapping.items(), key=lambda kv: -len(kv[0])):   # longest first: no name is cut inside another
    quoted_old, quoted_new = json.dumps(old, ensure_ascii=False), json.dumps(new, ensure_ascii=False)
    if quoted_old in page:
        renamed += 1
        page = page.replace(quoted_old, quoted_new)
open(out, "w", encoding="utf-8").write(page)
print(f"{renamed} of {len(mapping)} groups renamed; ' · ' left in the page: {page.count(' · ')}")
