import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "greeks")]

from database import load_books, load_cultura, load_field_sources, load_perseus, load_reference_tables, load_rules, load_wikidata_works, load_works

STEPS = [load_perseus, load_cultura, load_wikidata_works, load_books, load_rules, load_works, load_reference_tables, load_field_sources]


if __name__ == "__main__":
    for step in STEPS:
        step.main()
