# Group labels: who exactly is in the group

You receive group labels extracted from Ming primary sources (1368–1644), each with one or two rules that use it.
A group must contain ONLY people who belong to it, and membership must be a lasting status (birth, household
registration, degree, rank, office held, sex, age, kinship, religion, servile status), never an act or a passing
state. Break each label into its members.

For each label give:

1. **keep**: false if the label is not a usable group. Then give **drop_reason**, one of:
   - "temporary": defined by a passing state or an act (on leave, in mourning, dismissed, demoted, deceased,
     newly appointed, who committed X, who do not attend court, serving in a post temporarily, accused, convicts).
   - "vague": no identifiable status (people, those concerned, fathers and sons, everyone, the realm).
   - "individual": one named person or family.
   - "unsure": you cannot tell who is meant. **If you are not sure, drop the label.**
2. **members**: if keep is true, one entry per distinct group the label names. "Censors and surveillance
   officials" gives two members. Each member has:
   - **core**: the status, copied exactly from the core list below.
   - **relation**: "" if the people ARE the core status. If they are relatives of it, one of: "son or descendant
     of", "wife of", "mother of", "daughter of", "kin of". "Sons of deceased military officers" is relation
     "son or descendant of", core "Military officer": they are not officers.
   - **attribute**: "" or one short lasting feature that narrows the core and may change its rights. Use these
     forms when they fit: "jinshi", "non-jinshi", "juren", "Hanlin origin", "rank 1-3", "rank 4-7", "rank 8-9",
     "hereditary", "appointed", "with imperial affinal kin", "from <region>", "over 70", "without heir". Leave it
     empty for evaluative or passing words (good, capable, upright, idle, new, many).

Never put a relative under the status of the person they are related to, never mix degree holders with
non-holders, and never place a broad label under a narrower core: "officials" (rank unknown) is "Official,
rank unspecified", not "High official".

## Core list

Imperial and noble
- **Crown prince**: the heir apparent.
- **Imperial prince**: prince of the blood (qinwang). Not his household, staff or sons.
- **Commandery prince**: junwang.
- **Imperial clansman**: lower-ranked clan members (generals, lieutenants of the imperial clan, clan members in general).
- **Princess**: daughters of the emperor or of princes.
- **Imperial son-in-law**: fuma, yibin.
- **Consort kin**: relatives of empresses and consorts (only when the label names them as a group).
- **Meritorious noble**: duke, marquis, earl.
- **Sage descendant**: descendants of Confucius, Mencius, Yan Hui, Zengzi, Zhu Xi and other sages, Duke Yansheng.

Officials (by office held)
- **Grand secretary**
- **Minister**: ministers, vice ministers, heads of the capital agencies.
- **Capital official**: mid and low capital officials (secretaries, bureau directors, Hanlin, court agencies).
- **Provincial official**: provincial administration, surveillance and military commissions, grand coordinators.
- **Local official**: prefects, magistrates and their assistants.
- **Censor**: censors, supervising secretaries, surveillance officials.
- **Educational official**: instructors, directors of studies, examiners.
- **Official, rank unspecified**: civil officials when the label gives no rank or post.
- **Military officer**: officers of the guards and battalions, commanders.
- **Clerk**: clerks and functionaries (li).
- **Yamen runner**: runners, servants of offices.
- **Palace eunuch**
- **Palace woman**: palace ladies, concubines, female palace officials.
- **Native chieftain**: tusi, tuguan, native officials.

Degree and school
- **Jinshi**
- **Juren**
- **Government student**: shengyuan.
- **National University student**: jiansheng, tribute students.
- **Examination candidate**: people allowed to sit exams, when the label says only that.

Subjects
- **Commoner**: ordinary people (min), peasants, people registered as commoners.
- **Commoner woman**
- **Elderly**
- **Wealthy household**: rich households, landlords, tax captains.
- **Merchant**: merchants, salt merchants, brokers.
- **Military household**: soldiers, military households, colonists.
- **Artisan household**
- **Service household**: salt, post-station, horse-raising and other hereditary service households.
- **Buddhist clergy**
- **Daoist clergy**
- **Non-Han subject**: Mongols, Jurchens, Muslims and other non-Han inside the realm.
- **Foreign ruler or envoy**
- **Slave or bondservant**

If no core fits, drop the label with "unsure". A household, office or establishment (princely households, government
offices) is not a group of people: drop it as "vague". "People from <region>" with no stated status are "Commoner" with
the region as attribute, unless the rule shows they are officials. Use the real region name, never "<region>".

## Answer

JSON only, one entry per label, with the id given:

```json
{"labels": [{"id": "...", "keep": true, "drop_reason": "", "members": [{"core": "...", "relation": "", "attribute": ""}]}]}
```
