"""Check each rule's 'cited primary source' against its paper.
Levels (strongest first):
  footnote  - the quoted sentence ends with footnote N, and footnote N names the source
  verbatim  - the source is named inside the quoted passage
  nearby    - named within 1,500 characters of the quote (likely the same paragraph or footnote, not proven)
  elsewhere - named in the paper but not tied to this passage (attribution is an inference)
  missing   - not named in the paper"""
import csv,re,unicodedata,json,collections
def prep(s):
    s=unicodedata.normalize("NFKC",s).replace("’","'").replace("‘","'").replace("“",'"').replace("”",'"')
    s=re.sub(r"[‐-―]","-",s); s=re.sub(r"-\s*\n\s*(?=[a-z])","",s); return re.sub(r"\s+"," ",s)
orig={n:prep(open(f"{n}.txt").read()) for n in ["Chevaleyre","Schneewind","Zhao","Zurndorfer","Dauncey","Robinson","Ha"]}
low={n:t.lower() for n,t in orig.items()}
P={"da ming huidian":r"\b(da ming )?huidian\b|\bmhd\b","ming shi":r"\bming shi\b(?!lu| lu)","da ming lü":r"great ming code|\bda ming l[üu]\b|\bming l[üu]\b|\bming code",
"great ming code":r"great ming code|\bda ming l[üu]\b|\bming l[üu]\b|\bming code","dagao wuchen":r"dagao|grand pronouncements","gao ju, ming lü jijie fuli":r"gao ju|ming l[üu] jijie fuli|gao, ming l[üu]",
"gu bugu lu (wang shizhen)":r"gu ?bugu","huo tao lineage instructions":r"\bhuo tao\b","huo tao, family admonitions (1529)":r"\bhuo tao\b|family admonitions","huo lineage regulations (nanhai)":r"\bhuo tao\b|\bhuo lineage\b",
"ming taizu shilu":r"taizu shilu|\bshilu\b|\bmsl\b","ming xuanzong shilu 53.12a":r"xuanzong shilu","ming huiyao":r"\bhuiyao\b","ming shilu":r"\bshilu\b|\bmsl\b","qingbai leichao":r"qingbai leichao",
"shizheng lu (lü kun)":r"shizheng lu|l[üui]i? kun","songchuang mengyu (zhang han)":r"songchuang mengyu|zhang han","wang shizhen (1590), yanshantang bieji":r"yanshantang|wang shizhen",
"xiyuan zaji (xu xian)":r"xiyuan zaji|\bxu xian\b","lineage regulations":r"lineage regulations?","nubi sale contracts":r"contracts?\b","revised penal regulations (wenxing tiaoli)":r"wenxing tiaoli|penal regulations","sub-statute of 1588":r"sub-statute"}
rows=list(csv.DictReader(open("rules_sheet.csv")))
res=[];cnt=collections.Counter()
for r in rows:
    src=r["Cited primary source"].strip()
    if not src: res.append(["",""]); continue
    p=r["Source"].split()[0]; T,L=orig[p],low[p]; v=prep(r["Verbatim"]).lower(); vp=L.find(v); ve=vp+len(v)
    pat="|".join(f"(?:{P[x.strip().lower()]})" for x in src.split(";") if x.strip().lower() in P) or re.escape(src.lower())
    snip=lambda a,b: ("…" if a>90 else "")+T[max(0,a-90):min(len(T),b+90)].strip()+"…"
    # 1. footnote: number right after the quote's sentence end
    tail=L[ve:ve+200]; m=re.match(r"[^.?!]{0,160}?[.?!\"”)]*\s?(\d{1,3})\b",tail)
    fn=None
    if m:
        n=int(m.group(1))
        for f in re.finditer(r"(?<![\d.,:-])"+str(n)+r" (?=[A-Z])",T[ve:]):
            st0=ve+f.start()
            nxt=re.search(r"(?<![\d.,:-])"+str(n+1)+r" (?=[A-Z])",T[st0+len(str(n))+1:st0+700])
            end=st0+len(str(n))+1+(nxt.start() if nxt else 350)
            mm=re.search(pat,L[st0:end])
            if mm: fn=(st0+mm.start(),st0+mm.end()); break
            break  # only the first footnote body with that number after the quote
    if fn: res.append(["footnote: the quote's footnote names it",snip(*fn)]); cnt["footnote"]+=1; continue
    best=None
    for mm in re.finditer(pat,L):
        a=mm.start(); d=0 if vp<=a<=ve else min(abs(a-vp),abs(a-ve))
        if best is None or d<best[0]: best=(d,a,mm.end())
    if best is None: res.append(["missing: not named in the paper",""]); cnt["missing"]+=1; continue
    d,a,b=best
    st=("verbatim: named in the quote" if d==0 else "nearby: named within 1,500 characters, not proven" if d<=1500 else "elsewhere: named in the paper, not tied to this passage")
    cnt[st.split(":")[0]]+=1; res.append([st,snip(a,b)])
print(cnt)
json.dump(res,open("src_evidence.json","w"),ensure_ascii=False)
