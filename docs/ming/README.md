# ming-human-rights

Second polity of the "Human rights in deep time" project (after Ancient Greece, the `greeks` use case of this repository).
Goal: extract rules (group x resource x direction + verbatim) for Ming China (1368-1644) from modern
historians' books and open-access articles, then compare with the expected rules and Hasse diagram.

Planning doc (sources, expected rules, expected rights by group, expected Hasse diagram, method):
https://claude.ai/artifact/Ph1DepuCKXQmp6gK3bSRYR

## Layout
```
data/ming/books/             EPUB/PDF of the historians' books and articles (gitignored)
data/ming/sources.csv        Shortlist of books and open-access articles (tier, open access, groups covered)
data/ming/expected/          Our priors: expected_rules.csv, rights_by_group.csv (12 groups x 11 rights)
data/ming/extracted/         Pipeline outputs (rules JSON/CSV)
docs/ming/hasse_diagram.md   Instructions for Claude Code to build the Hasse diagram from extracted rules
scripts/ming/                Extraction + analysis scripts
notebooks/ming/              Rights tables and studies; figures written to figures/ming/
tools/ming/book-verbatim -> ~/Desktop/book-verbatim (verbatim-quote search/verify tool, linked)
```

## Ask questions to a book (book-verbatim app, on this project's books)
```bash
scripts/ming/run_book_verbatim.sh   # opens http://localhost:8765 listing the PDFs/EPUBs in data/ming/books/
```
CLI equivalent (from tools/ming/book-verbatim):
```bash
cd tools/ming/book-verbatim
.venv/bin/python src/cli.py search "../../../data/ming/books/BOOK.epub" "mean people" "jianmin"
.venv/bin/python src/cli.py verify "../../../data/ming/books/BOOK.epub" queries/x.json --out outputs/x.md
```
`verify` is also step 4 of the extraction pipeline: every LLM-extracted verbatim must match the book text.
