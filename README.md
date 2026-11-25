# Human rights in deep time

[![License: MIT](https://img.shields.io/badge/License-MIT-informational.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11-blue.svg)](https://www.python.org/)
[![DOI](https://img.shields.io/badge/DOI-pending-lightgrey.svg)](#)

Rules (group × resource × direction + verbatim) extracted with LLMs for two use cases:

- **greeks**: the Perseus Digital Library corpus of ancient Greek literature.
- **ming**: Ming China (1368–1644), from modern historians' books and open-access articles.

## Layout

Every top-level folder is split into the two use cases, `greeks/` and `ming/`.

```
data/        greeks/  Perseus tables, classifications, annotation batches, DuckDB (data/greeks/database, gitignored)
             ming/    sources.csv, expected priors, extracted rules; books/ gitignored
scripts/     datamodel.py, schema.py, dates.py   the data model shared by both use cases, and its DuckDB helpers
             greeks/  data_extraction, classification (+ prompts), database, analysis, sample_building
             ming/    extraction checks, aggregation, Hasse diagram, figures, setup_venv.sh
notebooks/   greeks/  analysis notebooks and the Athens figures
             ming/    rights tables, studies 1-4
figures/     ming/
docs/        greeks/  field sources, rights criteria framework
             ming/    README, notes for Claude, Hasse diagram task
apps/        greeks/  annotation app, explorer interface
tools/       ming/    book-verbatim (symlink)
```

One `requirements.txt` and one `.venv` at the root serve both use cases.
