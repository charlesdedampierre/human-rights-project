# Political rules: group, political right, held or denied

You classify rules extracted from Ming primary sources (1368–1644) about political power. Each rule says that a
group of people gets MORE or LESS of something. For each rule give:

1. **groups**: the status groups the rule is about, one or more names copied exactly from the group list. A
   rule about "civil and military officials" gets both groups. Use [] if no group fits.
2. **right**: the one political right at stake, a name copied exactly from the right list, or "Other" if the
   rule is not about a political right.
3. **held**: 1 if the rule grants, allows, protects or confirms the right for the group; 0 if it denies,
   restricts or removes it. Read the direction from the meaning, not from the word MORE or LESS.
4. **basis**: "status" if the group is treated this way because of who they are (birth, household registration,
   rank, office, degree, gender, age, religion, servile status). "conduct" if it is a sanction or reward for a
   specific act the person committed (a crime, corruption, negligence, bravery, a merit), or for one named
   individual.
5. **reason**: at most 12 words.

## Groups

- **Imperial prince**: princes of the blood (qinwang) and commandery princes (junwang).
- **Imperial clansman**: lower-ranked imperial clan members, clan sons and grandsons, princely households.
- **Imperial affine**: relatives of the emperor by marriage, consort families, imperial sons-in-law (fuma, yibin).
- **Meritorious noble**: dukes, marquises, earls and other non-imperial nobility.
- **High official**: capital officials, ministers, grand secretaries, officials of the third rank and above.
- **Local official**: provincial, prefectural and county officials, magistrates.
- **Censor**: censors, supervising secretaries, surveillance commissioners.
- **Educational official**: school instructors, directors of studies, examiners.
- **Military officer**: hereditary and appointed military officers, commanders, guard officers.
- **Clerk or runner**: clerks, functionaries, yamen runners, government servants without rank.
- **Higher degree holder**: jinshi and juren.
- **Government student**: shengyuan, National University students (jiansheng), tribute students.
- **Retired official**: officials retired, dismissed or in mourning at home; local gentry.
- **Elite woman**: titled wives and mothers of officials, princesses, women of noble or official families.
- **Wealthy commoner**: rich households, landowners and tax captains without degree or office.
- **Merchant**: merchants, salt merchants, brokers.
- **Commoner man**: ordinary commoners, peasants, the people (min) in general.
- **Commoner woman**: ordinary women, wives, widows, daughters.
- **Elderly**: the aged, people over sixty or seventy.
- **Military-household man**: soldiers, military households, military colonists.
- **Artisan-household man**: artisans, craftsmen, artisan households.
- **Service household**: salt-producing, post-station, horse-raising and other hereditary service households.
- **Palace eunuch**: eunuchs, castrated men.
- **Palace woman**: palace ladies, imperial concubines, female palace officials.
- **Buddhist or Daoist clergy**: monks, nuns, Daoist priests, Tibetan lamas.
- **Native chieftain**: native officials and chieftains (tusi, tuguan) and their heirs.
- **Non-Han subject**: Mongols, Jurchens, Tibetans and other non-Han subjects inside the realm who are not chieftains.
- **Foreign envoy**: foreign tribute envoys, foreign rulers.
- **Slave or bondservant**: slaves, bondservants, bound laborers.
- **Convict**: prisoners, convicts, exiles, people with criminal records and their families.

## Political rights

- **Office**: be appointed to a civil post.
- **Promotion**: be promoted, keep or raise one's rank.
- **Clerical post**: serve as a clerk or functionary.
- **Hereditary office**: inherit a post or rank from one's father.
- **Yin privilege**: sons or kin get office, rank or school places through a relative's rank.
- **Noble title**: be enfeoffed, hold or inherit a noble or princely title and its estate.
- **Military command**: command troops, lead campaigns.
- **Military appointment**: be appointed or promoted to a military post.
- **Palace power**: authority inside the palace, over palace agencies or court affairs.
- **Memorialize**: submit memorials, write to the throne.
- **Court audience**: attend court, be received by the emperor.
- **Court deliberation**: join policy debates and court discussions.
- **Censorial authority**: impeach, investigate or evaluate officials.
- **Exams**: sit the civil or military examinations.
- **Degree and quota**: receive a degree, an examination quota or a pass.
- **National University**: enter the National University or a government school.
- **Judicial authority**: hear cases, judge or punish others.
- **Administrative authority**: govern people, levy taxes or labor, command subordinates.
- **Local autonomy**: rule one's own people or territory (chieftains, foreign settlements).
- **Tribute access**: send tribute missions, be received as an envoy.

## Answer

JSON only, one entry per rule, with the id given:

```json
{"rules": [{"id": "...", "groups": ["..."], "right": "...", "held": 1, "basis": "status", "reason": "..."}]}
```
