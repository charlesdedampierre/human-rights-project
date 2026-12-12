# Prompts

Every prompt used to extract and classify rules, for both use cases, grouped by task. These files are **copies**:
the scripts still read their prompts from `scripts/greeks/classification/prompt/` (or have them inline). The
"Script" column says which one.

## Greeks (`greeks/`)

All scripts are in `scripts/greeks/classification/` and run through OpenRouter.

### 01 Rule extraction: reading rules out of a text

| File | What it does | Script | Model |
|---|---|---|---|
| `core_prompt_V1.md` | Current extraction prompt: rules from a Greek work, chunk by chunk | `classify_core_v1.py` | gemini-3-flash-preview |
| `prompt_V19.md` | Previous extraction prompt: rules as 10-variable tuples (criteria, group, resource, direction, verbatim…) | `classify_gemini_v19.py` | gemini-3-flash-preview |
| `prompt_V18.md` | Older extraction prompt | `classify_gemini_openrouter.py` | gemini-3-flash-preview |
| `prompt_book_rules.md` | Rules from modern scholarly history books | `extract_book_rules.py` | gemini-3-flash-preview |

### 02 Rule dimensions: scoring each extracted rule

| File | What it does | Script | Model |
|---|---|---|---|
| `dimension_prompt_V1.md` | The seven dimensions in one call (materiality, generality, persistence, immutability, contemporarity, fact vs opinion, tautology) | `classify_dimensions_v1.py` | gemini-3-flash-preview |
| `prompt_V19_immutability.md` | Group near-immutability | `classify_immutability_v19.py` | gemini-2.5-flash |
| `prompt_V19_materiality.md` | Resource materiality | `classify_materiality_v19.py` | gemini-2.5-flash |
| `prompt_V19_resource_generality.md` | Resource generality | `classify_resource_generality_v19.py` | gemini-2.5-flash |
| `prompt_V19_resource_persistence.md` | Resource persistence | `classify_resource_persistence_v19.py` | gemini-2.5-flash |
| `prompt_V19_secondary.md` | Group specificity and historical distance | `classify_secondary_v19.py` | gemini-2.5-flash |
| `prompt_V19_tautology.md` | Tautology | `classify_tautology_v19.py` | gemini-2.5-flash |
| `prompt_rule_criteria_from_text.md` | Criterion vector of a rule, grounded in the text | `classify_rule_criteria_from_text.py` | gemini-3-flash-preview |
| `contemporary.md` | Is the rule contemporary to its author? (inline in the script) | `classify_contemporary.py` | gemini-2.5-flash |
| `fact_opinion.md` | Is the verbatim a fact or an opinion? (inline in the script) | `classify_fact_opinion.py` | gemini-2.5-flash |

### 03 Groups: who the rule is about

| File | What it does | Script | Model |
|---|---|---|---|
| `prompt_group_criteria.md` | Group → rights-independent criteria | `classify_group_criteria.py` | gemini-3-flash-preview |
| `prompt_group_meta_V3.md` | Group meta-category (multi-label) | `classify_group_meta.py` | gemini-3-flash-preview |
| `prompt_group_meta_consolidated.md` | Group meta-category, at most one of seven | `classify_group_meta_consolidated.py` | gemini-3-flash-preview |
| `criterion.md` | Group name → exclusion criterion (inline in the script) | `classify_criterion.py` | gemini-2.5-flash |

### 04 Resources and rights: what the rule grants or denies

| File | What it does | Script | Model |
|---|---|---|---|
| `prompt_resource_type_V1.md` | Resource type, 8 meta-categories | `classify_resource_type.py` | gemini-3-flash-preview |
| `prompt_resource_meta_V3.md` | Resource meta-category, 39 canonical resources | `classify_resource_meta.py` | gemini-3-flash-preview |
| `prompt_resource_granular.md` | Granular right, independent of the group | `classify_resource_granular.py` | gemini-3-flash-preview |
| `prompt_right_category.md` | Right category, at most one per right | `classify_right_category.py` | gemini-3-flash-preview |

### 05 Polity, time and works

| File | What it does | Script | Model |
|---|---|---|---|
| `prompt_polity_time.md` | Polity and time reference of a rule | `classify_rule_polity_time.py` | gemini-3-flash-preview |
| `prompt_polity_time_V2.md` | Polity, time reference and date of a work | `classify_work_polity.py` | gemini-2.5-flash |
| `prompt_work_polity_time.md` | Polity, time and date range of a historian's work. The script appends extra instructions to this file. | `classify_work_polity_time.py`, `classify_pseudo_authors_polity_time.py` | gemini-3-flash-preview |
| `factuality_works.md` | 1–5 factuality score of a work (inline in the script) | `classify_factuality_works.py` | gemini-2.5-flash |

## Ming (`ming/`)

The Ming texts were read by Claude agents, one per article. Each agent was given a written brief instead of a
prompt run through a script.

| File | What it does | Original |
|---|---|---|
| `01_rule_extraction/extraction_brief.md` | How rules are read from a modern article on Ming China (used for batch 2) | `docs/ming/extraction_brief.md` |
| `01_rule_extraction/primary_source_extraction_brief.md` | New, not yet used: rules from the primary sources themselves, with open groups, rights and criteria for later topic modelling | written in `prompts/` |
| `03_meta_categories/induce.md` | Proposes meta-categories from all distinct group, right or rule labels | `scripts/ming/meta_categories.py induce` (gemini-3-flash-preview) |
| `03_meta_categories/assign.md` | Puts each label into one meta-category, or Other | `scripts/ming/meta_categories.py assign` (gemini-3-flash-preview) |
| `02_work_versions/work_versions_brief.md` | How a downloadable text of each cited primary work is found | `docs/ming/work_versions_brief.md` |

## Notes

- `prompt_V18.md`, `prompt_V19.md` and `prompt_polity_time_V2.md` were deleted in commit 7bbeb8f. They were
  recovered from the commit before it. The scripts that load them will fail until the files are restored.
- The six `classify_*_v19.py` dimension scripts load `prompt/prompt_V19_<x>.md`, but those files now live in
  `prompt/dimensions/`, so those paths are broken too.
- `classify_meta_category.py` loads `prompt_meta_category.md`, which has never been in the repository. It is not
  here.
- No prompt was found for the first Ming batch (7 articles, 163 rules).
