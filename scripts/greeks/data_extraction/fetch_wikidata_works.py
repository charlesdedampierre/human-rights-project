import json
from collections import defaultdict
from datetime import date
from pathlib import Path

import pandas as pd
import requests
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[3]
WORKS_TSV = ROOT / "data" / "greeks" / "clean" / "perseus" / "perseus_works_wikidata.tsv"
OUT_JSON = ROOT / "data" / "greeks" / "clean" / "wikidata" / "wikidata_works.json"
ENDPOINT = "https://query.wikidata.org/sparql"
HEADERS = {"User-Agent": "HumanRightsResearch/1.0 (cdedampierre@bunka.ai)", "Accept": "application/sparql-results+json"}
BATCH_SIZE = 200
PROPERTIES = {"P31": "instance_of", "P136": "genre", "P7937": "form_of_creative_work", "P50": "authors"}

QUERY = """
SELECT ?item ?itemLabel ?property ?value ?valueLabel WHERE {{
  VALUES ?item {{ {items} }}
  OPTIONAL {{
    VALUES ?property {{ wdt:P31 wdt:P136 wdt:P7937 wdt:P50 }}
    ?item ?property ?value .
  }}
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }}
}}
"""


def qid(uri: str) -> str:
    return uri.rsplit("/", 1)[-1]


def fetch_batch(qids: list[str]) -> list[dict]:
    query = QUERY.format(items=" ".join(f"wd:{q}" for q in qids))
    response = requests.post(ENDPOINT, data={"query": query}, headers=HEADERS, timeout=120)
    response.raise_for_status()
    return response.json()["results"]["bindings"]


def main() -> None:
    qids = sorted(pd.read_csv(WORKS_TSV, sep="\t").wikidata_work_id.dropna().unique())
    items = defaultdict(lambda: {"label": None, **{name: [] for name in PROPERTIES.values()}})
    for start in tqdm(range(0, len(qids), BATCH_SIZE), desc="Wikidata batches"):
        for row in fetch_batch(qids[start:start + BATCH_SIZE]):
            item = items[qid(row["item"]["value"])]
            item["label"] = row.get("itemLabel", {}).get("value")
            if "property" in row:
                name = PROPERTIES[qid(row["property"]["value"])]
                value = qid(row["value"]["value"]) if name == "authors" else row.get("valueLabel", {}).get("value")
                if value not in item[name]:
                    item[name].append(value)
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    payload = {"retrieved_on": date.today().isoformat(), "endpoint": ENDPOINT, "items": {q: items[q] for q in qids if q in items}}
    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=1))
    print(f"{len(payload['items'])} of {len(qids)} works fetched -> {OUT_JSON.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
