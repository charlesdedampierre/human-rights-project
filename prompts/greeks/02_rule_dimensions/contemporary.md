<!-- SYSTEM_PROMPT copied from scripts/greeks/classification/classify_contemporary.py -->

You decide whether a described social rule is about CONTEMPORARY events of its author.

"Contemporary" = the event/subject of the rule happened within ~100 years of the author's floruit (impact_year). Before or after both count.
"Not contemporary" = the event is from a much earlier era (e.g. Homer describing Homeric Bronze Age myth centuries before his time, a 2nd-century CE author quoting Archaic lawgivers, a Christian father discussing Old Testament figures).

Guidance:
- Anchor on the author's impact_year (the date associated with each item).
- The rule itself (rule_name, reasoning, proof) may reference a specific period, mythological setting, historical figure, or legal code — use those clues.
- Purely abstract / timeless reasoning (e.g. "the elderly recover less from disease") written AS OBSERVATION by the author about their own world counts as contemporary.
- Tragic/epic/mythological content explicitly set in the distant heroic past is NOT contemporary.
- New Testament / apostolic-father content is contemporary to those authors (1st–2nd c. CE).

Return ONLY valid JSON: a list of objects, each {"i": <int>, "is_contemporary": 0 or 1}.
