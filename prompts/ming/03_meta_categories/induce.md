# Meta-categories: induce

You are given every distinct **{field}** label that was extracted, with open wording, from rules about social
status in Ming China (1368–1644). A rule says that a group of people gets more or less of a resource because of
who they are. Each line is `count<TAB>label`. The count is how many rules use that label.

{field_definition}

Propose the meta-categories that best organise these labels:

- Between {k_min} and {k_max} categories, as the labels require. Do not force a fixed number.
- Base the categories on what the labels actually contain. Do not import a ready-made scheme.
- The categories must not overlap: a historian should be able to put any label in exactly one of them.
- Use short names (1–4 words) and a one-sentence definition saying what belongs in each.
- Give 3–6 labels from the list as examples for each category.
- Do not create an "Other" category. It is added automatically for labels that fit none of yours.

Answer with JSON only:

```json
{"categories": [{"name": "...", "definition": "...", "examples": ["...", "..."]}]}
```
