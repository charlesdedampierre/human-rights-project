# Group labels: criteria values and immutability

You receive group labels extracted from Ming primary sources (1368–1644), each with one or two rules that use it.
A group is defined only by the values it takes on the fixed criteria below. Code each label.

1. **several_groups**: true if the label names several different groups that do not share their criteria values
   ("officials and commoners", "clerks and soldiers", "princes and civil officials"). Two names for one group
   ("censors and supervising secretaries") are not several groups.
2. **temporary**: true if the label is defined by a passing state or a single act: in mourning, on leave, newly
   appointed, awaiting posting, sick for now, dismissed, demoted, who did X, serving temporarily, accused.
   Being past an age, holding a degree once passed, and being convicted are NOT temporary.
3. **uncovered**: every feature of the label that is of a kind none of the criteria can express, in a few words
   each. A label with an uncovered feature is dropped. Uncovered features are: a moral or personal quality (good,
   virtuous, righteous, capable, upright), a function or duty (responsible, redundant, unable to handle affairs, who
   do not attend court), a count (with four or more sons), an act or event (punished before 1425, degraded,
   deceased, surrendered in a given year), a vague reference (subordinate offices, local authorities).
   NOT uncovered: a finer value of a listed criterion. A particular office, directorate or post (Directorate of
   Ceremonial, judicial officials, grand secretariat, nine chief ministers, head of the Hanlin Academy) is covered by
   Occupation or office: code the nearest listed value. A particular country or people (Hami, Oirat, Japan, raw
   Tibetans) is covered by Citizenship or Main ethnicity. A particular temple, a degree class (second-class
   graduates), a tax role (grain tax captains: wealthy) are covered the same way. Empty list when the criteria
   express the whole label; words that add nothing ("all", "the") are not features.
4. **immutability**: how easily a member can leave the group, 1 (at will or soon) to 5 (impossible). Sex, birth,
   lineage, kinship role, ethnicity, native place, age past a threshold, a conviction, a degree once passed,
   castration: 5. Hereditary status (household registration, noble title, servile status, legal caste): 4. Holding
   an office, an occupation, a rank, residence: 3. Wealth: 2. A passing state: 1.
5. **criteria**: for each criterion, the value the label states, or "" when the label says nothing about it. Fill
   only what the label states; do not guess. Use the listed values when one fits, otherwise a short value in the
   same style.

## Criteria and values

- **Gender**: "male", "female".
- **Age**: "under 15", "under 20", "over 60", "over 70", "over 80".
- **Health**: "disabled", "infirm".
- **Bodily condition**: "castrated", "tattooed", "mutilated".
- **Main ethnicity**: "Han", "non-Han" (Mongols, Jurchens, Tibetans, Miao, semu, Muslims and other peoples).
- **Lineage**: the family one is born into: "imperial clan", "consort family", "sage descendant" (Confucius,
  Mencius, Yan Hui, Zengzi, Zhu Xi), "meritorious family", or for relatives of a status "family of X" where X is an
  office or a title ("family of military officer", "family of prince", "family of official").
- **Kinship role**: "eldest legitimate son", "legitimate son", "concubine-born son", "adopted son", "son"
  (unspecified), "grandson or descendant", "brother or nephew", "wife", "concubine", "daughter", "kin" (other).
- **Marital status**: "married", "widow", "chaste widow", "unmarried".
- **Freedom**: "slave or bondservant".
- **Legal caste**: "good people (liangmin)", "mean people (jianmin)".
- **Criminal record**: "convicted".
- **Citizenship**: "subject", "foreigner" (rulers, envoys and peoples outside the realm; do not code their country
  as native place).
- **Household registration**: "commoner household", "military household", "artisan household", "service household"
  (salt, post-station, horse-raising).
- **Political origin**: "surrendered", "former Yuan".
- **Nobility**: "crown prince", "prince" (qinwang), "commandery prince", "imperial clansman", "princess",
  "imperial son-in-law", "noble" (duke, marquis, earl).
- **Official rank**: "rank 1-3", "rank 4-7", "rank 8-9", "unranked".
- **Occupation or office**: "civil official" (post not stated), "grand secretary", "minister", "capital official",
  "provincial official", "local official", "censor", "educational official", "military officer", "soldier",
  "clerk or runner", "palace eunuch", "palace woman", "native chieftain", "envoy", "merchant", "artisan",
  "physician or astronomer", "farmer", "village elder".
- **Education**: "jinshi", "juren", "government student" (shengyuan), "National University student" (jiansheng,
  tribute student), "non-jinshi", "Hanlin", "examination candidate", "no degree".
- **Merit or honours**: "ennobled for merit", "honoured".
- **Proximity to the throne**: "palace staff", "imperial household".
- **Wealth / Property**: "wealthy", "landowner", "poor".
- **Native place**: the registered province or region of a subject: "Zhejiang", "Jiangxi", "Suzhou", "north",
  "south", "Yunnan", ….
- **Residence**: "capital", "frontier", "native domain".
- **Religion**: "Buddhist clergy", "Daoist clergy".
- **Orthodoxy**: "heterodox sect".
- **Literacy, language**: "literate", "illiterate".

## Answer

JSON only, one entry per label, with the id given. Include every criterion key, empty when not stated:

```json
{"labels": [{"id": "...", "several_groups": false, "temporary": false, "uncovered": [], "immutability": 5,
  "criteria": {"Gender": "", "Age": "", "Health": "", "Bodily condition": "", "Main ethnicity": "", "Lineage": "",
               "Kinship role": "", "Marital status": "", "Freedom": "", "Legal caste": "", "Criminal record": "",
               "Citizenship": "", "Household registration": "", "Political origin": "", "Nobility": "",
               "Official rank": "", "Occupation or office": "", "Education": "", "Merit or honours": "",
               "Proximity to the throne": "", "Wealth / Property": "", "Native place": "", "Residence": "",
               "Religion": "", "Orthodoxy": "", "Literacy, language": ""}}]}
```
