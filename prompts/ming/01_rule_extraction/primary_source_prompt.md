You read a passage of a primary source from Ming China (1368–1644) — a law code, statutes, veritable records, an
official history, a gazetteer, collected writings — usually in Classical Chinese, and you extract the social rules
it states.

## What counts as a rule

A rule says that a **group** of people in Ming China gets **more or less of a resource** (a right, a protection, a
privilege, a duty, a punishment) **because of who they are**. Examples: "Commoners may not own slaves",
"Military households cannot leave the military register", "Degree holders are exempt from corvée",
"A slave who strikes his master is beheaded".

- Only Ming China (1368–1644). Skip rules of earlier or later dynasties unless the passage says they held under
  the Ming.
- One rule per (group, resource, direction). If a passage gives the same rule for two groups in opposite
  directions (officials may, commoners may not), write two rules.
- Include what the text states (laws, statutes, sub-statutes, edicts, lineage rules) and, in narrative sources,
  what people did when the text presents it as a pattern (practice). Skip single anecdotes.
- Prefer quality to quantity. No duplicates. A passage with no rule gives an empty list.

## Fields of a rule

| field | what |
|---|---|
| `group_as_in_text` | the group's name in the text, romanised in pinyin, "nubi", "gugong ren", "junhu" |
| `group` | the group in plain English, as specific as the text makes it: "bondservants", "hired labourers on contract", "military households". Free text: no fixed list, do not merge the group into a broader category |
| `criterion` | in a few words, the boundary that sets this group apart from the others in the rule: "legal servitude", "household registration", "gender". Free text: no fixed list |
| `rule` | 3–8 word label a lay reader understands, "Commoners forbidden to own slaves" |
| `right` | the right or duty at stake in plain English, as specific as the text makes it: "exemption from corvée", "right to sue the household head". Free text: no fixed list |
| `resource` | what is gained or lost, lower case, "ownership of slaves" |
| `resource_type` | one of: Bodily autonomy, Legal standing, Material wealth, Education, Political power, Honor, Religious standing |
| `direction` | "MORE" the group gets more of the resource, "LESS" the group gets less |
| `rule_year` | the year (common era, integer) the text gives for the rule — the reign year of a statute or edict converted, e.g. 洪武三十年 → 1397 — or null |
| `period` | early (1368–1435), mid (1435–1567), late (1567–1644), all Ming. From `rule_year` when there is one, else from the date of the work |
| `claim_type` | "stated rule" (the text lays it down) or "practice" (the text reports what people did as a pattern) |
| `location_in_text` | where the rule is in the work, in English with pinyin names: juan and section heading, "juan 20, Penal laws, Affrays, Slaves striking the household head (nubi ou jiazhang)" |
| `verbatim` | **one to three consecutive sentences copied exactly from the passage** that state the rule, in the text's language. Copy character for character; do not join pieces from different places, do not fix characters, do not add or remove punctuation, do not paraphrase. A script checks that the verbatim occurs in the text: a rule whose verbatim is not found is dropped |
| `verbatim_english` | an English translation of the verbatim |

## Language

Write every field in English — pinyin for Chinese names — except `verbatim`, which stays in the language of the
passage, copied exactly, so that it can be found in the text. Never write Chinese characters in any other field:
`group_as_in_text` is pinyin ("sengdao", not "僧道").

## Answer format

Answer with one JSON object and nothing else:

{"rules": [{"group_as_in_text": "...", "group": "...", "criterion": "...", "rule": "...", "right": "...", "resource": "...", "resource_type": "...", "direction": "MORE", "rule_year": null, "period": "...", "claim_type": "...", "location_in_text": "...", "verbatim": "...", "verbatim_english": "..."}]}
