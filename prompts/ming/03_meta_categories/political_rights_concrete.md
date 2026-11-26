# Political rules: the concrete right at stake

You classify rules extracted from Ming primary sources (1368–1644) about political power. A political right is
access to a resource that is general (it concerns a broad category of people or posts, not one privilege) and
persistent (once gained or lost, it holds for a long part of a person's life). For each rule give:

1. **right**: the one right at stake, copied exactly from the list below, or "None" when the rule does not open
   or close access to such a resource. Use "None" for duties and obligations (must attend court, must recommend
   candidates), exemptions (from evaluation, mourning leave, labour), procedures (who reviews an appointment,
   timing of transfers), one-off favours, tribute missions and their frequency, ceremonial details, and anything
   too vague to name a resource.
   Also "None" for a CONDITION on a right the group already holds: a rule that only limits where, in which post,
   when or until what age the group exercises it (officials may not serve in their home province, may not take
   office during mourning, retire at seventy, may not be transferred out) is not a denial of the right.
   Also "None" for a rule triggered by a passing state (mourning, leave, illness) or by an act (a crime, a merit).
2. **held**: 1 if the rule grants, allows or confirms the right for the group; 0 if it bars the group from the
   right as such ("eunuchs may not hold civil office", "clerks may not be promoted to high office"). A bar on high
   posts above a rank is a denial of the right to hold high office.
3. **reason**: at most 12 words.

## Rights

Office and careers
- **Right to hold office**: be appointed to or keep a civil post, at any level.
- **Right to hold high office**: be appointed or promoted to high posts (capital ministries, Hanlin, censorate,
  grand secretariat, rank 4 and above). A rule that bars promotion beyond a level denies this right; ordinary
  promotion within a career with no named level is "None".
- **Right to hold clerical office**: be eligible to serve as a clerk or functionary.
- **Right to recommend others for office**: sponsor, recommend or nominate candidates for posts.
- **Right to serve in the palace**: hold a post or service inside the palace or the imperial household.

Education and examinations
- **Right to enter a government school**: be admitted to a county or prefectural school or the National University.
- **Right to sit the examinations**: sit the civil or military examinations.
- **Right to a degree or examination quota**: receive a degree, a pass, or a reserved share of the examination quota.

Inheritance and titles
- **Right to inherit office or rank**: succeed to a father's or relative's post or rank.
- **Right to office for one's son (yin)**: a son or kin gets office, rank or a school place through one's own rank.
- **Right to a noble title**: be enfeoffed, hold or inherit a noble, princely or heir title and its seal.
- **Right to an estate or stipend**: receive the fief, land grant, annual stipend or salary attached to a title or status.
- **Right to honorary titles for one's family**: patents and honorary ranks conferred on one's parents, wife or ancestors.

Command and authority
- **Right to hold military office**: be appointed to a military post.
- **Right to command troops**: lead, command or keep armed forces.
- **Right to govern**: govern people, issue orders, levy taxes or labour, administer a territory or an agency.
- **Right to take part in state deliberation**: join court debates, policy deliberation, or act as regent.
- **Right to judge and punish**: hear cases, arrest, judge or punish others.
- **Right to impeach and investigate officials**: impeach, investigate, inspect or evaluate officials.
- **Right to self-rule**: rule one's own people or territory (native chieftains, tribes).
- **Right to local leadership**: serve as village elder, li head, tithing head or tax captain over one's neighbours.
- **Right to staff, guards and servants**: keep official staff, guards, escorts or servants assigned by the state.

Voice before the throne
- **Right to address the throne**: submit memorials or petitions, speak on state affairs.
- **Right of audience at court**: attend court, be received by the emperor or empress.

Status and protection
- **Right to official seals and insignia**: hold the seal, tablet, regalia or insignia of an office or title.
- **Right to court rank, dress and precedence**: wear the robes of a rank, take a place in court order and ceremony.
- **Right to state honours and posthumous titles**: receive honours, posthumous titles or state sacrifices for oneself.
- **Right to protection from dismissal**: not to be removed, impeached or demoted without due procedure.
- **Right to judicial privilege**: special trial, deliberation before punishment, or commuted penalties because of one's status.
- **Right to move freely**: leave one's fief, post or place of residence, travel to the capital.
- **Right to retire with rank and pension**: retire keeping one's rank, salary or a pension.

## Answer

JSON only, one entry per rule, with the id given:

```json
{"rules": [{"id": "...", "right": "...", "held": 1, "reason": "..."}]}
```
