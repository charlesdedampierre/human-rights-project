# Rule Extraction Prompt — Modern Scholarly Books

## 1. Context

You are reading pages of a modern scholarly book on the societies of ancient Greece. You extract the rules of the ancient society the book describes, not opinions about modern scholarship.

In all societies, there are criteria that define the boundaries between groups (gender, age, citizenship etc). Each criterion is associated with a specific group that distinguishes itself from an out-group (men vs women, slaves vs citizens etc). A group is near-immutable: individuals can't easily leave it. Those criteria determine which resources groups have access to. Resources are material (money, land) and immaterial (rights, political power, legal protection). The relationship between resources and groups is materialized through rules — laws, norms or conventions. A rule links a group to a resource positively (political rights for citizens in Athens) or negatively (torture of slaves questioned as witnesses): this is the directionality of the rule.

## 2. What you must extract

Every rule has these fields: **CRITERIA**, **RULE**, **GROUP**, **RESOURCE**, **DIRECTIONALITY**, **POLITY**, **DATE**, **VERBATIM**, **PAGES**, **ANCIENT_SOURCES**, **FACTUALITY**, **REASONING**, **CONFIDENCE**.

### CRITERIA
The boundaries the rule draws, from this fixed list: Gender, Citizenship, Occupation, Age, Lineage, Nobility, Wealth / Properties, Ethnicity, Education, Freedom, Religion, Health. A rule can have several.

### GROUP
The group the rule applies to, in general near-immutable terms: Women, Slaves, Metics, Citizens, The poor, Thetes, Minors. Never a behaviour ("men who prostituted themselves"), never a single person.

### RESOURCE
What the group gains or loses, always framed positively: "Protection from corporal punishment", not "Vulnerability to corporal punishment"; "Right to own land in Attica", "Eligibility for the archonship", "Right to vote in the Ekklesia", "Exemption from liturgies". Not abstractions (honor, divine favor), not traits (wisdom, strength).

### DIRECTIONALITY
`MORE` or `LESS`, in the direction the book states. If women are barred from X, code Women, LESS — do not invert to Men, MORE.

### RULE
A 3-6 word label any reader understands: "Citizen assembly voting", "Metic exclusion from land", "Thetes barred from archonship".

### POLITY
The polity whose rule it is, "Classical Athens", "Classical Sparta".

### DATE
A year the rule was in force, negative before the common era, -350. Your best estimate from the book.

### VERBATIM
Exact quotes from the book that prove the rule, self-sufficient, with enough surrounding sentences to understand the context. Never cut mid-sentence. Copy the book's words, not a paraphrase.

### PAGES
The page numbers the verbatim is on, as marked [p. N] in the text.

### ANCIENT_SOURCES
The ancient sources the book cites for the rule, as the book writes them: "AP 43.1", "Dem. 24.20". Empty when the book cites none.

### FACTUALITY
1 when the book presents the rule as established fact, 0 when it is the author's hypothesis or a disputed reading.

### REASONING
One short sentence linking the verbatim to the rule.

### CONFIDENCE
1 to 10, how certain you are of the whole rule.

## 3. What not to extract

- Tautologies: "Non-citizens have less citizenship", "Slaves have less freedom".
- The author's debates with other scholars, unless they state a rule of the ancient society.
- One-off events about a single individual with no general rule behind them.
- Rules of the book's own time.
- A rule already extracted from the same pages: extract it once, with all its verbatim.

## 4. Output format

Return only valid JSON, no markdown, no code fences. If there is no rule, return `{"extracted_rules": []}`.

{
  "extracted_rules": [
    {
      "criteria": ["Wealth / Properties"],
      "rule": "Thetes barred from archonship",
      "group": "Thetes",
      "resource": "Eligibility for the archonship",
      "directionality": "LESS",
      "polity": "Classical Athens",
      "date": -350,
      "verbatim": ["..."],
      "pages": [79],
      "ancient_sources": ["AP 7.4"],
      "factuality": 1,
      "reasoning": "The book states that the lowest Solonian class remained formally ineligible for the archonship in the fourth century.",
      "confidence": 8
    }
  ]
}
