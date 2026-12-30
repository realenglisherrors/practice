#!/usr/bin/env python3
"""site_look.py: give one page the realenglisherrors.com look, and a homework page its Short / Long switch.
Usage: python3 site_look.py page.html [more.html ...]   (works anywhere: repo, Cowork, claude.ai sandbox)
Generated from restyle.py (the repo runs restyle.py over src/exercises on every build.sh)."""

import glob, math, re, sys

KEEP_WEEKS = 14  # the one place for how long a page stays (student page and finished Fix File)


def through_preply(st):
    """Pays through Preply: no codes and no thank-yous (Bianca, Dec 29, 2026: "preply people don't count"). Anna is on the Real English Errors cycle but pays there too."""
    return (st.get("platform") or "").lower() == "preply" or "preply" in ((st.get("payment") or {}).get("via") or "").lower()
START, END = "<!--ree-site-look-->", "<!--/ree-site-look-->"
LOOK_URL = "https://realenglisherrors.github.io/practice/look.css"
FONT = '<link href="https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700;800&display=swap" rel="stylesheet">'


def _look(name="look.css"):
    """look.css: beside this script in the repo, otherwise the live one (so this script also works in the skill sandbox)."""
    import os, urllib.request
    try:
        return open(os.path.join(os.path.dirname(os.path.abspath(__file__)), name), encoding="utf-8").read()
    except OSError:
        return urllib.request.urlopen(LOOK_URL.replace("look.css", name), timeout=20).read().decode()


LOOK = {}


def look_links(name="look.css"):
    """The shared look (colours, light and dark mode, shapes): the live look.css, and a copy that is switched on only if it can't load.
    name: "look2.css" for a student's own page with the new look."""
    if name not in LOOK:
        LOOK[name] = re.sub(r"/\*.*?\*/\s*", "", _look(name), flags=re.S).strip()
    return (f'<style id="ree-look-copy" media="not all">\n{LOOK[name]}\n</style>\n'
            f'<link rel="stylesheet" href="{LOOK_URL.replace("look.css", name)}" onerror="document.getElementById(\'ree-look-copy\').media=\'all\'">')


def kind(s):
    """What this page is, for look.css. The page's own colour names tell: every homework and Fix File is made from the same two templates."""
    k = ["page"]
    if "--on-accent:" in s and "--accent-soft:" in s:
        k.append("homework")
        if "#FF7AAC" in s:
            k.append("preply")
    elif "--tint:" in s and "--surface:" in s:
        k.append("fixfile")
    elif "prefers-color-scheme" not in s and "Ready for class?" not in s and ":root{" in s:
        k.append("old")
    if "--display:" in s:
        k.append("cards")
    return " ".join(k)


def mark_kind(s, k):
    s = re.sub(r'(<html\b[^>]*?) data-ree="[^"]*"', r"\1", s, count=1)
    if not re.search(r"<html\b", s):  # a few old practice pages start without the tag: the look block sets it (see site_look)
        return s
    return re.sub(r"<html\b", f'<html data-ree="{k}"', s, count=1)


SKIP = ()
LEN_START, LEN_END = "/*ree-len*/", "/*/ree-len*/"
LEN_JS = LEN_START + r"""
(function(){
  var key="ree-len-"+(DATA.config.storageKey||"x"), mode="long";
  var cardPages=DATA.pages.filter(function(p){return p.type==="lessons"&&!/^your sentences/i.test(p.title);});
  var hasLong=cardPages.some(function(p){return (p.blocks||[]).some(function(b){return b.kind!=="pron"&&b.tasks&&b.tasks.length;});})
    ||cardPages.some(function(p){return (p.blocks||[]).some(function(b){return b.kind==="pron"&&((b.examples||[]).length>2||(b.items||[]).some(function(i){return (i.examples||[]).length>2;}));});});
  if(!hasLong) return;
  try{mode=localStorage.getItem(key)||"long";}catch(e){}
  /* minutes for each version, same weights as the top bar (box = its mins or 1, reading tick 3, other tick 0.3, tap or rating 0.35); counted before Short strips the card prompts */
  var E=(function(){
    var t=0, cut=0;
    function boxes(ts){ var s=0; (ts||[]).forEach(function(k){ s+=(k.mins||1); }); return s; }
    DATA.pages.forEach(function(p){
      if(p.type==="lessons"){
        var card=cardPages.indexOf(p)>-1;
        (p.blocks||[]).forEach(function(b){
          if(b.items){ b.items.forEach(function(i){ if(i.practice&&i.tasks&&i.tasks.length) t+=boxes(i.tasks); }); }
          else if(b.practice&&b.tasks&&b.tasks.length){ var m=boxes(b.tasks); t+=m; if(card&&b.kind!=="pron") cut+=m; }
          if(b.aloud) t+=(b.rate?0.35:0.3);
        });
      } else {
        if(p.type==="fill") (p.items||[]).forEach(function(q){ t+=0.35*(q.blanks||[]).length; });
        if(p.type==="fixit") t+=0.35*(p.items||[]).length;
        if(p.type==="choose"){ (p.items||[]).forEach(function(q){ t+=0.35*(q.slots||[]).length; }); if(p.aloud) t+=0.3; }
        if(p.type==="reading"&&p.tick) t+=3;
        if(p.practice&&p.tasks&&p.tasks.length) t+=boxes(p.tasks);
      }
    });
    return {long:Math.max(1,Math.ceil(t)), short:Math.max(1,Math.ceil(t-cut))};
  })();
  if(mode==="short"){
    cardPages.forEach(function(p){
      (p.blocks||[]).forEach(function(b){
        if(b.kind==="pron"){ if(b.examples) b.examples=b.examples.slice(0,2); (b.items||[]).forEach(function(i){ if(i.examples) i.examples=i.examples.slice(0,2); }); }
        else { delete b.practice; delete b.tasks; }
      });
      if(/^grammar/i.test(p.title)&&p.lede) p.lede="Read the correction and the rule. You'll practice them in the next pages.";
      else if(/^vocab/i.test(p.title)&&p.lede) p.lede="Read each card. You'll practice every one of them in the next pages.";
    });
  }
  var host=document.querySelector(".top-inner"); if(!host) return;
  var w=document.createElement("div"); w.className="lenswitch"; w.setAttribute("role","group"); w.setAttribute("aria-label","Homework length");
  [["short","Short · ~"+E.short+" min"],["long","Long · ~"+E.long+" min"]].forEach(function(o){
    var b=document.createElement("button"); b.type="button"; b.textContent=o[1]; b.setAttribute("aria-pressed",String(mode===o[0]));
    b.onclick=function(){ if(mode===o[0]) return; try{localStorage.setItem(key,o[0]);}catch(e){} location.reload(); };
    w.appendChild(b);
  });
  host.appendChild(w);
})();
""" + LEN_END

# the transparent vertical logo (logo-vertical-transparent.png), so the homework header matches the site and Fix Files.
# Read from the repo when it's there, otherwise from the live site (so this script also works in the skill sandbox).
def _logo():
    import base64, os, urllib.request
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo-vertical-transparent.png")
    try:
        data = open(here, "rb").read()
    except OSError:
        data = urllib.request.urlopen("https://realenglisherrors.github.io/practice/logo-vertical-transparent.png", timeout=20).read()
    return "data:image/png;base64," + base64.b64encode(data).decode()


LOGO = None


def _get_logo():
    global LOGO
    LOGO = LOGO or _logo()
    return LOGO


# Older homework pages opened with a bare logo picture (the "sticker"), a date and a heading. Give them the same blue header band
# (transparent logo, eyebrow, heading, date) as the newer pages. No "Due" pill: these are past weeks. Safe to run twice.
HERO_START, HERO_END = "/*hw-hero-legacy*/", "/*end hw-hero-legacy*/"
HERO_CSS = HERO_START + """
.hw-hero{position:relative;overflow:hidden;background:#3C518A;color:#fff;border-radius:16px;margin:0 0 18px;display:grid;grid-template-columns:minmax(0,118px) minmax(0,1fr);gap:16px;align-items:center;padding:16px}
.hw-hero::before{content:"";position:absolute;right:-180px;top:-200px;width:460px;height:460px;border-radius:50%;background:radial-gradient(circle,rgba(217,174,74,.28),rgba(217,174,74,0) 65%);pointer-events:none}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]) .hw-hero{background:#24305A}}
:root[data-theme="dark"] .hw-hero{background:#24305A}
.hw-logo{position:relative;display:block;width:100%;height:auto;border-radius:0;box-shadow:none}
.hw-text{position:relative;min-width:0}
.hw-eye{margin:0 0 6px;font-family:"Montserrat","Helvetica Neue",Arial,sans-serif;font-weight:700;font-size:11.5px;letter-spacing:.15em;color:#D9AE4A}
.hw-hero h1{position:relative;color:#fff;font-size:26px;line-height:1.12;margin:0 0 10px}
.hw-hero .date{position:relative;color:#DFE4F4;font-size:14.5px;margin:0}
@media (max-width:360px){.hw-hero{grid-template-columns:minmax(0,92px) minmax(0,1fr);gap:12px;padding:14px}.hw-hero h1{font-size:23px}}
""" + HERO_END
_OLD_HERO = re.compile(r'<img class="brand-logo" src="data:image/png;base64,[A-Za-z0-9+/=]+" alt="([^"]*)">\s*<p class="date">Week \$\{C\.week\}, \$\{C\.date\}</p>\s*<h1>Your homework, \$\{C\.student\}</h1>')


def upgrade_header(s):
    if ".hw-hero{" in s:  # already has the band styles (newer pages carry their own; upgraded pages carry ours)
        return s
    if _OLD_HERO.search(s):
        s = _OLD_HERO.sub(lambda m: ('<header class="hw-hero"><img class="hw-logo" src="' + _get_logo() + '" alt="' + m.group(1) + '">'
                     '<div class="hw-text"><p class="hw-eye">${C.student.toUpperCase()}\'S HOMEWORK</p>'
                     '<h1>Your homework, ${C.student}</h1><p class="date">Week ${C.week}, ${C.date}</p></div></header>'), s, count=1)
    if 'class="hw-hero"' in s:
        s = s.replace("</head>", "<style>" + HERO_CSS + "</style>\n</head>", 1)
    return s


# --- fix-marks: highlight the changed words in correction cards (Bianca, Nov 26, 2026) ---
FX_JS = r'''
/* fix-marks: highlight the words that changed in a correction (was -> now) */
function fxMark(was,now){
  if(!was||!now||/[<>]/.test(now)) return now||"";
  const norm=w=>w.toLowerCase().replace(/[^a-z0-9'’]/g,"");
  const a=String(was).replace(/<[^>]*>/g,"").split(/\s+/).filter(Boolean).map(norm), bw=String(now).split(/(\s+)/);
  const b=bw.filter(t=>!/^\s+$/.test(t)&&t!==""), bn=b.map(norm);
  const n=a.length,m=b.length,L=Array.from({length:n+1},()=>new Array(m+1).fill(0));
  for(let i=n-1;i>=0;i--)for(let j=m-1;j>=0;j--)L[i][j]=a[i]&&a[i]===bn[j]?L[i+1][j+1]+1:Math.max(L[i+1][j],L[i][j+1]);
  const keep=new Array(m).fill(false);let i=0,j=0;
  while(i<n&&j<m){ if(a[i]&&a[i]===bn[j]){keep[j]=true;i++;j++;} else if(L[i+1][j]>=L[i][j+1]) i++; else j++; }
  const wasW=String(was).replace(/<[^>]*>/g,"").split(/\s+/).filter(Boolean);
  let k=0; return bw.map(t=>{ if(/^\s+$/.test(t)||t==="") return t; const idx=k++;
    if(keep[idx]||/^\[|\]$/.test(t)||!bn[idx]) return t;
    const ap=t.search(/['’]/);   /* contraction: it'll -> it'd marks only 'd */
    if(ap>0&&wasW.some(w=>w.toLowerCase().slice(0,ap+1).replace("’","'")===t.toLowerCase().slice(0,ap+1).replace("’","'")))
      return t.slice(0,ap)+`<mark class="fx">${t.slice(ap)}</mark>`;
    return `<mark class="fx">${t}</mark>`; }).join("");
}
'''
FX_CSS = '<style id="fix-marks">.edit .now mark.fx{background:var(--fx,#FFF1B8);color:inherit;padding:0 3px;margin:0 -1px;border-radius:4px;-webkit-box-decoration-break:clone;box-decoration-break:clone}</style>'
OLD = '<span class="now">${b.now}</span>'
NEW = '<span class="now">${fxMark(b.was,b.now)}</span>'


def fix_marks(s):
    """Homework pages: highlight the changed words in every correction card. Safe to run twice."""
    if OLD not in s or 'function fxMark' in s:
        return s
    s = s.replace(OLD, NEW)
    i = s.find('const DATA = {')
    s = s[:i] + FX_JS.strip() + '\n' + s[i:]
    return s.replace('</head>', FX_CSS + '</head>', 1)


# --- the floor and ceiling chart (Bianca, Dec 28, 2026): for now only on the student's own page, new look ---
# Gold = "your ceiling" (everything worked on), blue = "your new floor" (used naturally). Made from the numbers every homework already carries
# (progress.history: [week, worked on, used naturally]), so no homework has to be written differently. Colours and shapes are in look.css.
# Homework pages keep the bar chart for now (see CLAUDE.md, "One student at a time").

def progress_of(s):
    """The progress numbers inside a homework page: history, the old chart's words, the Production Push rows. None when the page has none."""
    import html, json
    m = re.search(r'"progress"\s*:\s*\{', s)
    if not m:
        return None
    try:
        o = json.JSONDecoder().raw_decode(s[m.end() - 1:])[0]
        hist = [[int(a), int(b), int(c)] for a, b, c in o.get("history") or []]
    except Exception:
        return None
    if not hist:
        return None
    old = o.get("chart") or ""
    text = html.unescape(re.sub(r"<[^>]+>", "", " ".join(re.findall(r'<p class="pc-sub">(.*?)</p>', old))))
    last = re.search(r"Last class, you used (\d+) of (\d+)", text)
    todo = re.search(r"This (?:week|session), (\d+) to (practice|learn)", text)
    eye = re.search(r'class="pc-eye">(.*?)</p>', old)
    eye = html.unescape(eye[1]).split(" · ", 1)[-1] if eye else ""
    cyc = int(o.get("cycle") or 12)
    # "first" and "kinds" come from the teacher board since Dec 29, 2026 (mountOf in hw.js): how each class went, and grammar, words, pronunciation right by now
    return {"hist": hist, "first": o.get("first"), "kinds": o.get("kinds"), "cycle": max(cyc, hist[-1][0]), "last": last and (int(last[1]), int(last[2])),
            "todo": (int(todo[1]), todo[2]) if todo else (hist[-1][1] - hist[-1][2], "practice"),
            "eye": eye if "SESSIONS" in eye else f"Week {hist[-1][0]} of {max(cyc, hist[-1][0])}",
            "push": [(int(w), int(a), int(b)) for w, a, b in
                     re.findall(r'<div class="pp-row[^"]*"><span>\w+ (\d+)</span>.*?class="pp-n">(\d+) of (\d+)</span>', old)]}


def after_final(p, final):
    """The numbers from the final Production Push. It starts with the session 1 cards and goes in order (Bianca, Dec 28, 2026), so after day 1
    (final["day"] 1) the mountain is green from the left as far as that day got; after day 2 it goes on to the last session with the real result, all green
    (Bianca: "I also want the mountain final push to show", "as in that can turn green").
    final: {"day": 1 or 2, "used": 150, "total": 157, "by": [[session it was found, used naturally, all], ...]}; "by" can be missing."""
    n, day = p["cycle"], int(final.get("day", 2))
    used, total = int(final["used"]), max(int(final.get("total") or 0), p["hist"][-1][1], int(final["used"]))
    w = n if day == 2 else n - 1
    floor = used if day == 2 else max(p["hist"][-1][2], used)
    # Day 1: how far the push got. The classes that were tested take their share of the width (105 of 157 cards = 67%), so the green looks like the number.
    # A last class that is mostly not green was cut off by the end of the lesson: only its green cards count as tested.
    by = sorted([int(a), int(b), int(c)] for a, b, c in final.get("by") or [] if int(c))
    done = len(by) if day == 2 else max([i + 1 for i, x in enumerate(by) if x[1]] or [0])
    if by and day == 1 and done and by[done - 1][1] / by[done - 1][2] < .75:
        a, b, c = by[done - 1]
        by[done - 1:done] = [[a, b, b], [a, 0, c - b]]
    reach = 1 if day == 2 else sum(x[2] for x in by[:done]) / sum(x[2] for x in by) if by else used / total
    return {**p, "hist": [h for h in p["hist"] if h[0] < w] + [[w, total, floor]], "eye": f"Week {w} of {n}", "day": day, "kinds": final.get("kinds"), "push_used": used, "reach": reach,
            "by": by, "done": done}


EDGE = (.02, .06)  # where the green fades out after Push day 1, before and after the last tested card, as shares of the width (no hard wall)
MW, MH = 390, 240  # the mountain is drawn in this box and stretched to the width of the page


def mountain(p):
    """The two lines of the chart as SVG paths: (ceiling, floor, how high the ceiling ends, 0 to 1). The mountain always goes from edge to edge
    and gets taller every session (Bianca, Dec 28, 2026: no gray bars for the weeks to come)."""
    hist, n = p["hist"], p["cycle"]
    first = hist[0][0] - 1  # a page can start later in the cycle
    rows = ([[first, 0, 0]] if first == 0 or len(hist) == 1 else []) + hist
    week, worked, _ = rows[-1]
    tall = .4 + .6 * min(1, (week - 1) / max(1, n - 1))
    X = lambda w: MW * (w - rows[0][0]) / (week - rows[0][0])
    Y = lambda v: MH - MH * tall * v / (worked or 1)

    def curve(q):
        if len(q) == 2:  # the first session: one small hill
            (x0, y0), (x1, y1) = q
            return f"M{x0:.1f},{y0:.1f}C{x0 + (x1 - x0) * .4:.1f},{y0:.1f} {x0 + (x1 - x0) * .6:.1f},{y1:.1f} {x1:.1f},{y1:.1f}"
        d = [(v[1] - u[1]) / (v[0] - u[0]) for u, v in zip(q, q[1:])]
        m = [d[0]] + [0 if u * v <= 0 else 2 * u * v / (u + v) for u, v in zip(d, d[1:])] + [d[-1]]
        o = f"M{q[0][0]:.1f},{q[0][1]:.1f}"
        for i, (u, v) in enumerate(zip(q, q[1:])):
            h = (v[0] - u[0]) / 3
            o += f"C{u[0] + h:.1f},{u[1] + m[i] * h:.1f} {v[0] - h:.1f},{v[1] - m[i + 1] * h:.1f} {v[0]:.1f},{v[1]:.1f}"
        return o
    if p.get("by"):
        return push_mountain(p["by"], p["done"], p["reach"], tall, curve) + (tall,)
    return curve([(X(w), Y(t)) for w, t, _ in rows]), curve([(X(w), Y(f)) for w, _, f in rows]), tall


GAP = 14  # the smallest gap, so that one missed card can be seen


def push_mountain(by, done, reach, tall, curve):
    """The two lines in the final push. The gap shows only the push (Bianca, Dec 28, 2026: "it should still show a gap where one exists for areas she
    didn't solidify"): it opens in a class where a tested card was not Easy, as deep as the share of that class's cards, and closes where all were Easy.
    Cards not tested yet are no gap: the gray part goes up to the gold line."""
    total, left = sum(x[2] for x in by), len(by) - done
    xs, ys, v = [0], [0], 0
    for i, (_, _, c) in enumerate(by):
        v += c
        xs.append(MW * (reach * (i + 1) / done if i < done else reach + (1 - reach) * (i + 1 - done) / left))
        ys.append(MH * tall * v / total)
    ceil = curve([(x, MH - y) for x, y in zip(xs, ys)])
    # the same curve, point by point, lowered inside each class that has a gap
    N = [float(x) for x in re.findall(r"-?[\d.]+", ceil)]
    pts, at = [], (N[0], N[1])
    for i, (_, a, c) in enumerate(by):
        q = [at] + [(N[k], N[k + 1]) for k in range(2 + 6 * i, 8 + 6 * i, 2)]
        miss = 1 - a / c if i < done else 0
        for k in range(1 if i else 0, 13):
            t = k / 12
            x, y = (sum(w * z[e] for w, z in zip(((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3), q)) for e in (0, 1))
            deep = min(max(miss * (MH - y), GAP), MH - y) if miss else 0
            pts.append((x, y + deep * math.sin(math.pi * t) ** 2))
        at = q[3]
    return ceil, "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts)


CAP = 30  # out of 390: how round the end on the right is
MIN_DIP = 3  # out of 240: one miss in a big class would be a hair without it


def real_mountain(first, by, done, tall, reach=0):
    """The mountain, as Bianca described it on Dec 29, 2026: "what runs that line is what we work on", then "two transparent yellows", "the week-to-week one more
    transparent, and then the other one is the final push", "Once we get to the final push, we don't really care about the week-to-week stuff".
    first: [[class, right in the very next class, right by now, tested, all], ...]; by, done: the final push, as in after_final.
    The line passes through the true total at every class (steep = many new things), every class as wide as the next. Between them one soft curve that never goes
    down and never swings past a total ("Are we able to round out the mountain just a little more?", Dec 29, 2026).
    A dip = missed. It is as deep as the missed share: 4 of 16 missed = a quarter of the way down ("Are you sure that they're proportionate to the full amount
    per week?"), as wide as the class, round, deepest in the middle, never shallower than MIN_DIP. The push always wins: where it has been there is only the strong yellow with its own dips.
    Returns the line on top and the fills as [(css class, path)]: "wk" week to week, "fp" final push."""
    n, total, W = len(first), sum(x[4] for x in first) or 1, MW / len(first)
    ys, v = [float(MH)], 0
    for x in first:
        v += x[4]
        ys.append(MH - (MH - 3) * tall * v / total)

    d = [b - a for a, b in zip(ys, ys[1:])]
    # slope at each class: the harmonic mean of both sides, which is what keeps the curve from ever going down or past a total
    sl = [d[0]] + [2 * a * b / (a + b) if a and b else 0 for a, b in zip(d, d[1:])] + [d[-1]]

    def top(x):
        i = min(n - 1, max(0, int(x / W)))
        t = x / W - i
        return (ys[i] * (1 + 2 * t) * (1 - t) ** 2 + sl[i] * t * (1 - t) ** 2 + ys[i + 1] * t * t * (3 - 2 * t) - sl[i + 1] * t * t * (1 - t))
    push = {int(c): (a, t) for c, a, t in (by or [])[:done]}
    share = lambda a, t: (t - min(a, t)) / t
    parts = {"wk": [], "fp": []}  # (from, to, missed share), class by class
    for i, (c, one, now, tested, every) in enumerate(first):
        a = i * W
        if c in push:
            right, t = push[c]
            parts["fp"].append((a, a + W * min(1, t / every), share(right, t)))
            if t >= every or not tested:
                continue
            a += W * t / every  # the lesson ended in the middle of this class
        if tested:
            parts["wk"].append((a, (i + 1) * W, share(one, tested)))

    last = max((b for L in parts.values() for _, b, _ in L), default=0)
    cap = 0 if last > MW - 1 else min(CAP, last / 2)  # the end on the right is round, unless it is the edge of the page

    def fill(a, b, miss):
        o = []
        for k in range(61):
            x = a + (b - a) * k / 60
            y = top(x)
            y += (max(miss * (MH - y), MIN_DIP) if miss else 0) * math.sin(math.pi * k / 60) ** 2
            if cap and x > last - cap:
                y += (MH - y) * (1 - math.sqrt(max(0, 1 - ((x - last + cap) / cap) ** 2)))
            o.append(f"{x:.1f},{min(MH, y):.1f}")
        return o
    def area(L):  # neighbors in one path, so no thin line shows between two classes
        d, end = "", None
        for a, b, miss in L:
            if end is None or abs(a - end) > .01:
                d += (f"V{MH}Z" if d else "") + f"M{a:.1f},{MH}"
            d += "L" + "L".join(fill(a, b, miss)); end = b
        return d + f"V{MH}Z" if d else ""
    line = "M" + "L".join(f"{MW * k / 200:.1f},{top(MW * k / 200):.1f}" for k in range(201))
    return line, [(k, area(L)) for k, L in parts.items() if L]


def real_chart(p, first, color="yellow"):
    """The number, the mountain, the class numbers and the folded key, for the page where everything opens inside ("inside" in private/students.json). The number
    always says what the yellow shows, in one short line; the key is closed ("if it's really clear, it doesn't really need the key as much")."""
    n, day, week = p["cycle"], p.get("day"), p["hist"][-1][0]
    tall = .4 + .6 * min(1, (week - 1) / max(1, n - 1))
    line, fills = real_mountain(first, p.get("by"), p.get("done") or 0, tall)
    every, tested, one = (sum(x[k] for x in first) for k in (4, 3, 1))
    num, words = ((p.get("push_used") or 0, "so far in your final push" if day == 1 else "right in your final push") if day else
                  (one, "right in the very next class") if tested else (every, "new things to work on"))
    ic = lambda d: f'<svg viewBox="0 0 34 20" width="34" height="20" aria-hidden="true">{d}</svg>'
    dip = "M0,20V4H3C10,4 9,11 15,11H19C25,11 24,4 31,4H34V20Z"
    kinds = {k for k, _ in fills}
    # Bianca, Dec 29, 2026: "it just could be a little bit clearer". Short words, a sample beside each line, and only what this mountain shows now.
    key = [(ic('<path class="flc-cl" d="M1,18L12,9L20,8L33,2"/>'), "<b>The line:</b> everything we’ve worked on so far.")]
    full = '<path class="f-{}" d="M0,2H34V20H0Z"/>'
    pushed = "fp" in kinds
    if "wk" in kinds:
        key.append((ic(full.format("wk")), f"<b>Light {color}:</b> what you got right in the next class."))
    if pushed:
        key.append((ic(full.format("fp")), f"<b>Strong {color}:</b> what you can use on your own, from your Production Push."))
    if any(r[1] < r[2] for r in p.get("by") or []) if pushed else any(x[1] < x[3] for x in first):
        key.append((ic(f'<path class="f-{"fp" if pushed else "wk"}" d="{dip}"/>'), "<b>A dip:</b> something that still needs practice." if pushed else "<b>A dip:</b> something you missed in the next class."))
    alt = f"{num} {words}. {every} worked on in {len(first)} classes."
    return (f'<div class="flc real"><b class="flc-n">{num}</b><span class="flc-l">{words}</span><div class="flc-m">'
            f'<svg viewBox="0 0 {MW} {MH}" preserveAspectRatio="none" role="img" aria-label="{alt}">' + "".join(f'<path class="f-{k}" d="{d}"/>' for k, d in fills)
            + f'<path class="flc-cl" d="{line}"/></svg></div><ol class="flc-x" aria-hidden="true">' + "".join(f"<li>{x[0]}</li>" for x in first) + "</ol>"
            + '<details class="flc-k"><summary>What does this show?</summary>' + "".join(f"<p>{a}<span>{b}</span></p>" for a, b in key) + "</details></div>")


def floor_chart(p):
    """The chart as HTML: one main number, the mountain with the gold ceiling line, the ceiling's number at its end. After Push day 1 the number is
    the push so far, so it matches the green (Bianca: "This looks slightly too crazy"). Nothing moves
    (Bianca, Dec 28, 2026: "let's get rid of animations just for now")."""
    ceil, floor, tall = mountain(p)
    week, worked, used = p["hist"][-1]
    n, day, pushed, reach = p["cycle"], p.get("day"), p.get("push_used") or 0, p.get("reach") or 0
    shut = f"V{MH}H0Z"
    alt = f"Session {week} of {n}. Your ceiling: {worked} worked on. Your new floor: {used} used naturally." + (f" Final Production Push so far: {pushed}." if day == 1 else "")
    num, words = (pushed, "final push so far") if day == 1 else (used, "your new floor")
    return (f'<div class="flc{" green" if day == 2 else ""}"><b class="flc-n{"" if num else " off"}">{num}</b><span class="flc-l">{words}</span>'
            + f'<div class="flc-m"><svg viewBox="0 0 {MW} {MH}" preserveAspectRatio="none" role="img" aria-label="{alt}">'
            f'<path class="flc-band" d="{ceil}{shut}"/>' + (f'<path class="flc-fl" d="{floor}{shut}"/>' if used else "")
            + (f'<linearGradient id="flc-k" gradientUnits="userSpaceOnUse" x1="{MW * (reach - EDGE[0]):.1f}" x2="{MW * (reach + EDGE[1]):.1f}"><stop class="flc-s"/><stop class="flc-s" offset="1" stop-opacity="0"/></linearGradient>'
               f'<path class="flc-r" fill="url(#flc-k)" d="{floor}{shut}"/>' if day == 1 and reach else "")
            + f'<path class="flc-cl" d="{ceil}"/></svg><span class="flc-c" aria-hidden="true" style="bottom:{tall * 100:.1f}%">ceiling {worked}</span></div></div>')


# --- homework, review and Fix File open from the student's own page and go back to it (Bianca, Dec 29, 2026: "I'm wondering if there's a way for the
# homework to just pop open embedded in the student page", "only if it works super well and smoothly though") ---
# Not a frame: a page inside a page is where iPhones have trouble with the keyboard, and homework is mostly typing. It is the same page and the same link as before;
# "My page" stands on top when the student has opened their own page on this phone ("ree-home", written by build_site.py). Without that, nothing shows.
HOME_START, HOME_END = "<!--ree-home-->", "<!--/ree-home-->"
HOME_JS = HOME_START + """<style>.homebar{display:flex;align-items:center;gap:9px;width:fit-content;min-height:44px;padding-right:16px;color:var(--ink,var(--fg));font:700 15px "Montserrat",sans-serif;text-decoration:none}
.homebar::before{content:"";width:9px;height:9px;border:solid currentColor;border-width:0 0 2.5px 2.5px;transform:rotate(45deg);margin-left:3px}
.homerow{position:sticky;top:0;z-index:30;background:var(--bg);border-bottom:1px solid var(--line);padding:0 18px}.homeline{max-width:640px;margin:0 auto -6px;padding:0 18px}
#toBoardHome{margin-top:12px}</style><script>(function(){
if(window!==window.parent)return; /* unfolded in the student's page: that page has its own line on top */
var home="";try{home=localStorage.getItem("ree-home")||""}catch(x){}
if(!home||home.indexOf(location.origin+"/")!==0)return;
function link(){var a=document.createElement("a");a.href=home;a.textContent="My page";
a.addEventListener("click",function(e){if(document.referrer.split("#")[0]===home&&history.length>1){e.preventDefault();history.back()}});return a} /* back to the same place on the page */
var a=link(),t=document.querySelector(".top-inner");a.className="homebar";
if(t){var w=document.createElement("div");w.className="homeline";w.appendChild(a);var p=t.closest(".top")||t;p.parentNode.insertBefore(w,p)} /* scrolls away, so typing keeps its room */
else{var r=document.createElement("div");r.className="homerow";r.appendChild(a);document.body.insertBefore(r,document.body.firstChild)}
/* the student's page knows the homework is sent, and the way back is under the button */
new MutationObserver(function(){var b=document.getElementById("toBoard");if(!b||!/^(Sent|Finished)/.test(b.textContent)||document.getElementById("toBoardHome"))return;
try{localStorage.setItem("ree-sent:"+location.pathname.split("/").pop(),"1")}catch(x){}
var h=link();h.id="toBoardHome";h.className="btn";h.textContent="Back to my page";b.after(h)}).observe(document.body,{childList:true,subtree:true,characterData:true});
})()</script>""" + HOME_END


def home_bar(s):
    """Homework and Fix Files: the "My page" line on top. Safe to run twice."""
    s = re.sub(re.escape(HOME_START) + r".*?" + re.escape(HOME_END), "", s, flags=re.S)
    k = s.rfind("</body>")
    return s[:k] + HOME_JS + s[k:] if k != -1 and {"homework", "fixfile"} & set(kind(s).split()) else s


def site_look(s):
    """Return the page with the realenglisherrors.com look (and, for homework pages, the Short / Long switch). Safe to run twice."""
    s2 = re.sub(re.escape(START) + r".*?" + re.escape(END) + r"\n?", "", s, flags=re.S)
    s2 = home_bar(mark_kind(s2, kind(s2)))
    tag = "" if re.search(r"<html\b", s2) else f'<script>document.documentElement.dataset.ree="{kind(s2)}"</script>\n'
    blk = START + "\n" + tag + FONT + "\n" + look_links() + "\n" + END
    if "--display:" in s2:  # Fix File / Error Bank: styles live in <body>, so go last
        k = s2.rfind("</body>")
        return (s2[:k] + blk + "\n" + s2[k:]) if k != -1 else s2 + blk
    if "</head>" not in s2:
        return s2
    s2 = upgrade_header(s2)
    s2 = re.sub(r'(<img[^>]*class="hw-logo"[^>]*src=")(data:image/[^"]+)(")', lambda m: m.group(1) + _get_logo() + m.group(3), s2)
    s2 = fix_marks(s2)
    s2 = s2.replace("</head>", blk + "\n</head>", 1)
    s2 = re.sub(re.escape(LEN_START) + r".*?" + re.escape(LEN_END) + r"\n?", "", s2, flags=re.S)
    m = re.search(r"const DATA = \{.*?\};\n", s2, flags=re.S)
    if m and "config" in m.group(0)[:40]:
        s2 = s2[:m.end()] + LEN_JS + "\n" + s2[m.end():]
    return s2


if __name__ == "__main__":
    for f in sys.argv[1:]:
        s = open(f, encoding="utf-8").read(); s2 = site_look(s)
        if s2 != s:
            open(f, "w", encoding="utf-8").write(s2)
        print(("styled " if s2 != s else "already styled ") + f, "· Short/Long switch:", "yes" if "ree-len" in s2 else "no (not a homework page)")