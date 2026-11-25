#!/usr/bin/env python3
"""Ming rights figure: Overall + one Hasse panel per right category.

Adapted from the Greek pilot's notebooks/athens-rights-figures/generate_figures.py
(same covering() order maths, same type_panel() renderer). Difference: the Greek
model derives rights from criteria; here each group's rights come directly from
the group x rights matrix (expected table updated with the 163 extracted rules,
see data/extracted/hasse_extracted.json), plus 3 rights added for the category
panels from extracted evidence (rule numbers in comments).

Node size is uniform: Ming population shares per group are not yet estimated.
Run: python3 ming_figures.py   (needs rsvg-convert)
"""
import json, math, os, shutil, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
INK, GREY, LINE, EDGE = "#111111", "#7d7d7d", "#7d7d7d", "#9a9a9a"
FS = 14
FONT = "Helvetica Neue, Helvetica, Arial, sans-serif"

TYPES = ["Political", "Legal", "Economic", "Religious & family", "Military"]
# Groups defined by fixed criteria (respectable status, sex, age, register, degree, wealth, imperial descent, eunuch).
# Group x rights matrix and the signed evidence (+/- rule numbers) are in rights_matrix_new_groups.json.
_here = os.path.dirname(os.path.abspath(__file__))
_mpath = next(p for p in [os.environ.get("MING_MATRIX", "/nonexistent"), os.path.join(_here, "..", "..", "data", "ming", "extracted", "rights_matrix_new_groups.json"),
                          os.path.join(_here, "rights_matrix_new_groups.json"), os.path.join(_here, "newmatrix.json")] if os.path.exists(p))
_D = json.load(open(_mpath))
RIGHTS = [(c, r) for c, rs in _D["CATS"] for r in rs]
GROUPS = _D["G"]
SPLIT = {"Degree-holding gentry": ["Degree-holding", "gentry"], "Imperial clansman": ["Imperial", "clansman"],
         "Military-household man": ["Military-", "household man"], "Wealthy commoner": ["Wealthy", "commoner"],
         "Commoner man": ["Commoner", "man"], "Artisan-household man": ["Artisan-", "household man"],
         "Commoner youth": ["Commoner", "youth"], "Commoner woman": ["Commoner", "woman"],
         "Palace eunuch": ["Palace", "eunuch"], "Slave or bondservant": ["Slave or", "bondservant"]}
def has(g, r):
    return bool(_D["M"][g][[x for _, x in RIGHTS].index(r)])
def rights_of_type(t=None):
    return [i for i, (c, _) in enumerate(RIGHTS) if t is None or c == t]
def hmap_for(idxs):
    return {g: frozenset(i for i in idxs if has(g, RIGHTS[i][1])) for g in GROUPS}

def covering(items, hmap):
    """covering pairs (upper, lower) of the ⊆-order on hmap[item]."""
    e = []
    for lo in items:
        for hi in items:
            if hmap[lo] < hmap[hi] and not any(
                n not in (lo, hi) and hmap[lo] < hmap[n] < hmap[hi] for n in items
            ):
                e.append((hi, lo))
    return e


def levels_from_top(items, edges):
    """longest-path layer from the maxima (0 = top)."""
    parents = {i: [] for i in items}
    for hi, lo in edges:
        parents[lo].append(hi)
    lvl, changed = {i: 0 for i in items}, True
    while changed:
        changed = False
        for i in items:
            for p in parents[i]:
                if lvl[p] + 1 > lvl[i]:
                    lvl[i] = lvl[p] + 1
                    changed = True
    return lvl


# ============================================================ SVG HELPERS ====
def svg(w, h, body, vx=0, vy=0):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{h:.0f}" '
        f'viewBox="{vx} {vy} {w:.0f} {h:.0f}" font-family="{FONT}" fill="{INK}">\n'
        f'<rect x="{vx}" y="{vy}" width="{w:.0f}" height="{h:.0f}" fill="#fff"/>\n'
        f"{body}\n</svg>\n"
    )


def node(cx, cy, r, lines, fs=11.5, stroke=1.5, bold=False):
    out = [
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="#f0f0f0" '
        f'stroke="{INK}" stroke-width="{stroke}"/>'
    ]
    fw = ' font-weight="700"' if bold else ""
    ly = cy + r + 12
    for ln in lines:
        wln = len(ln) * fs * 0.56
        out.append(
            f'<rect x="{cx-wln/2:.1f}" y="{ly-fs+1.5:.1f}" width="{wln:.1f}" '
            f'height="{fs:.0f}" fill="#fff"/>'
        )
        out.append(
            f'<text x="{cx:.1f}" y="{ly:.1f}" font-size="{fs}"{fw} '
            f'text-anchor="middle">{ln}</text>'
        )
        ly += fs + 1
    return "\n".join(out)


def line(p, q, pos, bow=0.0):
    (x1, y1), (x2, y2) = pos[p], pos[q]
    if bow:
        cx, cy = (x1 + x2) / 2 + bow, (y1 + y2) / 2
        return (
            f'<path d="M {x1:.1f} {y1:.1f} Q {cx:.1f} {cy:.1f} {x2:.1f} {y2:.1f}" '
            f'fill="none" stroke="{LINE}" stroke-width="1"/>'
        )
    return (
        f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
        f'stroke="{LINE}" stroke-width="1"/>'
    )


# ================================================= per-type Hasse renderer ====
def type_panel(gx, top, title, items, hmap, radius, split, vs, xs_gap, hy_off=34, bold=False):
    """Greek type_panel, with each level's height set by its tallest label (merged nodes list several groups)."""
    counts = sorted({len(hmap[n]) for n in items}, reverse=True)
    lvl = {c: i for i, c in enumerate(counts)}
    by = {}
    for n in items:
        by.setdefault(lvl[len(hmap[n])], []).append(n)
    maxk = max(len(v) for v in by.values())
    pw = max((maxk - 1) * xs_gap, 0) + 150
    cx = gx + pw / 2 - 20
    ys, y = {}, top
    for L in range(len(counts)):
        ys[L] = y
        ns = by[L]
        rmax = max(radius(n) for n in ns)
        lab = max(len(split(n)) for n in ns)
        y += max(vs, 2 * rmax + 18 + (FS + 2) * lab + 40)
    pos = {}
    for L, ns in by.items():
        k = len(ns)
        for i, n in enumerate(ns):
            pos[n] = (cx + (i - (k - 1) / 2) * xs_gap, ys[L])
    body = [f'<text x="{cx:.1f}" y="{top-hy_off:.0f}" font-size="20" font-weight="700" '
            f'text-anchor="middle">{title.replace("&","&amp;")}</text>']
    nlvl = {n: lvl[len(hmap[n])] for n in items}
    for hi, lo in covering(items, hmap):
        bow = 0.0
        if abs(pos[hi][0] - pos[lo][0]) < 1.0 and nlvl[lo] - nlvl[hi] >= 2:
            if any(n not in (hi, lo) and nlvl[hi] < nlvl[n] < nlvl[lo]
                   and abs(pos[n][0] - pos[hi][0]) < radius(n) + 60 for n in items):
                bow = 70 + 6 * (nlvl[lo] - nlvl[hi])
        body.append(line(hi, lo, pos, bow=bow))
    for n in items:
        body.append(node(*pos[n], radius(n), split(n), fs=FS, stroke=1.6, bold=bold))
    return "\n".join(body), gx + pw + 40, y


def classes(hm):
    """merge groups with identical right-sets into one node (ties of the order)."""
    by = {}
    for g in GROUPS:
        by.setdefault(hm[g], []).append(g)
    names, cmap, lines = [], {}, {}
    for rs, gs in by.items():
        n = " = ".join(gs)
        names.append(n); cmap[n] = rs
        lines[n] = [ln for g in gs for ln in ([g.replace("Slaves/bondservants", "Slaves")] if len(gs) > 1 else SPLIT[g])]
    return names, cmap, lines, {n: len(n.split(" = ")) for n in names}

def figure():
    """Two rows of three panels: All rights, Political, Legal / Economic, Religious & family, Military."""
    rows = [["All rights", "Political", "Legal"], ["Economic", "Religious & family", "Military"]]
    parts, top, W = [], 96, 0
    for row in rows:
        x, ybot = 40, top
        for t in row:
            hm = hmap_for(rights_of_type(None if t == "All rights" else t))
            s, x, yb = type_panel(x, top, t, GROUPS, hm, radius=lambda n: 9.0,
                                  split=lambda n: SPLIT[n], vs=96, xs_gap=96)
            parts.append(s); ybot = max(ybot, yb)
        W = max(W, x); top = ybot + 40
    H = top + 40
    ly = H - 30
    leg = [f'<line x1="60" y1="{ly-26}" x2="{W-60}" y2="{ly-26}" stroke="#ededed" stroke-width="1"/>',
           f'<text x="60" y="{ly}" font-size="11" fill="{GREY}">vertical position = number of rights the group holds within the panel (higher = more) · '
           'an edge joins a group to one directly above whose rights include all of its own · groups with identical rights sit side by side at the same level</text>',
           f'<text x="60" y="{ly+16}" font-size="11" fill="{GREY}">Ming China (1368–1644): ten groups defined by fixed criteria, rights from 163 rules extracted from 7 open-access texts · node size uniform (population shares not yet estimated)</text>']
    return svg(W, H + 10, "\n".join(parts) + "\n" + "\n".join(leg))

OUT = os.environ.get("MING_FIG_DIR", HERE)
def render(name, markup):
    sp = os.path.join(OUT, name + ".svg")
    open(sp, "w").write(markup)
    png = os.path.join(OUT, name + ".png")
    if shutil.which("rsvg-convert"):
        subprocess.run(["rsvg-convert", "-z", "2", sp, "-o", png], check=True)
    else:
        import cairosvg
        cairosvg.svg2png(url=sp, write_to=png, scale=2)
    print("wrote", name)

def dot_panel(t):
    """Greek fig2 approach: groups ranked in tiers by #rights, Graphviz places x and routes long edges."""
    hm = hmap_for(rights_of_type(None if t == "All rights" else t))
    count = {n: len(hm[n]) for n in GROUPS}
    edges = covering(GROUPS, hm)
    ID = {n: f"g{i}" for i, n in enumerate(GROUPS)}
    rid = {v: k for k, v in ID.items()}
    tiers = sorted({count[n] for n in GROUPS}, reverse=True)
    anc = {c: f"a{c}" for c in tiers}
    dot = ["digraph G {", "rankdir=TB; splines=true;", "nodesep=0.55; ranksep=0.55;",
           'node [shape=box, fixedsize=true, width=1.35, height=0.8, label=""];', 'edge [headclip=false, tailclip=false];']
    dot += [f"{anc[c]} [style=invis, width=0.01, height=0.01];" for c in tiers]
    dot.append(" -> ".join(anc[c] for c in tiers) + " [style=invis];")
    for c in tiers:
        dot.append("{rank=same; " + anc[c] + "; " + "; ".join(ID[n] for n in GROUPS if count[n] == c) + ";}")
    for hi, lo in edges:
        dot.append(f"{ID[hi]} -> {ID[lo]} [arrowhead=none];")
    dot.append("}")
    plain = subprocess.run(["dot", "-Tplain"], input="\n".join(dot), capture_output=True, text=True, check=True).stdout
    pos, gh, gw, epts = {}, 0.0, 0.0, []
    for ln in plain.splitlines():
        q = ln.split()
        if q[0] == "graph":
            gw, gh = float(q[2]), float(q[3])
        elif q[0] == "node" and q[1] in rid:
            pos[rid[q[1]]] = (float(q[2]), float(q[3]))
        elif q[0] == "edge" and q[1] in rid and q[2] in rid:
            n = int(q[3]); epts.append([(float(q[4 + 2 * i]), float(q[5 + 2 * i])) for i in range(n)])
    SC, PX, PY = 100.0, 40, 90
    X = lambda x: PX + x * SC
    Y = lambda y: PY + (gh - y) * SC - 20
    body = [f'<text x="{X(gw/2):.0f}" y="40" font-size="20" font-weight="700" text-anchor="middle">{t}</text>']
    for pts in epts:
        d = f"M {X(pts[0][0]):.1f} {Y(pts[0][1]):.1f}"
        i = 1
        while i + 2 < len(pts):
            d += f" C {X(pts[i][0]):.1f} {Y(pts[i][1]):.1f} {X(pts[i+1][0]):.1f} {Y(pts[i+1][1]):.1f} {X(pts[i+2][0]):.1f} {Y(pts[i+2][1]):.1f}"
            i += 3
        body.append(f'<path d="{d}" fill="none" stroke="{EDGE}" stroke-width="1.3"/>')
    for n in GROUPS:
        body.append(node(X(pos[n][0]), Y(pos[n][1]), 12.0, SPLIT[n], fs=FS, stroke=1.6))
    return svg(X(gw) + PX, Y(0) + 40, "\n".join(body))

def single(t):
    hm = hmap_for(rights_of_type(None if t == "All rights" else t))
    body, x, yb = type_panel(30, 70, t, GROUPS, hm, radius=lambda n: 12.0,
                             split=lambda n: SPLIT[n], vs=110, xs_gap=124, hy_off=40)
    return svg(x - 10, yb + 10, body)

if __name__ == "__main__":
    for t in ["All rights"] + TYPES:
        slug = t.lower().replace(" & ", "-").replace(" ", "-")
        render("ming-rights-" + slug, dot_panel(t) if t == "All rights" else single(t))
    render("ming-rights-by-category", figure())
