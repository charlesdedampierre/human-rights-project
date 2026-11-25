"""Verify that each rule's verbatim appears in the source text (typography-insensitive).
Usage: python3 verify.py <Name>  -> checks out/<Name>.json against <Name>.txt, prints report, writes out/<Name>.verified.json"""
import json, re, sys, unicodedata, os
D = os.path.dirname(os.path.abspath(__file__))
def norm(s):
    s = unicodedata.normalize("NFKC", s)
    s = s.replace("’","'").replace("‘","'").replace("“",'"').replace("”",'"')
    s = re.sub(r"[‐-―]", "-", s)
    s = re.sub(r"-\s*\n\s*(?=[a-z])", "", s)
    s = re.sub(r"\s+", " ", s).lower().strip()
    return s
name = sys.argv[1]
text = norm(open(f"{D}/{name}.txt").read())
rules = json.load(open(f"{D}/out/{name}.json"))
ok = 0
for r in rules:
    v = norm(r.get("verbatim",""))
    r["verified"] = bool(v) and v in text
    ok += r["verified"]
    if not r["verified"]:
        print("NOT FOUND:", r.get("verbatim","")[:160])
json.dump(rules, open(f"{D}/out/{name}.verified.json","w"), ensure_ascii=False, indent=1)
print(f"{name}: {ok}/{len(rules)} verified")
