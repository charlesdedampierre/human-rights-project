import csv, json, itertools, collections
RIGHTS=["Office","Exams","No beating","No corvee","Leave register","Own property","Sue in court","Marry commoners","Wear silk","Stipend","Palace power"]
EXP={"Officials":"11111111100","Degree holders":"01111111100","Imperial clan":"00110111110","Commoners":"01001111100",
"Merchants":"01001111000","Military households":"01000111100","Artisan households":"01000111100","Eunuchs":"00000100111",
"Women":"00000111000","Mean people":"00000110000","Slaves/bondservants":"00000000000"}
# rules excluded from the status matrix (offence penalties, obligations, lineage-specific, specific assets, officer-only)
EXCL={"Officers receiving gifts from nobles beaten and exiled","Deserting soldiers beaten sixty to hundred strokes",
"Useless men beaten, lose private bondservants","Lineage men beaten for disrespect in village","Officers' salaries cut and demoted for soldier desertions",
"Military exiles receive fewer rations","Old and infirm officers removed via evaluations","Officers' heirs must pass martial examinations to succeed",
"Equal grain ration for bondservants and degree holders","Top earners keep share as private property","Masters extort nubi's accumulated wealth",
"Only meritorious officials may own nubi","Commoners forbidden to own nubi","Laws restricted owning bondservants","Most lineage members barred from owning people",
"Military officers evaluated on archery, horsemanship, probity","Merit nobles staff upper military administration by descent","Commanders may petition posts for male relatives",
"Commanders receive land, preferably tax-free, and residences","Civilian legionnaires get corvée exemptions, barred from military register","Legionnaire labor exemptions limited to three members"}
net=collections.defaultdict(int); ev=collections.defaultdict(list)
for r in csv.DictReader(open("rules_all.csv")):
    if r["right"] in RIGHTS and r["main_group"] in EXP and r["rule"] not in EXCL:
        k=(r["main_group"],r["right"]); net[k]+=1 if r["direction"]=="+" else -1; ev[k].append(r["rule"])
upd={g:{x:int(b) for x,b in zip(RIGHTS,bits)} for g,bits in EXP.items()}
changes=[]
for (g,x),v in net.items():
    if v!=0:
        new=1 if v>0 else 0
        status="confirmed" if new==upd[g][x] else "changed"
        if status=="changed": changes.append((g,x,upd[g][x],new,ev[(g,x)]))
        upd[g][x]=new
    else: changes.append((g,x,upd[g][x],"conflicting",ev[(g,x)]))
held={g:{x for x in RIGHTS if upd[g][x]} for g in upd}
def lt(a,b): return held[a]<held[b]
covers=[(b,a) for a,b in itertools.permutations(upd,2) if lt(a,b) and not any(lt(a,c) and lt(c,b) for c in upd)]
ties=[(a,b) for a,b in itertools.combinations(upd,2) if held[a]==held[b]]
conf=sorted({k for k in net if net[k]!=0 and EXP[k[0]][RIGHTS.index(k[1])]==str(1 if net[k]>0 else 0)})
print("CHANGES:"); [print(" ",c) for c in changes]
print("CONFIRMED:",conf)
print("TIES:",ties); print("COVERS:"); [print(" ",c) for c in sorted(covers)]
for g in upd: print(g, sum(upd[g].values()), sorted(held[g]))
json.dump({"upd":upd,"covers":covers,"ties":ties,"changes":[c[:4] for c in changes]},open("hasse_extracted.json","w"),indent=1)
