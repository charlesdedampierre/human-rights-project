# Ming rule extraction brief

How rules are read from a modern article on Ming China (1368–1644). Used by Claude (one reader per article) on
2026-11-25 for the second batch of articles; the first batch (7 texts, 163 rules) follows the same columns.

## Input / output

- Input: `data/ming/books/texts/<key>.txt`, the article's full text (pdftotext).
- Output: `data/ming/extracted/by_text/<key>.json`, an object `{"rules": [...], "primary_sources": [...]}`.

## What counts as a rule

A rule says that a **group** of people in Ming China gets **more or less of a resource** (a right, a protection,
a privilege, a duty, a punishment) **because of who they are**. Examples: "Commoners may not own slaves",
"Military households cannot leave the military register", "Degree holders are exempt from corvée".

- Only Ming China (1368–1644). Skip rules about Yuan, Qing, Korea, Japan, England… unless the text says the same
  rule held under the Ming.
- One rule per (group, resource, direction). If a passage gives the same rule for two groups in opposite
  directions (officials may, commoners may not), write two rules.
- Include what the sources state (laws, statutes, lineage rules, edicts), what people actually did when the article
  documents it as a pattern (practice), and the author's own general claims about status (interpretation).
- Prefer quality to quantity: 10–40 rules for a typical article. No duplicates.

## Fields of a rule (all strings)

| field | what |
|---|---|
| `group_as_in_text` | the group in the article's words, lower case, "household workers (gugong)" |
| `group` | one of: Commoner man, Commoner woman, Commoner youth, Wealthy commoner, Degree-holding gentry, Imperial clansman, Military-household man, Slave or bondservant, Palace eunuch, Other (outside the ten groups). Officials and degree holders → Degree-holding gentry; merchants → Wealthy commoner if wealthy, else Commoner man; monks, courtesans, artisans, foreigners, tribal people → Other |
| `former_group` | one of: Commoners, Officials, Degree holders, Merchants, Women, Slaves/bondservants, Mean people, Military households, Imperial clan, Eunuchs, Other |
| `criterion` | the boundary the rule draws, one of: Occupation, Freedom, Lineage, Citizenship/Registration, Gender, Nobility, Education, Ethnicity, Age, Wealth, Religion |
| `rule` | 3–8 word label a lay reader understands, "Commoners forbidden to own slaves" |
| `right` | one of: Office, Exams, No beating, No corvee, Leave register, Own property, Sue in court, Marry commoners, Wear silk, Stipend, Palace power, Other |
| `resource` | what is gained or lost, lower case, "ownership of slaves" |
| `resource_type` | one of: Bodily autonomy, Legal standing, Material wealth, Education, Political power, Honor, Religious standing |
| `right_category` | one of: Political, Legal, Economic, Religious & family, Military |
| `direction` | `+` the group gets more, `−` (U+2212) the group gets less |
| `period` | early (1368–1435), mid (1435–1567), late (1567–1644), all Ming, late imperial (Ming and Qing together) |
| `claim_type` | stated rule, practice, interpretation |
| `source` | the article, "Surname Year" as given in the brief (e.g. "Fei 2012") |
| `cited_primary_source` | the primary source the article gives for this rule, "Title (year)", e.g. "Great Ming Code (1397)", "Da Ming huidian (1509; rev. 1587)", "Ming shilu (compiled reign by reign, 1418–1630s)". Several separated by "; ". Empty if the article names none for this passage. Reuse these existing forms when they fit: Great Ming Code (1397); Da Ming lü (1397); Da Ming huidian (1509; rev. 1587); Ming shi (1739); Ming shilu (compiled reign by reign, 1418–1630s); Ming Taizu shilu (1418); revised penal regulations (wenxing tiaoli) (1500; rev. 1550, 1585); Dagao wuchen (1388); Ming huiyao (1887) |
| `verbatim` | **one to three consecutive sentences copied exactly from the text** that state the rule. Copy character for character (keep the article's spelling and diacritics); do not join pieces from different places, do not fix typos, do not paraphrase. Skip footnote numbers that pdftotext glued to words only if the sentence reads wrongly; otherwise keep the text as is. A script checks that the verbatim occurs in the text: a rule whose verbatim is not found is dropped |

## Fields of a primary source

One entry per distinct primary source named in `cited_primary_source`:

`cited_as` (exactly as in the rules), `english_title`, `original_title` (pinyin and characters if the article gives
them), `kind` ("Law code", "Collected statutes", "Veritable records", "Local gazetteer", "Lineage instructions",
"Private notes", "Contracts"…), `date_as_written`, `date_type` ("Promulgation", "Publication", "Compilation period",
"Composition (approximate)"…), `period_covered` ("1368–1644: …"), `description` (1–2 plain sentences),
`authors` (list), `english_translation` (a published English translation if you know one for certain, else "").
