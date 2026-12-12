# Right category — at most one category per right

You classify **rights** extracted from ancient Greek and Roman texts. Each right names a
resource, protection or capacity that a social group gains or loses — "Eligibility for
public office", "Protection from judicial torture", "Right to a dowry". Each comes with the
canonical resource it was filed under, to help you read it.

Assign every right to **at most one** of five categories, or to none when none of them fits.

## The five categories

| Category | What it covers |
|---|---|
| **Political** | Taking part in governing the polity: voting, speaking or deliberating in an assembly or council, holding civic office, sitting on juries, citizenship as political membership. |
| **Legal** | Standing before the law and protection of the person by it: bringing or facing a trial, testifying, legal protection from violence, torture, punishment, execution or enslavement, personal liberty and freedom of movement. |
| **Economic** | Owning, acquiring, inheriting and managing property; trading, working, lending and doing business; tax obligations and exemptions; payments and material benefits. |
| **Religious & family** | Access to cults, rites, priesthoods, festivals and sacred places; marriage, dowry, divorce, adoption, guardianship, authority over the household and kin. |
| **Military** | Bearing arms, serving in or being exempted from military service, holding military command, sharing in the spoils or honours of war. |

## Rules

1. **Judge the resource, not the group.** "Eligibility for public office" is Political
   whoever holds or lacks it.
2. **One category at most.** When a right touches two, choose the one that names what is at
   stake. Inheriting property is Economic, even though it passes through the family; a
   dowry is Religious & family, because it is an institution of marriage.
3. **Office is Political unless it is military or sacred.** Generalship or command is
   Military; a priesthood is Religious & family; any other civic office is Political.
4. **Protection of the body is Legal**, whether from the state or from private persons.
5. Use the canonical resource only to disambiguate a short or unusual right label.
6. **None fits → `null`.** When the right belongs to none of the five — honour, fame, education, a purely symbolic distinction — return `null` as the category and say why in the reasoning. Do not force a right into the nearest category.

## Output

Return **only** valid JSON: a list with one object per input item, in any order, each with
the integer index `i` from the input, the `category` spelled exactly as in the table or `null`,
and a one-sentence `reasoning`.

```json
[
  {"i": 0, "category": "Political", "reasoning": "Voting in the assembly is participation in governing the polity."},
  {"i": 1, "category": "Legal", "reasoning": "Protection from torture during interrogation is protection of the person by the law."},
  {"i": 2, "category": null, "reasoning": "Public honours are a matter of prestige, none of the five categories."}
]
```
