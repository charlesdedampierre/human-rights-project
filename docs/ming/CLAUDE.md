# ming-human-rights — notes for Claude

- Same schema as the Greek pilot (the greeks use case): criterion, in-group/out-group, resource (7 types by
  materiality: Bodily autonomy, Legal standing, Material wealth, Education, Political power, Honor,
  Religious standing), rule, direction (+/-), verbatim, reasoning, confidence.
- Extra fields for secondary sources: cited primary source, date/period the rule applies to
  (early 1368-1435 / mid 1435-1567 / late 1567-1644), region, claim type (stated rule vs interpretation).
- Extraction model: most capable DeepSeek model at run time (record exact model ID, temperature 0).
- Every verbatim must pass `tools/ming/book-verbatim` `verify` (exact match ignoring typography). Never repair quotes by hand.
- Books are in copyright: keep them in data/ming/books/ (gitignored), publish only short verbatims (1-3 sentences).
- Priors to compare against: data/ming/expected/. Hasse diagram task: docs/ming/hasse_diagram.md.

## Python environment
Always run project code inside a virtual environment: `scripts/ming/setup_venv.sh` installs the root `requirements.txt` into the root `.venv` and executes the Ming notebooks (data-only rights tables and Hasse diagrams, written to `figures/ming/data-*.png` and `data/ming/extracted/`).
