import json
import logging
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI
from pypdf import PdfReader
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "greeks")]

from database.load_books import read_books, file_stem

PROMPT = (ROOT / "scripts/greeks/classification/prompt/prompt_book_rules.md").read_text()
OUT_DIR = ROOT / "data/greeks/llm_results/book_rules"
MODEL = "google/gemini-3-flash-preview"
PRICE_IN, PRICE_OUT = 0.50, 3.00
PAGES_PER_CHUNK = 6
MIN_RULE_WORDS = 2

GROUP_WORDS = r"citizens?|slaves?|metics?|foreigners?|women|woman|wives|wife|daughters?|heiress|epikler\w*|orphans?|minors?|freedm[ae]n|non-?citizens?|thetes|zeugitai|hippeis|pentakosiomedimnoi|the poor|the rich|the wealthy|aristocra\w*|nobles?"
RULE_WORDS = r"rights?|privileges?|entitled|eligib\w*|exclu\w*|barred|forbid\w*|prohibit\w*|not allowed|permitted|obliged|required|penalt\w*|atim\w*|disfranchis\w*|laws?|nomo[si]|decrees?|liturg\w*|eisphora|tax\w*|inherit\w*|dowry|torture|basanos|vote|voting|office|archon\w*|jur(?:y|ors)|dikast\w*|testi\w*|property|land"

logging.getLogger("pypdf").setLevel(logging.ERROR)
load_dotenv(ROOT / ".env")
client = OpenAI(
    base_url="https://openrouter.ai/api/v1", api_key=os.environ["OPEN_ROUTER_API"]
)


def read_pages(path: Path) -> list[str]:
    return [page.extract_text() or "" for page in PdfReader(path).pages]


def matches(pattern: str, text: str) -> list[str]:
    return sorted(
        {m.lower() for m in re.findall(rf"\b(?:{pattern})\b", text, re.IGNORECASE)}
    )


def search(pages: list[str]) -> list[dict]:
    hits = []
    for number, text in enumerate(pages, 1):
        groups, rules = matches(GROUP_WORDS, text), matches(RULE_WORDS, text)
        if groups and len(rules) >= MIN_RULE_WORDS:
            hits.append(
                {"page": number, "groups": groups, "rule_words": rules, "text": text}
            )
    return hits


def chunks(hits: list[dict]) -> list[str]:
    pages = [f"[p. {h['page']}]\n{h['text']}" for h in hits]
    return [
        "\n\n".join(pages[i : i + PAGES_PER_CHUNK])
        for i in range(0, len(pages), PAGES_PER_CHUNK)
    ]


def ask(book, chunk: str) -> dict:
    message = f"Book: {book.title}\nAuthors: {', '.join(book.authors)}\nFirst published: {book.first_published}\n\n---BEGIN PAGES---\n{chunk}\n---END PAGES---"
    response = client.chat.completions.create(
        model=MODEL,
        max_tokens=32000,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": PROMPT},
            {"role": "user", "content": message},
        ],
    )
    try:
        rules = json.loads(response.choices[0].message.content)["extracted_rules"]
    except (json.JSONDecodeError, KeyError, TypeError):
        rules = []
    return {
        "rules": rules,
        "input_tokens": response.usage.prompt_tokens,
        "output_tokens": response.usage.completion_tokens,
    }


def extract(book) -> None:
    out = OUT_DIR / f"{file_stem(book.model_dump())}.json"
    if out.exists():
        return
    hits = search(read_pages(ROOT / book.link_to_file))
    parts = chunks(hits)
    with ThreadPoolExecutor(8) as pool:
        answers = list(
            tqdm(
                pool.map(lambda c: ask(book, c), parts),
                total=len(parts),
                desc=book.title,
            )
        )
    input_tokens = sum(a["input_tokens"] for a in answers)
    output_tokens = sum(a["output_tokens"] for a in answers)
    result = {
        "book": book.title,
        "link_to_file": book.link_to_file,
        "model": MODEL,
        "search": {
            "group_words": GROUP_WORDS,
            "rule_words": RULE_WORDS,
            "min_rule_words": MIN_RULE_WORDS,
            "pages_kept": [
                {k: h[k] for k in ("page", "groups", "rule_words")} for h in hits
            ],
        },
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cost_usd": round(
            (input_tokens * PRICE_IN + output_tokens * PRICE_OUT) / 1e6, 4
        ),
        "extracted_rules": [rule for a in answers for rule in a["rules"]],
    }
    out.write_text(json.dumps(result, ensure_ascii=False, indent=1))
    print(
        f"{book.title}: {len(hits)} pages kept, {len(result['extracted_rules'])} rules, ${result['cost_usd']}"
    )


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for book in read_books():
        if book.link_to_file:
            extract(book)


if __name__ == "__main__":
    main()
