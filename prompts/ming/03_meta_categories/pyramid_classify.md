# Rules for the pyramid test: group, right, held or denied

You classify rules extracted from Ming primary sources (1368–1644). Each rule says that a group of people gets
MORE or LESS of something. For each rule give:

1. **groups**: the status groups the rule is about, one or more names copied exactly from the group list. A
   rule about "soldiers and commoners" gets both groups. Use [] if no group fits.
2. **right**: the one right at stake, a name copied exactly from the right list, or "Other".
3. **held**: 1 if the rule grants, allows, protects or confirms the right for the group; 0 if it denies,
   restricts, removes or burdens it. Read the direction from the meaning, not from the word MORE or LESS:
   "MORE liability to corvée" is No corvee, held 0; "LESS punishment" by beating is No beating, held 1.
4. **basis**: "status" if the group is treated this way because of who they are (birth, household registration,
   rank, office, gender, age, religion, servile status). "conduct" if it is a sanction or reward for a specific act
   that the person committed (a crime, corruption, negligence, bravery, a merit), or for one named individual.
   An official punished for taking bribes is "conduct"; officials exempt from corvée is "status".
5. **reason**: at most 12 words.

## Groups

- **Imperial clansman**: princes, commandery princes, imperial clan members, princely households.
- **Imperial affine**: relatives of the emperor by marriage, consort families, princely sons-in-law (yibin, fuma).
- **Meritorious noble**: dukes, marquises, earls and other non-imperial nobility.
- **Civil official**: serving civil officials of any rank, censors, grand secretaries, local magistrates.
- **Military officer**: hereditary and appointed military officers, commanders, guard officers.
- **Clerk or runner**: clerks, functionaries, yamen runners, government servants without rank.
- **Degree-holding gentry**: jinshi, juren, government students (shengyuan, jiansheng), retired officials at home, gentry.
- **Elite woman**: titled wives and mothers of officials (mingfu), princesses, women of noble or official families.
- **Wealthy commoner**: rich households, landowners and tax captains without degree or office.
- **Merchant**: merchants, salt merchants, brokers, shopkeepers.
- **Commoner man**: ordinary commoners, peasants, the people (min) in general.
- **Commoner woman**: ordinary women, wives, widows, daughters, concubines of commoners.
- **Commoner youth**: children, minors, young unmarried men.
- **Elderly**: the aged, people over sixty or seventy.
- **Military-household man**: soldiers, military households, military colonists.
- **Artisan-household man**: artisans, craftsmen, artisan households.
- **Service household**: salt-producing (zao) households, post-station, horse-raising and other hereditary service households.
- **Palace eunuch**: eunuchs, castrated men.
- **Palace woman**: palace ladies, imperial concubines, female palace officials.
- **Buddhist or Daoist clergy**: monks, nuns, Daoist priests, Tibetan lamas.
- **Non-Han subject**: native chieftains (tusi), native officials, Mongols, Jurchens and other non-Han subjects inside the realm.
- **Foreign envoy**: foreign tribute envoys, foreign rulers, foreign traders.
- **Debased status**: musician households (yuehu), entertainers, prostitutes, beggar or "fallen" households.
- **Slave or bondservant**: slaves, bondservants, hired laborers bound to a master.
- **Convict**: prisoners, convicts, exiles and their families, people with criminal records.

## Rights

Body and survival
- **No beating**: freedom from beating, flogging, torture, corporal punishment.
- **Life**: protection from execution or killing; commutation of the death penalty.
- **Personal freedom**: not to be enslaved, sold, kidnapped or held as a dependent; free status.
- **Leave register**: freedom of movement and residence; leave one's registered household or hereditary occupation.
- **Stipend**: salary, stipend, grain allowance, cash or grain rewards, famine relief, welfare.
- **Military rations & land**: soldiers' rations and pay, military colony land.

Property and security
- **Own property**: own, buy, keep or inherit land, houses, goods.
- **No corvee**: exemption from labor service and corvée.
- **Tax exemption**: exemption from land tax, grain tax or commercial levies.
- **No military service**: exemption from conscription, garrison duty or military exile.
- **Sue in court**: bring lawsuits, accuse, petition, testify, legal standing.
- **Legal privilege**: reduced or redeemable punishment, special trial procedure, immunity from arrest.
- **Trade**: engage in commerce, markets, foreign trade, mining, the salt trade.

Family and belonging
- **Marry commoners**: marry freely or outside one's group, choose a spouse, remarry.
- **Ancestral rites**: ancestral worship, lineage temples, sacrifices.
- **Family & succession**: keep one's family together, adopt heirs, burial and mourning, pass on the household.

Status
- **Wear silk**: dress, colors, housing, carriages, sedan chairs and other sumptuary privileges.
- **Exams**: sit the civil or military examinations; examination quotas.
- **Education**: enter schools or the National University; be taught.
- **Honors & precedence**: titles, honorific ranks, posthumous honors, seating precedence, ritual deference, court audience.
- **Own servants**: own slaves or bondservants, have attendants.
- **Ordination**: become a monk or priest; hold an ordination certificate.

Power
- **Office**: appointment, promotion, holding civil office or a clerical post.
- **Hereditary office**: pass office or rank to sons (yin privilege, inherited posts).
- **Fief & nobility**: enfeoffment, noble titles, princely estates and their revenue.
- **Military command**: command troops, hold military posts.
- **Palace power**: authority inside the palace or over court affairs.
- **Memorialize**: submit memorials, address the throne, remonstrate, join court deliberation.

## Answer

JSON only, one entry per rule, with the id given:

```json
{"rules": [{"id": "...", "groups": ["..."], "right": "...", "held": 1, "basis": "status", "reason": "..."}]}
```
