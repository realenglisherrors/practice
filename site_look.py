#!/usr/bin/env python3
"""site_look.py: give one page the realenglisherrors.com look, and a homework page its Short / Long switch.
Usage: python3 site_look.py page.html [more.html ...]   (works anywhere: repo, Cowork, claude.ai sandbox)
Generated from restyle.py (the repo runs restyle.py over src/exercises on every build.sh)."""

import glob, re, sys
START, END = "<!--ree-site-look-->", "<!--/ree-site-look-->"
LOOK_URL = "https://realenglisherrors.github.io/practice/look.css"
FONT = '<link href="https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700;800&display=swap" rel="stylesheet">'


def _look():
    """look.css: beside this script in the repo, otherwise the live one (so this script also works in the skill sandbox)."""
    import os, urllib.request
    try:
        return open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "look.css"), encoding="utf-8").read()
    except OSError:
        return urllib.request.urlopen(LOOK_URL, timeout=20).read().decode()


LOOK = None


def look_links():
    """The shared look (colours, light and dark mode, shapes): the live look.css, and a copy that is switched on only if it can't load."""
    global LOOK
    LOOK = LOOK or re.sub(r"/\*.*?\*/\s*", "", _look(), flags=re.S).strip()
    return (f'<style id="ree-look-copy" media="not all">\n{LOOK}\n</style>\n'
            f'<link rel="stylesheet" href="{LOOK_URL}" onerror="document.getElementById(\'ree-look-copy\').media=\'all\'">')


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


# --- the floor and ceiling chart (Bianca, Dec 28, 2026): one chart, on the homework and on the student's own page ---
# Gold = "your ceiling" (everything worked on), blue = "your new floor" (used naturally). Made from the numbers every homework already carries
# (progress.history: [week, worked on, used naturally]), so no homework has to be written differently. Colours and shapes are in look.css.
# The old chart stays in the page's data: take this block out and the page shows it again.
FLC_START, FLC_END = "/*ree-floor*/", "/*/ree-floor*/"
FLC_JS = r"""(function(){
  /* fills the floor in from the start to now and counts the number up, once. It listens for the chart's own fade-in, so it runs wherever the chart is put. */
  var done=false;
  document.addEventListener("animationstart",function(e){
    var f=e.target; if(e.animationName!=="flc-in"||done||!f.classList.contains("flc")) return;
    var P; try{P=JSON.parse(f.getAttribute("data-p"))}catch(x){return}
    var clip=f.querySelector(".flc-clip"),dot=f.querySelector(".flc-dot"),num=f.querySelector(".flc-n");
    if(!clip||P.length<2||!P[P.length-1][2]) return;
    var go=f.querySelector(".flc-go"),gw=go&&+go.getAttribute("width"),rows=go?[].slice.call(f.parentNode.querySelectorAll(".pd-row")):[],
        tick={}; [].forEach.call(f.querySelectorAll(".flc-w"),function(t){tick[t.textContent]=+t.getAttribute("x")});
    var green=f.classList.contains("green"),last=P.length-1,x0=P[0][0],x1=P[last][0],full=clip.getAttribute("width"),t0=null;
    function ease(p){p=Math.max(0,Math.min(1,p)); return p*p*(3-2*p);}
    function at(p){
      var x=x0+(x1-x0)*p,i=0; while(i<last-1&&P[i+1][0]<x) i++;
      var a=P[i],b=P[i+1],u=Math.max(0,Math.min(1,(x-a[0])/((b[0]-a[0])||1)));
      clip.setAttribute("width",p>=1?full:x); dot.setAttribute("cx",x); dot.setAttribute("cy",a[1]+(b[1]-a[1])*u);
      if(num) num.textContent=Math.round(a[2]+(b[2]-a[2])*u);
    }
    /* the final Production Push: when the floor is in, the green goes from week 1 to the right, as far as the push got, and each week's dots turn green as it passes */
    function push(p){ if(!go) return; go.setAttribute("width",gw*p); rows.forEach(function(r){ r.classList.toggle("wait",p<1&&gw*p<(tick[r.getAttribute("data-w")]||0)); }); }
    function turn(on){ if(green) f.classList.toggle("green",on); }
    at(0); push(0); turn(false);
    requestAnimationFrame(function step(t){
      if(!f.isConnected) return;
      if(t0===null) t0=t+650;
      at(ease((t-t0)/1900)); push(ease((t-t0-2100)/2200));
      if(t-t0<(go?4300:1900)) requestAnimationFrame(step); else { done=true; turn(true); }
    });
  });
})();"""


SIZES = (("--t-s", 14.5), ("--t", 18), ("--t-mid", 25), ("--t-big", 99))
HOW = re.compile(r'<div class="card">(\s*)<h2>How it works</h2>(.*?</ul>\s*)</div>', re.S)


def four_sizes(s):
    """Every text size in a page's own styles becomes one of the four in look.css (Bianca, Dec 28, 2026: "Lots of fonts and sizing things going on").
    The page's own size stays in it as the fallback. Safe to run twice."""
    def size(px):
        return next(f"var({v},{px}px)" for v, most in SIZES if float(px) <= most)
    s = re.sub(r"(font-size:\s*)(\d+(?:\.\d+)?)px", lambda m: m[1] + size(m[2]), s)
    return re.sub(r"(font:[^;{}\"']*?)(?<![\w.,(-])(\d+(?:\.\d+)?)px", lambda m: m[1] + size(m[2]), s)


SENT_JS = """(function(){
  /* remembers on this phone that the homework was sent, so the student's page can go on to the next step (build_site.py, journey) */
  document.addEventListener("click",function(e){
    if(!e.target.closest||!e.target.closest("#waBtn,#mailBtn,#copyBtn")) return;
    try{localStorage.setItem("ree-sent:"+location.pathname.split("/").pop(),String(Date.now()))}catch(x){}
  },true);
})();"""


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
    return {"hist": hist, "cycle": max(cyc, hist[-1][0]), "last": last and (int(last[1]), int(last[2])),
            "todo": (int(todo[1]), todo[2]) if todo else (hist[-1][1] - hist[-1][2], "practice"),
            "eye": eye if "SESSIONS" in eye else f"Week {hist[-1][0]} of {max(cyc, hist[-1][0])}",
            "push": [(int(w), int(a), int(b)) for w, a, b in
                     re.findall(r'<div class="pp-row[^"]*"><span>\w+ (\d+)</span>.*?class="pp-n">(\d+) of (\d+)</span>', old)]}


def after_final(p, final):
    """The numbers from the final Production Push. It starts with the week 1 cards and goes in order (Bianca, Dec 28,
    2026), so after day 1 (final["day"] 1) the mountain is green from week 1 as far as that day got; after day 2 the mountain goes on to the last week with the real result, all green. The dots turn green with it, only for what was really used naturally
    (Bianca: "I also want the mountain final push to show", "as in that can turn green").
    final: {"day": 1 or 2, "used": 150, "total": 157, "by": [[week it was found, used naturally, all], ...]}; "by" can be missing."""
    n, day = p["cycle"], int(final.get("day", 2))
    used, total = int(final["used"]), max(int(final.get("total") or 0), p["hist"][-1][1], int(final["used"]))
    w = n if day == 2 else n - 1
    floor = used if day == 2 else max(p["hist"][-1][2], used)
    # how far the push got, in weeks: up to the last week with a card used naturally. A week that is mostly green counts as done.
    by = sorted(map(tuple, final.get("by") or []))
    at = max([i for i, x in enumerate(by) if x[1]] or [-1])
    reach = n if day == 2 else p["hist"][-1][0] * used / total
    if day == 1 and by:
        share = by[at][1] / by[at][2] if at >= 0 else 0
        reach = 0 if at < 0 else by[at][0] if share >= .75 else by[at][0] - 1 + share
    return {**p, "hist": [h for h in p["hist"] if h[0] < w] + [[w, total, floor]], "eye": f"Week {w} of {n}", "day": day, "push_used": used, "reach": reach, "by": by}


def floor_chart(p):
    """The chart as HTML. Each number is written once, above it."""
    import json
    W, base, top, left, right = 340, 178, 20, 6, 10
    hist, n = p["hist"], p["cycle"]
    peak = max(t for _, t, _ in hist) or 1
    X = lambda w: round(left + w * (W - left - right) / n, 1)
    Y = lambda v: round(base - v * (base - top) / peak, 1)
    first = hist[0][0] - 1  # the lines start at nothing, just before the first week shown (a page can start later in the cycle)
    rows = ([[0, 0, 0]] if first == 0 else []) + hist
    ceil = [(X(w), Y(t)) for w, t, _ in rows]
    floor = [(X(w), Y(m), m) for w, _, m in rows]
    pts = lambda a: " ".join(f"{q[0]},{q[1]}" for q in a)
    area = lambda a: f"{a[0][0]},{base} {pts(a)} {a[-1][0]},{base}"
    week, worked, used = hist[-1]
    day, pushed, reach = p.get("day"), p.get("push_used") or 0, p.get("reach") or 0  # the final Production Push: how many, and how far along the weeks
    xe, yc, yf = ceil[-1][0], ceil[-1][1], floor[-1][1]
    weeks = "".join(f'<text x="{X(w)}" y="{base + 20}" class="flc-w{" e" if w in (1, n) else ""}{" on" if w == week else ""}" text-anchor="middle">{w}</text>' for w in range(1, n + 1))
    nums = ((f'<div><b class="flc-f"><span class="flc-n">{used}</span></b><span>your new floor</span></div>' if used else "")
            + f'<div><b class="flc-c">{worked}</b><span>your ceiling</span></div>'
            + (f'<div><b class="flc-r">{pushed}</b><span>final push</span></div>' if day == 1 else ""))
    alt = f"Week {week} of {n}. Your ceiling: {worked} worked on. " + (f"Your new floor: {used} used naturally." if used else "") + (f" Final Production Push so far: {pushed}." if day == 1 else "")
    return (f'<div class="flc{" green" if day == 2 else " part" if day == 1 else ""}" data-p="{json.dumps([list(q) for q in floor], separators=(",", ":"))}"><div class="flc-nums">{nums}</div>'
            f'<svg viewBox="0 0 {W} {base + 26}" role="img" aria-label="{alt.strip()}"><defs>'
            '<linearGradient id="flc-g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" class="flc-g1"/><stop offset="1" class="flc-g2"/></linearGradient>'
            f'<clipPath id="flc-k"><rect class="flc-clip" x="0" y="0" width="{W}" height="{base + 3}"/></clipPath>'
            + (f'<linearGradient id="flc-gg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" class="flc-r1"/><stop offset="1" class="flc-r2"/></linearGradient>'
               f'<clipPath id="flc-kr"><rect class="flc-go" x="0" y="0" width="{X(reach) + (6 if day == 2 else 0)}" height="{base + 3}"/></clipPath>' if reach else "") + '</defs>'
            f'<polygon points="{area(ceil)}" class="flc-band"/>'
            f'<g clip-path="url(#flc-k)"><polygon points="{area(floor)}" class="flc-under"/><polygon points="{area(floor)}" fill="url(#flc-g)"/>'
            + (f'<g clip-path="url(#flc-kr)"><polygon points="{area(floor)}" class="flc-under"/><polygon points="{area(floor)}" fill="url(#flc-gg)"/></g>' if reach else "") +
            f'<polyline points="{pts(floor)}" class="flc-fl"/></g>'
            f'<line x1="{left}" y1="{base}" x2="{X(n)}" y2="{base}" class="flc-base"/><polyline points="{pts(ceil)}" class="flc-cl"/>'
            f'<circle cx="{xe}" cy="{yf}" r="5.5" class="flc-dot"/><circle cx="{xe}" cy="{yc}" r="6.5" class="flc-top"/>'
            + f'{weeks}</svg></div>')


def dots(full, all_, c="", rest=" class=no"):
    """One dot = one thing pushed in class. Full = used naturally."""
    return '<span class="pd-dots" aria-hidden="true">' + f"<i{c}></i>" * full + f"<i{rest}></i>" * (all_ - full) + "</span>"


def push_dots(p):
    """The final Production Push, week by week: a row of dots for what was found each week, green = used naturally. "" before the final push
    (each class's own dots are on its card in the journey, build_site.py)."""
    if not p.get("by"):
        return ""
    done = lambda w: p["day"] == 2 or w <= p["reach"]  # pushed: green or an empty dot. Weeks the push has not reached yet keep their full light dots.
    return ('<div class="pd"><p class="pd-h">Week by week</p>'
            + "".join(f'<div class="pd-row" data-w="{w}"><span>Week {w}</span>{dots(a, b, " class=g", " class=no" if done(w) else "")}'
                      f'<b>{f"{a} of {b}" if a or done(w) else b}</b></div>' for w, a, b in p["by"]) + "</div>")


def floor_block(s):
    """Homework pages: show the floor and ceiling chart in place of the old bar chart. "" when the page has no numbers."""
    import json
    p = progress_of(s)
    if not p:
        return ""
    todo = f'<p class="flc-todo"><b>{p["todo"][0]}</b> to {p["todo"][1]} this week</p>'
    h = floor_chart(p) + todo
    return (FLC_START + "\nDATA.config.progress.chart=" + json.dumps(h, ensure_ascii=False).replace("<", "\\u003c") + ";\n" + FLC_JS + "\n" + FLC_END)


def site_look(s):
    """Return the page with the realenglisherrors.com look (and, for homework pages, the Short / Long switch). Safe to run twice."""
    s2 = re.sub(re.escape(START) + r".*?" + re.escape(END) + r"\n?", "", s, flags=re.S)
    s2 = mark_kind(s2, kind(s2))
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
    # "How it works" is open in the first week and folded after that
    s2 = HOW.sub(lambda m: '<details class="card howto"${C.week===1?" open":""}>' + m[1] + "<summary>How it works</summary>" + m[2] + "</details>", s2)
    s2 = four_sizes(s2)
    s2 = s2.replace("</head>", blk + "\n</head>", 1)
    s2 = re.sub(re.escape(LEN_START) + r".*?" + re.escape(LEN_END) + r"\n?", "", s2, flags=re.S)
    s2 = re.sub(re.escape(FLC_START) + r".*?" + re.escape(FLC_END) + r"\n?", "", s2, flags=re.S)
    s2 = s2.replace(SENT_JS + "\n", "")
    m = re.search(r"const DATA = \{.*?\};\n", s2, flags=re.S)
    if m and "config" in m.group(0)[:40]:
        fl = floor_block(s2)
        s2 = s2[:m.end()] + (fl + "\n" if fl else "") + LEN_JS + "\n" + SENT_JS + "\n" + s2[m.end():]
    return s2


if __name__ == "__main__":
    for f in sys.argv[1:]:
        s = open(f, encoding="utf-8").read(); s2 = site_look(s)
        if s2 != s:
            open(f, "w", encoding="utf-8").write(s2)
        print(("styled " if s2 != s else "already styled ") + f, "· Short/Long switch:", "yes" if "ree-len" in s2 else "no (not a homework page)")