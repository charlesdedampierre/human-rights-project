import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from database import load_cultura, load_definitions, load_perseus, load_rules, load_wikidata_works, load_works

STEPS = [load_perseus, load_cultura, load_wikidata_works, load_rules, load_works, load_definitions]


if __name__ == "__main__":
    for step in STEPS:
        step.main()
