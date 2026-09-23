# Analysis of exckusion criteria Ancient Greek Literature

[![License: MIT](https://img.shields.io/badge/License-MIT-informational.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11-blue.svg)](https://www.python.org/)
[![DOI](https://img.shields.io/badge/DOI-pending-lightgrey.svg)](#)

LLM extraction and annotation of the Perseus Digital Library corpus of ancient Greek literature.

## Layout

```
data/
  full-text-data/    Raw plain-text extraction (gitignored for size)
  clean/             Processed, analysis-ready tables
  annotation/        Manual annotation batches
scripts/
  data_extraction/   Perseus XML, public-domain translations, Wikidata and Cultura → raw tables
  classification/    LLM classifiers (Gemini via OpenRouter) and their prompts in prompt/
  database/          Data models and loaders that build data/database/human_rights.duckdb
  analysis/          Analysis tables and figures
  sample_building/   Annotation sample builders and the annotation app
analysis_notebooks/  Jupyter notebooks (01 – 12)
```
