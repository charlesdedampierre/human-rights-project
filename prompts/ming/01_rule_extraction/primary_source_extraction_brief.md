# Ming rule extraction brief: primary sources

How rules are read from a Ming primary source itself, such as the Great Ming Code, the Da Ming huidian or the Ming
shilu, rather than from a modern article about it. Groups, rights and criteria are left open: write them as the
text gives them. Grouping them into meta-groups and right categories is a second step, done by topic modelling.

## Input / output

- Input: `data/ming/works/texts/<key>__<source>.txt`, the downloaded text of the work. It is usually Classical
  Chinese (see `data/ming/works/versions/<key>.json` for its edition and coverage).
- Output: `data/ming/extracted/by_work/<key>.json`, an object `{"rules": [...]}`.

## What counts as a rule

A rule says that a **group** of people in Ming China gets **more or less of a resource** (a right, a protection,
a privilege, a duty, a punishment) **because of who they are**. Examples: "Commoners may not own slaves",
"Military households cannot leave the military register", "Degree holders are exempt from corvée".

- Only Ming China (1368–1644).
- One rule per (group, resource, direction). If a passage gives the same rule for two groups in opposite
  directions (officials may, commoners may not), write two rules.
- Include what the text states (laws, statutes, sub-statutes, edicts, lineage rules) and, in narrative sources,
  what people did when the text presents it as a pattern (practice).
- Prefer quality to quantity. No duplicates.

## Fields of a rule (all strings)

| field | what |
|---|---|
| `group_as_in_text` | the group exactly as the text names it, in the text's language, "奴婢", "雇工人", "軍戶" |
| `group` | the group in plain English, as specific as the text makes it: "bondservants", "hired labourers on contract", "military households". Free text: no fixed list, do not merge the group into a broader category |
| `criterion` | in a few words, the boundary that sets this group apart from the others in the rule: "legal servitude", "household registration", "gender". Free text: no fixed list |
| `rule` | 3–8 word label a lay reader understands, "Commoners forbidden to own slaves" |
| `right` | the right or duty at stake in plain English, as specific as the text makes it: "exemption from corvée", "right to sue the household head". Free text: no fixed list |
| `resource` | what is gained or lost, lower case, "ownership of slaves" |
| `resource_type` | one of: Bodily autonomy, Legal standing, Material wealth, Education, Political power, Honor, Religious standing |
| `direction` | `+` the group gets more, `−` (U+2212) the group gets less |
| `period` | early (1368–1435), mid (1435–1567), late (1567–1644), all Ming. Use the date the text gives for the rule (reign year of a statute or edict), else the date of the work |
| `claim_type` | stated rule, practice |
| `location_in_text` | where the rule is in the work, as the text divides it: juan and section heading, "卷二十 刑律 鬥毆 奴婢毆家長" |
| `verbatim` | **one to three consecutive sentences copied exactly from the text** that state the rule, in the text's language. Copy character for character; do not join pieces from different places, do not fix characters, do not paraphrase. A script checks that the verbatim occurs in the text: a rule whose verbatim is not found is dropped |
| `verbatim_english` | an English translation of the verbatim |
