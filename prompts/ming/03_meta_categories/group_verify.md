# Check group membership

Each item gives a group label from a Ming primary source (1368–1644), one rule that uses it, and the group it was
assigned to. Answer whether EVERY person the label refers to belongs to the assigned group.

- "yes": all people in the label are members of the assigned group (the label may be narrower than the group).
- "no": some or all people in the label are not members: the label is broader (officials of any rank put under
  ministers), mixes other people in (households, staff, relatives, commoners), names relatives of the group rather
  than the group itself, or names a different status.
- "unsure": you cannot tell.

Relations matter: "sons of military officers" belongs to "Son or descendant of military officer", not to
"Military officer". An attribute in brackets narrows the group: "Official (non-jinshi)" means officials without a
jinshi degree.

## Answer

JSON only, one entry per item, with the id given:

```json
{"items": [{"id": "...", "member": "yes", "reason": "at most 10 words"}]}
```
