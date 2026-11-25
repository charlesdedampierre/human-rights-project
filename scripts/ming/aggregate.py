import json, glob, os, csv, itertools, collections
D=os.path.dirname(os.path.abspath(__file__))
rules=[]
for f in sorted(glob.glob(f"{D}/out/*.verified.json")):
    for r in json.load(open(f)):
        if r.get("verified"): rules.append(r)
print("verified rules:", len(rules))
cnt=collections.Counter(r["main_group"] for r in rules); print(cnt)
RIGHTS=["Office","Exams","No beating","No corvee","Leave register","Own property","Sue in court","Marry commoners","Wear silk","Stipend","Palace power"]
net=collections.defaultdict(int); n=collections.defaultdict(int)
for r in rules:
    if r["right"] in RIGHTS and r["main_group"]!="Other":
        k=(r["main_group"],r["right"]); net[k]+= 1 if r["direction"]=="+" else -1; n[k]+=1
groups=sorted({g for g,_ in net})
mat={g:{x:(None if (g,x) not in n else (1 if net[(g,x)]>0 else 0)) for x in RIGHTS} for g in groups}
json.dump({"net":{f"{g}|{x}":v for (g,x),v in net.items()},"n":{f"{g}|{x}":v for (g,x),v in n.items()},"mat":mat},open(f"{D}/matrix.json","w"),indent=1)
for g in groups: print(g, {x:(net[(g,x)],n[(g,x)]) for x in RIGHTS if (g,x) in n})
# order on known cells: A<=B if every right A holds, B holds (unknown in B counts as not held), and A has a known cell
held={g:{x for x in RIGHTS if mat[g][x]==1} for g in groups}
leq=lambda a,b: held[a]<=held[b]
covers=[]
for a,b in itertools.permutations(groups,2):
    if leq(a,b) and not leq(b,a):
        if not any(leq(a,c) and not leq(c,a) and leq(c,b) and not leq(b,c) for c in groups if c not in(a,b)):
            covers.append((b,a))
print("held:",held); print("covers (upper>lower):",covers)
with open(f"{D}/rules_all.csv","w",newline="") as f:
    w=csv.DictWriter(f,fieldnames=["source","rule","group","main_group","criterion","resource","resource_type","right","direction","period","cited_primary_source","claim_type","verbatim"],extrasaction="ignore"); w.writeheader(); w.writerows(rules)
