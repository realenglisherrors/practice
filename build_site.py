#!/usr/bin/env python3
"""Generates index.html and one page per student (s/<slug>/index.html).

Sources of truth:
  private/students.json  - id, name, slug, meet (Google Meet link), fixfile (e.g. exercises/mkfixfilefinal.html); "" = hidden
  private/cards.json     - one entry per exercise card (append new ones at the end)

Run:  python3 build_site.py
"""
import urllib.request
import datetime, json, re, html, os, shutil, hashlib, secrets, unicodedata, urllib.parse
from site_look import KEEP_WEEKS, through_preply, after_final, floor_chart, look_links, mountain, progress_of, real_chart, real_mountain

ROOT = os.path.dirname(os.path.abspath(__file__))
students = json.load(open(f"{ROOT}/private/students.json"))
for x in students:  # the private copy of a real page (private/test_copy.py) always shows that student's newest payment and class dates
    if x.get("copy_of"):
        base = next(b for b in students if b["id"] == x["copy_of"])
        x.update({k: base[k] for k in ("payment", "next_class", "upcoming_classes", "booked_dates") if k in base})
cards = json.load(open(f"{ROOT}/private/cards.json"))

CSS = """
/* the other colours, light and dark, are in look.css */
:root{--gold:#D9AE4A;--on-gold:#1F2A4D}
*{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth;-webkit-text-size-adjust:100%;text-size-adjust:100%}
body{font-family:'Inter',system-ui,-apple-system,'Segoe UI',sans-serif;background:var(--bg);color:var(--ink);min-height:100vh;line-height:1.5;-webkit-font-smoothing:antialiased}
.band{background:var(--band);color:#fff;padding:40px 20px 76px;position:relative;overflow:hidden}
.band:after{content:"";position:absolute;right:-90px;top:-90px;width:300px;height:300px;border-radius:50%;background:radial-gradient(circle,rgba(217,174,74,.28),rgba(217,174,74,0) 68%)}
.band-in{max-width:860px;margin:0 auto;display:flex;align-items:center;gap:34px;position:relative;z-index:1}
.band img{width:168px;height:auto;border-radius:14px;box-shadow:0 10px 30px rgba(0,0,0,.28);flex-shrink:0}
.eyebrow,.btn,.cta,.enter button,a.tl-btn,.now,.badge{font-family:'Montserrat',system-ui,sans-serif}
.eyebrow{font-size:.7rem;font-weight:600;letter-spacing:.2em;text-transform:uppercase;color:var(--gold);margin-bottom:10px}
.band h1{font-family:'Montserrat',system-ui,sans-serif;font-weight:800;letter-spacing:-.02em;font-size:clamp(2.2rem,6.5vw,3.3rem);font-weight:600;line-height:1.05;letter-spacing:.005em}
.band h1.hi:after{content:"";display:block;width:54px;height:3px;border-radius:3px;background:var(--gold);margin:12px 0 0}
@media(max-width:600px){.band h1.hi:after{margin-left:auto;margin-right:auto}}
.nextc{position:absolute;top:-16px;right:0;display:none;text-align:right;font-size:.72rem;letter-spacing:.06em;color:rgba(255,255,255,.78);line-height:1.35}
.nextc b{display:block;font-size:.95rem;letter-spacing:0;color:#fff;font-weight:600}
.nextc i{font-style:normal;font-size:.62rem;letter-spacing:.2em;text-transform:uppercase;color:var(--gold);font-weight:600;display:block}
@media(max-width:600px){.nextc{top:-22px;font-size:.66rem}.nextc b{font-size:.85rem}}
.pay{display:flex;align-items:center;gap:12px;background:var(--card);border:1px solid var(--border);border-radius:14px;padding:12px 16px;margin:0 0 18px;box-shadow:var(--shadow);font-size:.95rem}
.pay i{font-style:normal;width:26px;height:26px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-weight:700;background:var(--okbg);color:var(--oktxt);flex-shrink:0}
.pay.due i{background:var(--gold-soft);color:var(--on-soft)}
.pay small{color:var(--dim);display:block;font-size:.8rem}
.pstrip{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
.pstrip span{min-width:46px;height:26px;padding:0 8px;border-radius:13px;border:2px solid var(--border);display:inline-flex;align-items:center;justify-content:center;font-size:.72rem;color:var(--dim);box-sizing:border-box}
.pstrip .p{background:#2f7d4f;border-color:#2f7d4f;color:#fff;font-weight:700}
.pstrip .h{box-shadow:0 0 0 2px var(--card),0 0 0 4px var(--fill)}
/* in the page, not floating: some phone browsers (links opened inside an app) put a fixed bar in the middle of the screen, over the buttons */
.paybar{background:var(--card);border-radius:24px;box-shadow:var(--shadow);overflow:hidden}
.paybar summary{list-style:none;cursor:pointer;display:flex;align-items:center;gap:10px;padding:9px 20px;font-size:.84rem}
.paybar summary::-webkit-details-marker{display:none}
.paybar summary i{font-style:normal;width:20px;height:20px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:.72rem;background:var(--okbg);color:var(--oktxt);flex-shrink:0}
.paybar.due summary i{background:var(--gold-soft);color:var(--on-soft)}
.paybar summary small{color:var(--dim);margin-left:auto;font-size:.74rem;white-space:nowrap}
.pb-arr{display:inline-block;transition:transform .2s}.paybar details[open] .pb-arr{transform:rotate(180deg)}
.ptiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:8px;margin:2px 0 12px}
.ptiles>div{background:var(--bg);border-radius:14px;padding:10px 12px;display:flex;flex-direction:column;gap:2px}
.ptiles small{font-size:.7rem;letter-spacing:.06em;text-transform:uppercase;color:var(--dim)}
.ptiles b{font-size:1.25rem;line-height:1.15;color:var(--ink);font-weight:800}
.ptiles span{font-size:.78rem;color:var(--dim)}
.ptiles .due{background:var(--gold-soft)}.ptiles .due b{color:var(--goldtxt)}
.pdetail h4{font-size:.74rem;letter-spacing:.08em;text-transform:uppercase;color:var(--dim);margin:14px 0 6px;font-weight:700}
.prow{background:var(--bg);border-radius:14px;padding:10px 12px;margin-bottom:6px}.prow.due{background:var(--gold-soft)}.prow.due b{color:var(--goldtxt)}
.prow>div{display:flex;justify-content:space-between;gap:10px;align-items:baseline}
.prow b{font-size:1rem;color:var(--ink);font-weight:800}.prow span{font-size:.85rem;color:var(--ink);font-weight:600}
.prow small{display:block;margin-top:3px;font-size:.78rem;color:var(--dim);line-height:1.4}
.pnote{margin:10px 0 0}
.paybar .more{padding:0 20px 12px;font-size:.8rem;color:var(--dim)}
.pay .legend{font-size:.72rem;color:var(--dim);margin-top:6px}
.main:has(.duo){max-width:1040px}
.duo{display:grid;grid-template-columns:1fr 1fr;gap:22px;align-items:start}
@media(max-width:700px){.duo{grid-template-columns:1fr}}
.band h1 em{font-style:italic;color:var(--gold)}
.lede{font-size:.98rem;color:rgba(255,255,255,.82);margin-top:12px;max-width:34em}
.btns{display:flex;flex-wrap:wrap;gap:10px;margin-top:20px}
.btn{display:inline-flex;align-items:center;gap:9px;padding:11px 20px;border-radius:999px;text-decoration:none;font-weight:600;font-size:.88rem;
background:#fff;color:#1F2A4D;box-shadow:0 2px 10px rgba(0,0,0,.18);transition:transform .12s}
.btn:hover,.btn:focus{transform:translateY(-1px);outline:none}
.btn i{width:9px;height:9px;border-radius:50%;background:#2fa36b;display:inline-block}
.btn.gold{background:var(--gold)}.btn.gold i{background:var(--on-gold)}
@media(max-width:600px){.band{padding:30px 20px 70px}.band-in{flex-direction:column;text-align:center;gap:22px}.band img{width:132px}.btns{justify-content:center}.lede{margin-left:auto;margin-right:auto}}
.main{max-width:860px;margin:-30px auto 0;padding:0 20px 56px;position:relative;z-index:2}
.sec{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:10px;margin:36px 0 12px}
.main>.sec:first-child{margin-top:46px}
.sec h2{font-family:'Montserrat',system-ui,sans-serif;font-weight:800;letter-spacing:-.02em;font-size:1.65rem;font-weight:600}
.sec small{font-size:.74rem;color:var(--dim);letter-spacing:.04em}
a.hero-card{display:block;text-decoration:none;color:inherit;background:var(--card);border-radius:16px;padding:22px 24px 20px;box-shadow:var(--shadow);border:1px solid var(--border);border-left:5px solid var(--gold);transition:box-shadow .15s,transform .15s}
a.hero-card:hover,a.hero-card:focus{outline:none;transform:translateY(-2px);box-shadow:0 2px 6px rgba(31,42,77,.08),0 14px 34px rgba(31,42,77,.14)}
.now{display:inline-block;font-size:.64rem;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:var(--on-soft);background:var(--gold-soft);border-radius:999px;padding:3px 10px;margin-bottom:10px}
.hero-card .title{font-variant-numeric:lining-nums;font-family:'Montserrat',system-ui,sans-serif;font-weight:800;letter-spacing:-.02em;font-size:1.9rem;font-weight:600;line-height:1.1}
.subtitle{font-size:.82rem;color:var(--dim);font-style:italic;margin-top:2px}
.desc{font-size:.86rem;color:var(--body-text);line-height:1.6;margin-top:12px}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:14px}
.chip{font-size:.68rem;color:var(--dim);padding:3px 10px;border-radius:999px;background:var(--chip);font-weight:500}
.cta{display:inline-flex;align-items:center;gap:8px;margin-top:18px;padding:11px 22px;border-radius:999px;background:var(--fill);color:var(--on-fill);font-weight:600;font-size:.9rem}
.hero-card:hover .cta{background:var(--fill-hover)}
details.arch{margin-top:36px}
details.arch summary{list-style:none;cursor:pointer;display:flex;align-items:baseline;justify-content:space-between;gap:10px;flex-wrap:wrap;margin-bottom:12px;padding:2px 0}
details.arch summary::-webkit-details-marker{display:none}
details.arch summary h2{font-family:'Montserrat',system-ui,sans-serif;font-weight:800;letter-spacing:-.02em;font-size:1.65rem;font-weight:600}
details.arch summary small{font-size:.74rem;color:var(--dim);letter-spacing:.04em;margin-left:auto}
.chev{width:9px;height:9px;border-right:2px solid var(--dim);border-bottom:2px solid var(--dim);transform:rotate(45deg);transition:transform .2s;align-self:center;margin-left:4px;position:relative;top:-2px}
details.arch[open] .chev{transform:rotate(-135deg);top:2px}
details.arch summary:focus-visible{outline:2px solid var(--gold);outline-offset:4px;border-radius:6px}
.hl{list-style:none;margin:14px 0 0;padding:0;display:flex;flex-direction:column;gap:9px}
.hl li{position:relative;padding-left:22px;font-size:.88rem;color:var(--body-text);line-height:1.5}
.hl li:before{content:"";position:absolute;left:3px;top:.55em;width:8px;height:8px;border-radius:50%;background:var(--gold)}
.hl li b{color:var(--ink);margin-right:4px}
.promo{margin-top:40px;background:var(--band);color:#fff;border-radius:18px;padding:26px 26px 24px;box-shadow:var(--shadow);position:relative;overflow:hidden}
.promo h2{font-family:'Montserrat',system-ui,sans-serif;font-weight:800;letter-spacing:-.02em;font-size:1.9rem;font-weight:600;line-height:1.1;margin-top:2px}
.promo .pl{color:rgba(255,255,255,.82);margin-top:10px;font-size:.95rem}
.promo .pl em{color:var(--gold);font-style:italic}
.promo .hl li{color:rgba(255,255,255,.9)}
.promo .hl li b{color:#fff}
.promo .cta{background:var(--gold);color:var(--on-gold);text-decoration:none;margin-top:20px}
.promo .cta:hover{background:#E4BC5E}
.rows{display:flex;flex-direction:column;gap:8px}
a.row{display:flex;align-items:center;gap:14px;text-decoration:none;color:inherit;background:var(--card);border:1px solid var(--border);border-radius:12px;padding:11px 16px;transition:border-color .15s,transform .15s}
a.row:hover,a.row:focus{border-color:var(--gold);outline:none;transform:translateX(2px)}
.badge{width:38px;height:38px;border-radius:50%;background:var(--fill);color:var(--on-fill);display:flex;align-items:center;justify-content:center;font-weight:600;font-size:.8rem;flex-shrink:0}
.badge.alt{background:var(--gold-soft);color:var(--on-soft)}
.row .wk{font-weight:600;font-size:.92rem}
.row .sub{font-size:.74rem;color:var(--dim);flex:1}
.row .go{color:var(--goldtxt);font-weight:700;font-size:1.1rem}
.enter-card{background:var(--card);border-radius:18px;box-shadow:var(--shadow);border:1px solid var(--border);padding:24px 24px 22px}
.enter-card label{display:block;font-family:'Montserrat',system-ui,sans-serif;font-weight:800;letter-spacing:-.02em;font-size:1.5rem;font-weight:600}
.enter-card p.hint{font-size:.84rem;color:var(--dim);margin-top:2px}
.enter{display:flex;gap:10px;margin-top:16px;flex-wrap:wrap}
.enter input{flex:1;min-width:190px;font:inherit;font-size:1.05rem;padding:13px 20px;border:2px solid var(--border);border-radius:999px;background:var(--field);color:var(--ink)}
.enter input:focus{outline:none;border-color:var(--gold)}
.enter button{font:inherit;font-weight:600;font-size:.95rem;padding:13px 26px;border:0;border-radius:999px;background:var(--fill);color:var(--on-fill);cursor:pointer}
.enter button:hover{background:var(--fill-hover)}
.msg{min-height:1.3em;margin-top:10px;font-size:.84rem;color:var(--msg)}
.feats{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:22px}
@media(max-width:640px){.feats{grid-template-columns:1fr}}
.feat{background:transparent;border:1px solid var(--border);border-radius:14px;padding:16px 18px}
.feat b{display:block;font-size:.9rem;margin-bottom:3px}
.feat span{font-size:.8rem;color:var(--dim)}
.feat .n{display:inline-flex;width:26px;height:26px;border-radius:50%;background:var(--gold-soft);color:var(--on-soft);font-weight:700;font-size:.78rem;align-items:center;justify-content:center;margin-bottom:8px}
.tl{position:relative;list-style:none;margin:6px 0 0 6px;padding:0}
.tl:before{content:"";position:absolute;left:15px;top:14px;bottom:14px;width:2px;background:linear-gradient(var(--gold),var(--border))}
.tl li{position:relative;display:flex;align-items:center;gap:14px;padding:7px 0}
.dot{width:32px;height:32px;border-radius:50%;flex-shrink:0;display:flex;align-items:center;justify-content:center;font-size:.78rem;font-weight:700;background:var(--bg);border:2px solid var(--border);color:var(--dim);z-index:1}
.tl .done .dot{background:var(--fill);border-color:var(--fill);color:var(--on-fill)}
.tl .cur .dot{background:var(--gold);border-color:var(--gold);color:var(--on-gold);box-shadow:0 0 0 5px var(--gold-soft)}
.tl .lbl{font-size:.88rem;color:var(--dim)}
.tl .done .lbl{color:var(--dim)}
a.tl-btn{display:inline-flex;align-items:center;gap:8px;text-decoration:none;font-weight:600;font-size:.88rem;padding:9px 18px;border-radius:999px;background:var(--fill);color:var(--on-fill);transition:transform .12s}
a.tl-btn:hover,a.tl-btn:focus{transform:translateX(2px);outline:none;background:var(--fill-hover)}
a.tl-btn.cur{background:var(--gold);color:var(--on-gold)}
.tl .soon{font-size:.7rem;color:var(--dim);margin-left:2px}
.tl .note{padding-top:0}.tl .note .dot{visibility:hidden;height:0}.tl .note .soon{margin-left:0;max-width:30em;line-height:1.4}
.tl .fixnode .dot{border-color:var(--gold);color:var(--on-soft);background:var(--gold-soft)}
.tl .fixnode .lbl{color:var(--goldtxt);font-weight:600}
footer{text-align:center;padding:8px 20px 40px;font-size:.72rem;color:var(--dim);letter-spacing:.12em;text-transform:uppercase}

h1,h2,.band h1,.sec h2,.hero-card .title,details.arch summary h2,.promo h2,.enter-card label{font-family:'Montserrat',system-ui,sans-serif!important;font-weight:800!important;letter-spacing:-.02em!important}
.pay,a.hero-card,.enter-card,.feat,.paybar{border:0!important}
a.hero-card{border-left:5px solid var(--gold)!important;border-radius:24px}
div.hero-card{background:var(--card);border-radius:24px;padding:22px 24px 20px;border-left:5px solid var(--gold)}
.enter-card,.promo,.pay{border-radius:24px}
a.row{border:0;background:var(--card);border-radius:16px}
.feat{background:var(--card)}
.shadow-none,.pay,a.hero-card,.enter-card{box-shadow:none}
.enter input{background:var(--field);border-color:var(--border)}
.dot{background:var(--bg)}

em,i,.subtitle,.band h1 em,.promo .pl em{font-style:normal!important}
.band h1 em{color:var(--gold)}
.band{padding:22px 20px 56px!important}
.band img{width:96px!important;border-radius:10px;box-shadow:0 6px 18px rgba(0,0,0,.25)}
.band-in{gap:22px!important}
.band h1{font-size:clamp(1.6rem,5vw,2.2rem)!important}
.lede{font-size:.9rem;margin-top:8px}
.btns{margin-top:14px}
.main{margin-top:-24px}
@media(max-width:600px){.band{padding:20px 20px 52px!important}.band img{width:80px!important}.band-in{gap:12px!important}}
.band img{border-radius:0!important;box-shadow:none!important}
/* like the Fix File and homework headers: logo on the left beside the text, never small and centred */
.band img{width:132px!important}
@media(max-width:600px){.band-in{flex-direction:row!important;text-align:left!important;align-items:center!important;gap:16px!important}.band img{width:104px!important}.band h1.hi:after{margin-left:0!important;margin-right:0!important}.btns{justify-content:flex-start!important}.lede{margin-left:0!important;margin-right:0!important}}
@media(max-width:360px){.band img{width:84px!important}.band-in{gap:12px!important}}
/* desktop: the Fix File hero: text on the left, the logo big and faded on the right */
@media(min-width:761px){.band-in{max-width:1088px!important}.band-in>div{flex:1 1 auto;min-width:0}.band img{order:2;margin-left:auto;width:190px!important;opacity:.38;margin-top:58px}}
.nextc{top:10px!important;right:20px!important}
@media(max-width:600px){.nextc{top:8px!important;right:14px!important}}
/* phones: nothing floats. Row 1 = small logo + next-class pill, row 2 = the text, full width, button full width */
@media(max-width:600px){
.band{padding:18px 18px 46px!important}
.band-in{display:grid!important;grid-template-columns:auto minmax(0,1fr);grid-template-areas:"logo next" "text text";align-items:center!important;gap:16px 12px!important}
.band-in>img{grid-area:logo;width:64px!important}
.band-in>div:not(.nextc){grid-area:text;min-width:0}
.band-in>.nextc{grid-area:next;position:static!important;justify-self:end;text-align:right!important;background:rgba(255,255,255,.12);border-radius:14px;padding:6px 12px;font-size:.7rem!important;line-height:1.3}
.band h1{font-size:clamp(1.9rem,9vw,2.4rem)!important}
.lede{font-size:.92rem!important;margin-top:10px!important}
.btns{margin-top:16px!important}
.btns .btn{width:100%;justify-content:center}
}
@media(max-width:340px){.band-in>.nextc i{display:none}}
/* phones: readable greys, thumb-sized taps */
@media(max-width:600px){
.tl .lbl{color:var(--dim);font-size:.95rem}.tl .done .lbl{color:var(--dim)}
.tl .soon{color:var(--dim);font-size:.78rem}
.tl li{padding:5px 0;min-height:46px}
a.tl-btn{min-height:44px;font-size:.95rem;padding:10px 18px}
.tl li{gap:12px}
.tl .done a.tl-btn,.tl .cur a.tl-btn{white-space:nowrap}
.sec small,.row .sub,.pay small,.pay .legend,.paybar .more,details.arch summary small{font-size:.82rem}
a.row{min-height:56px;padding:12px 16px}
.cta{width:100%;justify-content:center;min-height:48px;font-size:.98rem}
.hero-card .title{font-size:1.6rem}
a.hero-card{padding:20px 18px 18px}
.paybar summary{min-height:54px;font-size:.92rem;padding:10px 18px}
.paybar summary small{font-size:.82rem}
footer{color:var(--dim);font-size:.74rem;padding-bottom:calc(40px + env(safe-area-inset-bottom))}
.enter{flex-direction:column;align-items:stretch}
.enter input{min-width:0;font-size:1rem}
.enter button{min-height:50px;width:100%}
}
"""

HEAD = """<!DOCTYPE html>
<html lang="en" data-ree="hub"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
{robots}<title>{title}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,600;0,9..144,700;1,9..144,600&family=Inter:wght@400;500;600;700&family=Montserrat:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>{css}</style>
{look}
{extra}</head><body>
"""
DEMO_NB = """<style>
.nbov{position:fixed;inset:0;z-index:100;background:#fffdf8;display:none;flex-direction:column;font-family:'Montserrat',system-ui,sans-serif}
.nbov.on{display:flex}
.nbov .nbh{background:#3C518A;color:#fff;padding:16px clamp(16px,4vw,40px);display:flex;justify-content:space-between;align-items:center;gap:12px}
.nbov .nbh p{margin:0;font-size:.7rem;font-weight:700;letter-spacing:.2em;text-transform:uppercase;color:#D9AE4A}
.nbov .nbh h2{margin:2px 0 0;font-size:clamp(1.4rem,3vw,2.2rem);font-weight:800;letter-spacing:-.02em}
.nbov .nbh button{border:1.5px solid rgba(255,255,255,.55);background:transparent;color:#fff;border-radius:999px;padding:8px 18px;font:700 .85rem 'Montserrat',sans-serif;cursor:pointer}
.nbov .nbk{display:flex;flex-wrap:wrap;gap:6px 18px;padding:10px clamp(16px,4vw,40px);border-bottom:1px solid #E3E7F0;font-size:.82rem;color:#5A6378}
.nbov .pp{flex:1;overflow:auto;padding:clamp(18px,3vw,32px) clamp(20px,7vw,96px);font-size:clamp(1.05rem,1.9vw,1.35rem);line-height:1.75;color:#1a1a1a}
.nbov h3{margin:1.2em 0 .3em;font-size:1.1em;font-weight:800;color:#1155CC}.nbov h3:first-child{margin-top:0}
.nbov .bad{color:#9aa0ab;font-weight:800}.nbov .ok{color:#1A7A4B;font-weight:800}.nbov .gap{color:#1155CC;font-weight:700}.nbov .pron{color:#A44879;font-weight:700}
.nbov ul{margin:.2em 0;padding-left:1.3em}
</style>
<div class="nbov" id="nbov" role="dialog" aria-label="Sample's notebook"><div class="nbh"><div><p>Real English Errors</p><h2>Sample's notebook</h2></div><button type="button" id="nbx">Close</button></div>
<div class="nbk"><span><b class="bad">grey</b> what you said</span><span><b class="ok">green</b> the fix</span><span><b class="gap">blue</b> a gap</span><span><b class="pron">purple</b> pronunciation</span></div>
<div class="pp">
<h3>Class 1 · Nov 20</h3><ul>
<li>Last weekend, <span class="bad">we go</span> &rarr; <span class="ok">we went</span> to the lake.</li>
<li>I <span class="bad">don't wear</span> a coat yesterday &rarr; I <span class="ok">didn't wear</span> a coat yesterday.</li>
<li>My brother <span class="bad">want get</span> a dog &rarr; my brother <span class="ok">wants to get</span> a dog.</li>
<li>My grandparents live <span class="gap">in the lower part of</span> Poland.</li>
<li>People there speak a different <span class="gap">dialect</span>.</li>
<li><span class="pron">comfortable</span> &nbsp; [KUMF-ter-bul]</li></ul>
<h3>Class 2 · Nov 27</h3><ul>
<li>If <span class="bad">will be</span> good weather &rarr; <span class="ok">if the weather is good</span>, we will go to the beach.</li>
<li>I'm <span class="bad">tired about</span> the noise &rarr; I'm <span class="ok">tired of</span> the noise.</li>
<li>She cooks and talks <span class="gap">at the same time</span>.</li>
<li><span class="pron">vegetable</span> &nbsp; [VEJ-tuh-bul]</li></ul>
</div></div>
<script>(function(){var h=document.querySelector(".btns");if(!h){h=document.createElement("div");h.className="btns";(document.querySelector(".band-in>div")||document.querySelector(".band")).appendChild(h)}
var a=document.createElement("button");a.type="button";a.className="btn gold";a.innerHTML="<i></i>Present notebook";h.appendChild(a);
var o=document.getElementById("nbov");a.onclick=function(){o.classList.add("on")};document.getElementById("nbx").onclick=function(){o.classList.remove("on")};
document.addEventListener("keydown",function(e){if(e.key==="Escape")o.classList.remove("on")})})()</script>"""
SITE_BOOK = "https://www.realenglisherrors.com/booking-calendar/real-english-errors-12-week-cycle"
SITE_AREA = "https://www.realenglisherrors.com/students"  # the student area on the website: calendar, move a class, a week off, plan


def site_block(st):
    """Students who joined through realenglisherrors.com ("site": true): their booking links, top of the page. Everyone else: nothing."""
    if not st.get("site"):
        return ""
    if st.get("new_page"):
        return ('<div class="sec"><h2>Your schedule</h2></div><div class="hero-card sitebk">'
                '<div class="btns"><a class="btn gold" href="' + SITE_AREA + '">Open your schedule</a></div>'
                '<p class="desc">Book, move a class, take a week off or see your plan, on the website.</p></div>'
                '<style>.sitebk .btns{margin-top:0!important}.sitebk .btn{box-shadow:none;min-height:46px;justify-content:center}'
                '.sitebk .btn.ghost{background:transparent;border:2px solid var(--fill);color:var(--ink)}'
                '@media(max-width:600px){.sitebk .btns{flex-direction:column}.sitebk .btn{width:100%}}</style>')
    return ('<div class="sec"><h2>Your sessions</h2></div><div class="hero-card sitebk">'
            '<div class="btns"><a class="btn gold" href="' + SITE_BOOK + '">Book your sessions</a>'
            '<a class="btn ghost" href="https://www.realenglisherrors.com/my-bookings">My bookings</a>'
            '<a class="btn ghost" href="https://www.realenglisherrors.com/my-subscriptions">My plan</a></div>'
            '<p class="desc">Move a session up to 1 hour before it starts, within the same week. My bookings and My plan ask you to log in.</p></div>'
            '<style>.sitebk .btns{margin-top:0!important}.sitebk .btn{box-shadow:none;min-height:46px;justify-content:center}'
            '.sitebk .btn.ghost{background:transparent;border:2px solid var(--fill);color:var(--ink)}'
            '@media(max-width:600px){.sitebk .btns{flex-direction:column}.sitebk .btn{width:100%}}</style>')


def saved_key(st):
    """What a phone keeps after the password was typed once with "Remember me" (the page-lock tool's own way of saving it). The student's page puts it
    there itself, so nothing inside asks again. The password is the first name, which this page shows anyway. "" for a student with a secret code."""
    return key_for(st.get("lock") or st.get("meet_pw", "").split("|")[0] or st["name"])


def key_for(name):
    pw = norm(name).strip()
    codes = f"{ROOT}/private/codes.txt"
    if os.path.exists(codes) and re.search(rf"^{re.escape(name)}=", open(codes, encoding="utf-8").read(), re.I | re.M):
        return ""
    salt = json.load(open(f"{ROOT}/.staticrypt.json"))["salt"].encode()
    for n, h in ((1000, "sha1"), (14000, "sha256"), (585000, "sha256")):
        pw = hashlib.pbkdf2_hmac(h, pw.encode(), salt, n, 32).hex()
    return pw


# Homework, homework review and Fix File unfold in the page and fold away again (Bianca, Dec 29, 2026: "a one stop place where everything functions within the
# same page", "not a bunch of links and passwords nonstop", "like collapsible versions of everything but embedded within", "so it functions much more as an app").
# The page that unfolds is the same locked page as its old link. It is as tall as what is in it, so the student's page does all the scrolling: one scroll, and the keyboard
# works as on any page. One thing open at a time; the line on top stays in view and folds it away, and so does the phone's back button.
UNFOLD_JS = """<script>(function(){
var $=function(q,e){return (e||document).querySelector(q)},B=document.body,KEY=B.getAttribute("data-key"),KEYS=JSON.parse(B.getAttribute("data-keys")||"{}"),now=null;
if(location.search==="?page")return;
/* a pair: the shared Fix File and the class link are locked with both names */
function key(a){var k=a&&KEYS[a.href.split("/").pop().split(/[?#]/)[0]]||KEY;if(k)try{localStorage.setItem("staticrypt_passphrase",k)}catch(x){}}key();
if(B.hasAttribute("data-keys"))document.addEventListener("click",function(e){var a=e.target.closest&&e.target.closest("a[target=_blank]");if(a)key(a)},true);
var CSS=".homeline,.homerow,.hw-hero,.rvbar,.rv-start .rvbtn,.hero .logo{display:none!important}.top{position:static!important}.nav{position:static!important;padding-bottom:18px!important}main{padding-bottom:28px!important}html,body{min-height:0!important;height:auto!important;overflow:hidden!important;padding-top:0!important;padding-bottom:0!important}.bar{position:static!important}.toast{bottom:auto!important;top:var(--see,300px)}.cf-box{bottom:auto!important;top:calc(var(--see,600px) - 620px)!important;height:700px}"+
/* the same glass as the page around it: words on one calm surface, parts divided by a hairline, no boxes in boxes, one gold button */
":root[data-ree][data-theme=dark]{--paper:#435073!important;--bg:#435073!important;--card:#435073!important;--tint:#4D5A7D!important;--surface:#4D5A7D!important;--ink:#fff!important;--fg:#fff!important;--muted:#CED9EF!important;--line:rgba(206,217,239,.24)!important;--accent:#CED9EF!important;--navy:#CED9EF!important;--accent-soft:#4D5A7D!important;--on-accent:#2B3656!important;--gold-soft:#4D5A7D!important;--ok:#CED9EF!important;--ok-soft:#4D5A7D!important;--pc-goldtxt:#EFBB49!important;--gold:#EFBB49!important;--mid:#EFBB49!important;--pc-goldbg:#4D5A7D!important;--pc-goldtrack:rgba(255,255,255,.2)!important;--hero:#435073!important;--pc-navy:#B4C0DA!important;--pc-dot:#7081AB!important;--pc-light:#4D5A7D!important;--pc-gold:#EFBB49!important}body.in .hero::before{display:none}body.in .pc-h{color:#fff!important}body.in .bar,body.in .hero{box-shadow:none!important}"+
"body.in :is(.page>.card,.card){background:none!important;border:0!important;box-shadow:none!important;border-radius:0!important;padding:30px 0!important;margin:0!important}body.in .page>.card+.card,body.in .card+.card{border-top:1px solid var(--line,var(--border,rgba(111,129,168,.3)))!important}body.in .btn,body.in .nav button{border-radius:999px!important;box-shadow:none!important;font-weight:600!important}"+
"body.in :is(h1,h2,h3,.term,.grp-term,.pc-h,.hw-title){font-weight:500!important;letter-spacing:-.015em!important}body.in :is(b,strong){font-weight:600}body.in :is(textarea,input[type=text]){border:0!important;border-radius:22px!important;background:rgba(255,255,255,.1)!important;color:#fff!important;padding:16px 18px!important}body.in :is(#next,.btn.primary){background:#EFBB49!important;border-color:#EFBB49!important;color:#2B3656!important}"+
/* light words: nothing heavier than 600, small labels in normal letters, one gold, no bands of another color */
"body.in :is(.lede,.task-prompt,.due,.def,.dt-t,.dt-l,.dt-m summary,.dt-n,.hw-text>summary,summary,.lenswitch button,.chip,.chip small,.chiplab,.seenbtn,.orig summary,.verb,.date,.rprog,.tlabel,.ppl,.pct,.cbtn,.addr button,.state){font-weight:500!important}body.in :is(.eyebrow,.hw-eye,.pc-eye,.dlab,.when,.wm,.who,.barmark,.chiplab,.lab){font-weight:500!important;letter-spacing:.01em!important;text-transform:none!important;font-size:13.5px!important}body.in :is(.eyebrow,.wm,.pc-eye){color:#EFBB49!important}body.in :is(.big .n,.pc-big){font-weight:500!important;color:#fff!important}body.in .hero em{color:#EFBB49!important}body.in .brandrow{display:none!important}body.in .ree-dl{margin:0!important;padding:2px 18px 14px!important;font-size:14px;line-height:1.45;color:#CED9EF}body.in .ree-dl b{color:#EFBB49;font-weight:600}body.in :is(.plan,footer){background:none!important;border-top:1px solid rgba(206,217,239,.24)!important}body.in .plan .rev{background:rgba(255,255,255,.06)!important;border:0!important;border-radius:22px!important}body.in :is(.cbtn,.addr button,.seenbtn){border-radius:999px!important}";
function name(a){if(a.hasAttribute("data-name"))return a.getAttribute("data-name");var li=a.closest(".rm li"),n=li&&$("b",li),t=a.textContent.trim();if(a.closest(".jc"))return $("h2",a.closest(".jc")).textContent;
if(a.classList.contains("rv"))t="Homework review";if(/Fix File/.test(t))t="Fix File";if(a.classList.contains("row"))t=$(".wk",a)?$(".wk",a).textContent:t;return t+(n&&n.textContent?" "+n.textContent:"")}
function road(a){return a.closest(".jc")&&$('.w1 a[href="'+a.getAttribute("href")+'"]'+(a.hasAttribute("data-rv")?'[data-rv="'+a.getAttribute("data-rv")+'"]':""))||a}
function place(a){var c=a.closest(".w1")||a.closest(".ro")||a.closest(".rm li")||a.closest(".jc")&&$(".steps")||a.closest(".fixcard")||a.closest(".row")||a;return c}
function top(s,smooth){scrollTo({top:Math.max(0,s.getBoundingClientRect().top+scrollY-(smooth?96:0)),behavior:smooth?"smooth":"instant"})}
function open(a){
if(now)shut();key(a);
var s=document.createElement("div");s.className="unf";document.body.classList.add("busy");
s.innerHTML='<button type="button" class="uh"><span></span><i>Close</i></button><div class="ub"><p>Opening\u2026</p></div>';$("span",s).textContent=name(a);
place(a).after(s);var f=document.createElement("iframe");f.title=name(a);f.setAttribute("scrolling","no");f.allow="clipboard-write";f.src=a.href;
now={a:a,s:s,f:f,live:false,timer:0};a.setAttribute("aria-expanded","true");$(".uh",s).onclick=function(){history.back()};
f.onload=function(){wait(now&&now.f===f?now:null)};$(".ub",s).appendChild(f);top(s,true)}
/* the locked page opens itself; then it is fitted into this page. A reload inside (Short / Long) comes through here again */
function wait(o,n){if(!o||now!==o)return;n=n||0;var d;try{d=o.f.contentDocument}catch(x){}
if(d&&d.body&&!d.documentElement.classList.contains("staticrypt-html")&&(d.querySelector(".page,.card,main,section")))return fit(o,d);
var door=d&&d.getElementById("staticrypt_content");if(door&&!door.classList.contains("hidden")){o.f.style.height="620px";o.s.classList.add("ok")}
if(n>400){$(".ub p",o.s).innerHTML='<a target="_blank" rel="noopener">Open it on its own page</a>';$(".ub p a",o.s).href=o.a.href;return}
setTimeout(function(){wait(o,n+1)},n<60?50:250)}
function fit(o,d){if(d.getElementById("ree-in"))return;var w=o.f.contentWindow,c=d.createElement("style");c.id="ree-in";c.textContent=CSS;d.head.appendChild(c);d.documentElement.setAttribute("data-theme","dark");
/* the same line as on the page: until when, and it moves with the class */
var H=o.a.getAttribute("href").split("/").pop(),hc=$('.jc[data-hw="'+H+'"][data-dl][data-rev="0"]'),ht=d.querySelector(".top");
if(hc&&ht&&!o.a.hasAttribute("data-rv")){var ln=d.createElement("p");ln.className="ree-dl";ht.append(ln);
var say=function(){if(now!==o)return clearInterval(tm);ln.textContent="";[].forEach.call($("p",hc).childNodes,function(x){ln.append(x.nodeName==="BR"?" \u00b7 ":x.nodeName==="#text"?x.data.replace(ln.childNodes.length?"Your answers are sent":"\u0000","sent"):d.importNode(x,true))})},tm=setInterval(say,15e3);say()}
var size=function(){var h=Math.ceil(d.body.getBoundingClientRect().height);if(h&&Math.abs(h-(o.h||0))>1){o.h=h;o.f.style.height=h+"px"}};
o.ro&&o.ro.disconnect();o.ro=new w.ResizeObserver(size);o.ro.observe(d.body);size();d.body.classList.add("in");o.s.classList.add("ok");
w.scrollTo=function(){if(o.live)top(o.s)};setTimeout(function(){o.live=true},400);                      /* Next and Back start at the top of the new part */
new w.MutationObserver(function(){var b=d.getElementById("toBoard");if(b&&/^(Sent|Finished)/.test(b.textContent)){try{localStorage.setItem("ree-sent:"+o.a.href.split("/").pop().split(/[?#]/)[0],"1")}catch(x){}window.dispatchEvent(new Event("ree-sent"))}}).observe(d.body,{childList:true,subtree:true,characterData:true});
see()}
function see(){if(!now||!now.h)return;try{var y=innerHeight-now.f.getBoundingClientRect().top-90;now.f.contentDocument.documentElement.style.setProperty("--see",Math.max(60,Math.min(now.h-60,y))+"px")}catch(x){}}
addEventListener("scroll",see,{passive:true});
function shut(){if(!now)return;var o=now;now=null;document.body.classList.remove("busy");o.ro&&o.ro.disconnect();o.a.setAttribute("aria-expanded","false");
/* what was written is saved once more before the page goes (reeSave: homework that sends itself) */
var w=null;try{w=o.f.contentWindow.reeSave&&o.f.contentWindow.reeSave()}catch(x){}
if(w&&w.then){o.s.className="";o.s.style.cssText="position:absolute;visibility:hidden;height:0;overflow:hidden";o.s.setAttribute("aria-hidden","true");var gone=function(){o.s.remove()};w.then(gone,gone);setTimeout(gone,5000)}else o.s.remove();return o}
addEventListener("popstate",function(){var o=shut();if(o){history.scrollRestoration="auto";var p=place(o.a),r=p.getBoundingClientRect();if(p.hidden||r.top<0||r.top>innerHeight-80)p.scrollIntoView({block:"center"});window.dispatchEvent(new Event("ree-shut"))}});
document.addEventListener("click",function(e){var a=e.target.closest&&e.target.closest('a[href*="/exercises/"]');
if(!a||a.hasAttribute("download")||a.target==="_blank"||e.metaKey||e.ctrlKey||e.shiftKey||e.button)return;
e.preventDefault();a=road(a);if(now&&now.a===a)return history.back();
if(!now){history.scrollRestoration="manual";history.pushState({ree:1},"")}open(a)});
if(history.state&&history.state.ree)history.replaceState(null,"");
})()</script>"""

# How long before class homework is due (Bianca, Dec 29, 2026: "a countdown to when the homework will be sent to ensure I always get it with enough time to deliver
# feedback"). A calm line, no ticking clock. It follows the calendar by itself. On for students with "deadline": true. The teacher board has the same number (HWH in hw.js).
DEADLINE_HOURS = 24
DEMO_DOOR = """<script>if({"?class":1,"?today":1,"?late":1}[location.search]){var e=document.querySelector(".steps [data-t]");e.setAttribute("data-t",new Date(Date.now()+{"?class":10,"?today":26.5*60,"?late":20*60}[location.search]*6e4).toISOString());e.setAttribute("data-ts","")}</script>"""


def present_js(st):
    return DEMO_NB if st["id"] == "sm" else ""
TAIL = '<footer>Real students. Real errors. Real fixes.</footer></body></html>\n'

# --- installable student pages (home-screen icon) -------------------------------------------
# Each student's hub page gets its own manifest, so the icon opens straight to their page.
# No offline caching on purpose: homework results must always reach Bianca.
PWA_HEAD = """<link rel="manifest" href="manifest.webmanifest">
<meta name="theme-color" content="#3C518A">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<meta name="apple-mobile-web-app-title" content="{short}">
<link rel="apple-touch-icon" href="../../pwa/apple-touch-icon.png">
"""
PWA_CSS = """
.inst{display:none;align-items:center;gap:14px;background:var(--card);border-radius:16px;padding:14px 18px;margin:28px 0 0;box-shadow:var(--shadow)}
.inst.on{display:flex}
.inst img{width:44px;height:44px;border-radius:11px;flex-shrink:0}
.inst b{display:block;font-family:'Montserrat',system-ui,sans-serif;font-weight:800;font-size:.95rem}
.inst small{display:block;color:var(--dim);font-size:.8rem;line-height:1.45;margin-top:2px}
.inst button{margin-left:auto;flex-shrink:0;border:0;border-radius:999px;padding:10px 18px;background:var(--fill);color:var(--on-fill);font:700 .82rem 'Montserrat',system-ui,sans-serif;cursor:pointer}
@media(max-width:600px){.inst{flex-wrap:wrap}.inst button{margin-left:0;width:100%}}
@media(display-mode:standalone){.inst{display:none!important}}
"""
PWA_SW = "self.addEventListener('install',function(){self.skipWaiting()});self.addEventListener('fetch',function(){});\n"

def pwa_files(slug, short, name, inside=False, preply=False):
    """Writes s/<slug>/manifest.webmanifest and a pass-through service worker (no caching)."""
    os.makedirs(f"{ROOT}/s/{slug}", exist_ok=True)
    man = {"name": f"{name} · Real English Errors", "short_name": short, "id": "./", "start_url": "./", "scope": "../../" if inside else "./",  # homework and Fix File stay inside the home screen app
           "display": "standalone", "background_color": "#ffffff", "theme_color": "#3C518A",
           "icons": [{"src": "../../pwa/icon-192.png", "sizes": "192x192", "type": "image/png"},
                     {"src": "../../pwa/icon-512.png", "sizes": "512x512", "type": "image/png"},
                     {"src": "../../pwa/icon-512-maskable.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}]}
    if preply:
        man.update(name=f"{name} · English with Bianca")
        for i, x in enumerate(man["icons"]):
            x["src"] = f"../../pwa/bianca-{(192, 512, 512)[i]}.png"
    json.dump(man, open(f"{ROOT}/s/{slug}/manifest.webmanifest", "w"), indent=1, ensure_ascii=False)
    open(f"{ROOT}/s/{slug}/sw.js", "w").write(PWA_SW)

def preply_page(s):
    """The student page for someone who only knows Bianca from Preply ("look": "preply", Julia): the same page, "English with Bianca" instead of Real English Errors, Preply pink for gold."""
    for a, b in ((r'<div class="topbar"><img src="../../logo-vertical-transparent.png" alt="Real English Errors">', '<div class="topbar"><b class="eb">English with Bianca</b>'), ("../../pwa/apple-touch-icon.png", "../../pwa/bianca-192.png"),
                 ("../../pwa/icon-192.png", "../../pwa/bianca-192.png"), (" · Real English Errors</title>", " · English with Bianca</title>"), (TAIL.split("</footer>")[0] + "</footer>", ""), ("\\nrealenglisherrors.com", ""),
                 ('data-ree="hub"', 'data-ree="hub preply"'), ("#EFBB49", "#FF7AAC"), ("#F6CF78", "#FF9CC1"), ("#E3AE3C", "#F0659A")):
        s = s.replace(a, b)
    left = [m for m in re.findall(r"[^\n]{0,40}(?:real english errors|realenglisherrors|errors\.com)[^\n]{0,40}", re.sub(r"https://realenglisherrors\.github\.io\S*|/\*.*?\*/", "", s, flags=re.S), re.I) if "D.brand" not in m]
    if left:
        sys.exit(f"Preply page: still on it: {left[:3]}")
    return s


def pwa_hint():
    """Card that offers the install: a button where the browser allows a prompt, step-by-step text on iPhone. Hidden once installed."""
    return ('<div class="inst" id="inst"><img src="../../pwa/icon-192.png" alt=""><div><b>Keep this page on your home screen</b>'
            '<small id="insttxt">Then your homework is one tap away, like an app.</small></div><button id="instbtn" type="button">Add to home screen</button></div>'
            '<script>(function(){var c=document.getElementById("inst"),t=document.getElementById("insttxt"),b=document.getElementById("instbtn"),ev=null;'
            'if(matchMedia("(display-mode: standalone)").matches||navigator.standalone)return;'
            'var ua=navigator.userAgent,ios=/iPhone|iPad|iPod/.test(ua)||(navigator.platform==="MacIntel"&&navigator.maxTouchPoints>1);'
            'if("serviceWorker" in navigator)navigator.serviceWorker.register("sw.js").catch(function(){});'
            'addEventListener("beforeinstallprompt",function(e){e.preventDefault();ev=e;c.classList.add("on");b.style.display=""});'
            'b.onclick=function(){if(ev){ev.prompt();ev=null}};'
            'if(ios){var saf=/Safari/.test(ua)&&!/CriOS|FxiOS|EdgiOS/.test(ua);'
            't.textContent=saf?"Tap the Share button below, then \\u201cAdd to Home Screen\\u201d.":"Open this page in Safari, tap Share, then \\u201cAdd to Home Screen\\u201d.";'
            'b.style.display="none";c.classList.add("on")}'
            'addEventListener("appinstalled",function(){c.classList.remove("on")});})()</script>')


WORD = "Cycle"  # set per student from students.json "cycle_word" (e.g. "Round" for a second round)


def week_key(card):
    if "week" in card:
        return (int(card.get("cycle", 1)), int(card["week"]))
    m = re.match(r"^[A-Za-z]*?(\d*)W(\d+)$", card["title"], re.I)
    if not m or card["tag"] != "Homework":
        return None
    return (int(m.group(1) or 1), int(m.group(2)))


# a pair's new homework goes live once for each of them, a few minutes apart: it is on their page when both have it, so nobody gets the other one's
for _p in [s for s in students if s.get("members") and not s.get("shared_homework")]:
    _w = {m: [week_key(c) for c in cards if c["student"] == m and week_key(c)] for m in _p["members"]}
    if all(_w.values()):
        _top = min(max(v) for v in _w.values())
        cards = [c for c in cards if c["student"] not in _w or not week_key(c) or week_key(c) <= _top]


def week_label(k):
    cycle, wk = k
    return f"Week {wk}" if cycle == 1 else f"{WORD} {cycle} · Week {wk}"


def highlights(desc, done=False):
    """Turn the prose description into a few bullets; fall back to the paragraph."""
    t = html.unescape(re.sub(r"<[^>]+>", "", desc))
    m = re.search(r"then practi[cs]e with (.+?)(?:,? and send| ?\. Then send|\.$)", t, re.I)
    practice = m.group(1).strip().rstrip(".") if m else ""
    head = t[: m.start()] if m else t
    items = []
    for g in re.finditer(r"\b(vocabulary and expressions|vocabulary|grammar|pronunciation|numbers)\b(?:\s*\(([^)]*)\))?", head, re.I):
        label = g.group(1).capitalize()
        body = re.sub(r",?\s*and more\b", "", g.group(2) or "").strip()
        items.append((label, body))
    # "vocabulary and grammar" (no brackets) -> two bullets
    if not items and not practice:
        return f'<p class="desc">{desc}</p>'
    if items and not any(x for _, x in items):
        names = " and ".join(l.lower() for l, _ in items)
        lis = f"<li><b>Review</b> this week&rsquo;s {names}</li>"
    else:
        # a label with no words (e.g. just "pronunciation") gets a generic line, never a blank bullet
        items = [(l, x or "the sounds and words from this week\u2019s class") for l, x in items]
        lis = "".join(f'<li><b>{html.escape(l)}</b> {html.escape(x)}</li>' for l, x in items)
    if practice:
        lis += f'<li><b>Practice</b> {html.escape(practice)}</li>'
    if not done:  # the results are already in once the review is live
        lis += '<li><b>Finish</b> by sending your results to Bianca by email and WhatsApp</li>'
    return f'<ul class="hl">{lis}</ul>'


PROMO = """<section class="promo"><p class="eyebrow">The 12-session program</p>
<h2>Ready to fix your errors for good?</h2>
<p class="pl">Practice helps. The program goes further, because everything is built from <em>your</em> own mistakes.</p>
<ul class="hl"><li><b>12 one-to-one sessions</b> of 50 minutes each</li>
<li><b>Your own homework page</b> after every class, made from your errors</li>
<li><b>A take-home Fix File</b> with guided repetition, so the corrections stay</li></ul>
<a class="cta" href="https://www.realenglisherrors.com">See how the program works &rarr;</a></section>"""


def display_title(c):
    k = week_key(c)
    return f"Session {k[1]} Homework" if k else c["title"]


def reviewed(c):
    """Bianca's review of this homework is live: a review always comes with a blank copy of the page (build.sh, publish_page.py)."""
    p = c["href"].removesuffix(".html") + "-blank.html"
    return any(os.path.exists(x) for x in (f"{ROOT}/src/{p}", f"{ROOT}/{p}"))


def card_html(c, href_prefix):
    chips = "".join(f'<span class="chip">{x}</span>' for x in c["chips"])
    return (f'<a class="hero-card" href="{href_prefix}{c["href"]}"><span class="now">This week</span>'
            f'<div class="title">{display_title(c)}</div><div class="subtitle">{c["subtitle"]}</div>'
            f'{highlights(c["desc"], reviewed(c))}'
            f'<span class="cta">{"Review" if reviewed(c) else "Start"} this week&rsquo;s homework &rarr;</span></a>')


def row_html(c, k, href_prefix):
    # k: (cycle, week) or None for extra practice
    if k:
        badge = f'<span class="badge">{k[1]}</span>' if k[0] == 1 else f'<span class="badge alt">{k[0]}&middot;{k[1]}</span>'
        label = f"Session {k[1]}" if k[0] == 1 else f"{WORD} {k[0]} &middot; Session {k[1]}"
    else:
        badge = '<span class="badge alt">&#9733;</span>'
        label = c["title"]
    sub = "Homework" if k else c["tag"]
    return (f'<a class="row" href="{href_prefix}{c["href"]}">{badge}<span class="wk">{label}</span>'
            f'<span class="sub">{sub}</span><span class="go">&rarr;</span></a>')


def fix_counts(path):
    """Card counts from a Fix File's GROUPS data: total, per group, per session. None if the file can't be read (e.g. locked)."""
    side = f"{ROOT}/{path}".replace("%20", " ")
    side = side[:-5] + ".counts.json" if side.endswith(".html") else side + ".counts.json"
    if os.path.exists(side):  # written next to the Fix File by the fix-file skill (the hosted Fix File itself is locked)
        try:
            c = json.load(open(side))
            return {"total": int(c["total"]), "by": c.get("by", {}), "ses": {int(k): v for k, v in c.get("ses", {}).items()}}
        except Exception:
            pass
    try:
        t = open(f"{ROOT}/{path}".replace("%20", " "), encoding="utf-8").read()
        m = re.search(r"(?:const|let|var)\s+GROUPS\s*=\s*(\[.*?\]);\s*\n", t, re.S)
        G = json.loads(m.group(1))
    except Exception:
        return None
    by, ses = {}, {}
    for g in G:
        for it in g["items"]:
            if len(it) > 6 and it[6]:
                continue
            by[g["id"]] = by.get(g["id"], 0) + 1
            try:
                n = int(it[5])
                ses[n] = ses.get(n, 0) + 1
            except Exception:
                pass
    return {"total": sum(by.values()), "by": by, "ses": ses}


FIXCARD_CSS = """<style>
.fixcard{display:flex;flex-direction:column;gap:12px;background:var(--panel);color:#fff;border-radius:22px;padding:22px 22px 20px;margin-top:18px;box-shadow:var(--shadow)}
.fixcard .fc-top{display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap}
.fixcard .fc-eye{margin:0;font-family:'Montserrat',system-ui,sans-serif;font-size:.72rem;font-weight:700;letter-spacing:.18em;color:var(--gold)}
.fixcard .fc-new{margin:0;background:var(--gold);color:#1F2A4D;border-radius:999px;padding:4px 12px;font-size:.74rem;font-weight:800;font-family:'Montserrat',system-ui,sans-serif}
.fixcard .fc-big{display:flex;align-items:baseline;gap:12px}
.fixcard .fc-big b{font-family:'Montserrat',system-ui,sans-serif;font-size:3.4rem;font-weight:800;line-height:1}
.fixcard .fc-big span{font-weight:600;color:#DFE4F4;line-height:1.35}
.fixcard .fc-split{display:flex;gap:6px}
.fixcard .fc-split p{margin:0;flex:1;background:rgba(255,255,255,.1);border-radius:12px;padding:8px 10px;font-size:.78rem;color:#DFE4F4}
.fixcard .fc-split b{display:block;font-size:1.1rem;color:#fff}
.fixcard .fc-note{margin:0;font-size:.86rem;line-height:1.5;color:#C9D1EC}
.fixcard a.fc-go{display:flex;align-items:center;justify-content:center;min-height:48px;border-radius:999px;background:var(--gold);color:#1F2A4D;font-family:'Montserrat',system-ui,sans-serif;font-weight:800;text-decoration:none}
.tl .fc-add{margin-left:0;white-space:nowrap;font-size:.74rem;font-weight:700;color:var(--link)}
@media(max-width:400px){.tl li{gap:9px}.tl .done a.tl-btn,.tl .cur a.tl-btn{font-size:.88rem;padding:10px 14px}}
@media(max-width:340px){.tl .done a.tl-btn,.tl .cur a.tl-btn{font-size:.82rem;padding:10px 12px}.tl .fc-add{font-size:.7rem}}
</style>"""


def fix_card(href, counts, latest):
    """Option A (Nov 26 2026): the Fix File as a card under This week, during the cycle."""
    big = new = split = ""
    if counts:
        n_new = counts["ses"].get(latest, 0)
        new = f'<p class="fc-new">+{n_new} from Session {latest}</p>' if n_new else ""
        big = (f'<div class="fc-big"><b>{counts["total"]}</b><span>words, phrases and patterns so far</span></div>')
        by = counts["by"]
        split = ('<div class="fc-split">' + "".join(f'<p><b>{by.get(k, 0)}</b>{lbl}</p>' for k, lbl in
                 [("grammar", "grammar"), ("vocab", "vocabulary"), ("pron", "pronunciation")]) + "</div>")
    return (f'{FIXCARD_CSS}<section class="fixcard"><div class="fc-top"><p class="fc-eye">YOUR FIX FILE</p>{new}</div>{big}{split}'
            '<p class="fc-note">It grows after every class. At the end of the cycle it&rsquo;s yours to keep, with all your homework inside.</p>'
            f'<a class="fc-go" href="../../{html.escape(href)}">Open my Fix File &rarr;</a></section>')


SALT_FILE = f"{ROOT}/private/salt.txt"
if not os.path.exists(SALT_FILE):
    open(SALT_FILE, "w").write(secrets.token_hex(16))
SALT = open(SALT_FILE).read().strip()


def norm(name):
    # must match the JS normalisation on the landing page (and pwnorm.py)
    from pwnorm import norm_pw
    return norm_pw(name)


def slug_for(name):
    return hashlib.sha256((SALT + ":" + norm(name)).encode()).hexdigest()[:16]


_stale = any(_st.get("slug") != slug_for(_st["name"]) for _st in students)
for _st in students:
    _st["slug"] = slug_for(_st["name"])
ACTIVE = [x for x in students if not x.get("offboarded")]  # offboard.py sets "offboarded": date; their pages are gone
if _stale:  # keep the stored slugs honest, so a page's folder can be found from students.json
    json.dump(students, open(f"{ROOT}/private/students.json", "w"), indent=2, ensure_ascii=False)
    open(f"{ROOT}/private/students.json", "a").write("\n")
assert len({s["slug"] for s in students}) == len(students), "two students normalise to the same name"

MEET_PAGE = """<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Your class</title><style>body{font-family:system-ui,sans-serif;background:#1F2A4D;color:#fff;min-height:100vh;display:flex;align-items:center;justify-content:center;margin:0;text-align:center;padding:24px}
a{display:inline-block;margin-top:18px;padding:14px 26px;border-radius:999px;background:#D9AE4A;color:#1F2A4D;font-weight:700;text-decoration:none;font-size:1.05rem}</style></head>
<body><div><h1 style="font-weight:600;margin:0 0 6px">Joining your class&hellip;</h1><p style="opacity:.8;margin:0">If nothing happens, tap the button.</p>
<a id="go" href="__URL__">Open Google Meet</a></div>
<script>setTimeout(function(){location.replace(document.getElementById("go").href)},400)</script></body></html>"""
# Website students: Wix makes a new Meet link for each booking and emails it. This locked page holds the link of each class and opens the one for the class that is
# next or on now, so an old room never opens. "rooms" comes from Bianca's calendar (sync_calendar.py, or the teacher board).
ROOMS_PAGE = MEET_PAGE.replace('<a id="go" href="__URL__">Open Google Meet</a>', '<a id="go" hidden>Open Google Meet</a>').replace(
    '<script>setTimeout(function(){location.replace(document.getElementById("go").href)},400)</script>', """<script>(function(){var R=__ROOMS__,n=Date.now(),k=Object.keys(R).map(function(t){return[+new Date(t),R[t]]}).filter(function(x){return x[0]>n-50*6e4}).sort(function(a,b){return a[0]-b[0]})[0],g=document.getElementById("go");
if(k&&k[1]){g.href=k[1];g.hidden=false;setTimeout(function(){location.replace(g.href)},400)}
else{document.querySelector("h1").textContent="No class link right now";document.querySelector("p").textContent="Your link is also in your booking email."}})()</script>""").replace("</style>", "[hidden]{display:none!important}</style>")
for _st in students:
    if _st.get("site"):
        _st["meet"] = "rooms"
os.makedirs(f"{ROOT}/private/meet", exist_ok=True)
for _f in os.listdir(f"{ROOT}/private/meet"):
    os.remove(f"{ROOT}/private/meet/{_f}")
_lines = []
_members = {m for x in students for m in x.get("members", [])}
for _st in ACTIVE:
    if _st["meet"] and _st["id"] not in _members:
        open(f"{ROOT}/private/meet/meet-{_st['id']}.html", "w").write(
            ROOMS_PAGE.replace("__ROOMS__", json.dumps({**{t: "" for t in _st.get("upcoming_classes") or []}, **(_st.get("rooms") or {})}, sort_keys=True)) if _st.get("site")
            else MEET_PAGE.replace("__URL__", html.escape(_st["meet"], quote=True)))
        _lines.append(f"meet-{_st['id']}|{_st.get('meet_pw', _st['name'])}")
open(f"{ROOT}/private/meet/list.txt", "w").write("\n".join(_lines) + ("\n" if _lines else ""))

NEXT_JS = """<script>(function(){var e=document.querySelector(".nextc");if(!e)return;var now=new Date(),L=((e.getAttribute("data-ts")||"")+" "+e.getAttribute("data-t")).split(" ").filter(Boolean).map(function(x){return new Date(x)}).filter(function(x){return !isNaN(x)&&x>now}).sort(function(a,b){return a-b}),d=L[0];if(!d)return;
var z=e.getAttribute("data-z"),o={weekday:"short",month:"short",day:"numeric"},t={hour:"numeric",minute:"2-digit"};if(z){o.timeZone=z;t.timeZone=z;}
e.querySelector("b").textContent=d.toLocaleDateString("en-US",o)+" \u00b7 "+d.toLocaleTimeString("en-US",t);e.style.display="block";})()</script>"""


def next_chip(st):
    nc = st.get("next_class") or ""
    if not nc and not st.get("upcoming_classes"):
        return ""
    z = f' data-z="{html.escape(st["tz"])}"' if st.get("tz") else ""
    ts = " ".join(st.get("upcoming_classes") or [])  # all upcoming classes: the page picks the next one, so it never goes blank after a class
    tsa = f' data-ts="{html.escape(ts)}"' if ts else ""
    return f'<div class="nextc" data-t="{html.escape(nc)}"{tsa}{z}><i>Next class</i><b></b></div>'


PAY_JS = """<script>(function(){var bar=document.querySelector(".paybar[data-pay]");if(!bar)return;var P;try{P=JSON.parse(bar.getAttribute("data-pay"))}catch(e){return}
var M=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"],n=new Date(),td=n.getFullYear()+"-"+("0"+(n.getMonth()+1)).slice(-2)+"-"+("0"+n.getDate()).slice(-2);
function f(d){return M[+d.slice(5,7)-1]+" "+(+d.slice(8))}function fl(a){return a.map(f).join(", ")}function c(k){return k+(k==1?" class":" classes")}
var pays=(P.pays||[]).slice().sort(function(x,y){return x.date<y.date?1:-1}),paid=P.paid||[],owed=P.owed||[],free=P.free||[],cal=(P.cal||[]).filter(function(d){return free.indexOf(d)<0});
if(!(pays.length||paid.length||owed.length)){var m0=bar.querySelector(".more"),t0=bar.querySelector("summary small");if(m0)m0.remove();if(t0)t0.remove();return}
var due=owed.slice();cal.forEach(function(d){if(d<td&&paid.indexOf(d)<0&&due.indexOf(d)<0)due.push(d)});due.sort();
var pre=paid.filter(function(d){return d>=td}).sort(),cov={};
/* prepay students: held-but-unpaid classes are owed on their own; a prepayment is always N classes AHEAD (the next unpaid calendar classes), never mixed with held ones */
var N=+P.prepay||0,nxt=[];if(N)nxt=cal.filter(function(d){return d>=td&&paid.indexOf(d)<0&&due.indexOf(d)<0}).sort().slice(0,N);
var needPre=N&&!pre.length,nowDue=due.length+(needPre?N:0);pays.forEach(function(p){(p.dates||[]).forEach(function(d){cov[d]=1})});
var earlier=paid.filter(function(d){return !cov[d]}).sort();
var h='<div class="ptiles"><div class="'+(due.length?"due":"")+'"><small>You owe</small><b>'+(due.length?c(due.length):"Nothing")+'</b>'+(due.length?'<span>'+fl(due)+'</span>':'<span>All held classes are paid</span>')+'</div>'
+'<div><small>Prepaid</small><b>'+c(pre.length)+'</b>'+(pre.length?'<span>'+fl(pre)+'</span>':'<span>None left</span>')+'</div></div>';
if(N&&(nowDue||nxt.length)){h+='<h4>Next payment</h4>';var from=nxt.length?' from '+f(nxt[0])+(nxt.length<N?' (and the following classes)':' to '+f(nxt[nxt.length-1])):'';
if(nowDue){var parts=[];if(due.length)parts.push(c(due.length)+' already held');if(needPre)parts.push('your next '+c(N)+from);
h+='<div class="prow due"><div><b>Due now</b><span>'+c(nowDue)+'</span></div><small>'+parts.join(' + ')+'</small></div>'}
else h+='<div class="prow"><div><b>Due by '+f(nxt[0])+'</b><span>'+c(N)+'</span></div><small>Your next '+c(N)+from+'</small></div>'}
if(pays.length||earlier.length){h+='<h4>Your payments</h4>';
pays.forEach(function(p){h+='<div class="prow"><div><b>'+f(p.date)+'</b><span>'+c(p.classes)+'</span></div>'+((p.dates&&p.dates.length)?'<small>Paid for: '+fl(p.dates)+'</small>':'')+'</div>'});
if(free.length)h+='<div class="prow"><div><b>No charge</b><span>'+c(free.length)+'</span></div><small>'+fl(free)+'</small></div>';
if(earlier.length)h+='<div class="prow"><div><b>Earlier</b><span>'+c(earlier.length)+'</span></div><small>Paid for: '+fl(earlier)+'</small></div>'}
bar.querySelector(".pdetail").innerHTML=h;
var hd=bar.querySelector(".pb-head");hd.textContent=due.length?"You owe "+c(due.length)+(needPre?" + "+c(N)+" to prepay":""):needPre?"Next payment: "+c(N)+(nxt.length?" by "+f(nxt[0]):""):(pre.length?c(pre.length)+" prepaid":"All your classes are paid");
bar.classList.toggle("due",nowDue>0);bar.querySelector("summary i").innerHTML=nowDue?"!":"&#10003;"})()</script>"""


def pay_bar(pay, booked=None):
    """The payment line under the header (tap to expand): what you owe, what is prepaid, and every payment with the classes it covered.
    Never shows prices. The numbers are worked out in the browser from today's date, so classes held since the last build count by themselves."""
    e = html.escape
    if pay.get("status") == "paid":
        head = f'Paid through {e(pay["through"])}'
    elif pay.get("status") == "via":
        head = f'Payments go through {e(pay["via"])}'
    elif pay.get("status") == "info":
        head = e(pay["head"])
    else:
        head = "Payments"
    pays = pay.get("payments") or []
    data = {"pays": pays, "paid": pay.get("paid_dates", []), "owed": pay.get("owed_dates", []), "cal": booked or [], "prepay": pay.get("prepay"), "free": pay.get("free_dates", [])}
    due = pay.get("status") == "due"
    show = pay.get("status") != "via" and (data["paid"] or data["owed"] or pays or (pay.get("status") == "info" and data["cal"]))
    more = '<div class="more"><div class="pdetail"></div><p class="pnote">Questions about your payments? Message Bianca.</p></div>' if show else ""
    tip = "<small>Details <span class='pb-arr'>&#9662;</span></small>" if more else ""
    attr = f" data-pay='{html.escape(json.dumps(data), quote=True)}'" if show else ""
    bar = (f'<div class="paybar{" due" if due else ""}"{attr}><details><summary><i>{"!" if due else "&#10003;"}</i>'
           f'<b class="pb-head">{head}</b>{tip}</summary>{more}</details></div>')
    return bar + (PAY_JS if show else "")


def pay_html(pay):
    e = html.escape
    strip = ""
    pd_, od_ = pay.get("paid_dates", []), pay.get("owed_dates", [])
    if pd_ or od_:
        td = datetime.date.today().isoformat()
        chips = "".join(
            f'<span class="{"p" if d in pd_ else ""}{" h" if d <= td else ""}" title="{d}: {"paid" if d in pd_ else "not paid yet"}">'
            f'{d[5:].replace("-", "/")}</span>' for d in sorted(set(pd_) | set(od_)))
        strip = (f'<div class="pstrip">{chips}</div>'
                 '<div class="legend">Each circle is a class. Filled = paid. Outline = not paid yet. Ring = class already held.</div>')
    if pay.get("status") == "paid":
        head = f'<b>Paid through {e(pay["through"])}</b><small>Thank you!</small>'
    elif pay.get("status") == "via":
        head = f'<b>Payments go through {e(pay["via"])}</b>'
    elif pay.get("status") == "info":
        head = f'<b>{e(pay["head"])}</b>'
    else:
        head = f'<b>Payments</b><small>{e(pay.get("detail", ""))}. Message Bianca if you have any questions.</small>'
    cls = "pay due" if pay.get("status") == "due" else "pay"
    return f'<div class="{cls}"><i>{"!" if cls.endswith("due") else "&#10003;"}</i><div>{head}{strip}</div></div>'


import zipfile


def keep_pack(st, members=None):
    """One zip with the student's Fix File and every homework as a blank copy (the locked pages: no unlocked copy ever goes into the public repo)."""
    if not st.get("handover") or st.get("keep"):  # "Download everything" on the road has it already. Only from hand-over until offboarding (keeps the public repo small)
        return ""
    # Nov 26 2026: the final Fix File holds every homework page (embed_homework.py), so the student downloads ONE file.
    if st.get("fixfile") and os.path.exists(f"{ROOT}/{st['fixfile']}"):
        fname = f"{st['name']} - Fix File.html"
        return ('<div class="sec"><h2>Keep your work</h2></div><p class="desc" style="margin-top:0">Download your Fix File to your phone or computer. '
                'Every homework page from our cycle is saved inside it, so you can practice any week again, anytime.</p>'
                f'<div class="btns" style="margin-top:14px"><a class="btn" href="../../{html.escape(st["fixfile"])}" download="{html.escape(fname, quote=True)}"><i></i>Download my work</a></div>')
    ids = [m["id"] for m in members] if members else [st["id"]]
    files, seen = [], set()
    for c in cards:
        if c["student"] in ids and c["href"] != st.get("fixfile") and c["href"] not in seen and os.path.exists(f"{ROOT}/{c['href']}".replace("%20", " ")):
            k = week_key(c)
            who = next((m["name"] for m in members if m["id"] == c["student"]), "") if members else ""
            nm = (f"{WORD} {k[0]} " if k and k[0] > 1 else "") + (f"Session {k[1]} Homework" if k else c["title"])
            seen.add(c["href"])
            files.append((f"{ROOT}/{c['href']}".replace("%20", " "), f"Homework/{(who + ' - ') if who else ''}{nm}.html"))
    if st.get("fixfile") and os.path.exists(f"{ROOT}/{st['fixfile']}"):
        files.append((f"{ROOT}/{st['fixfile']}", f"{st['name']} - Fix File.html"))
    if not files:
        return ""
    name = f"{re.sub(r'[^A-Za-z0-9]+', '-', unicodedata.normalize('NFD', st['name']).encode('ascii', 'ignore').decode()).strip('-')}-Real-English-Errors.zip"
    readme = (f"Real English Errors: {st['name']}'s work\n\nOpen any file in your browser. Type your first name to unlock it.\n"
              "Every homework starts blank, so you can do it again as often as you like.\n")
    with zipfile.ZipFile(f"{ROOT}/s/{st['slug']}/{name}", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(zipfile.ZipInfo("Read me.txt", (2026, 1, 1, 0, 0, 0)), readme)
        for src, arc in sorted(set(files), key=lambda x: x[1]):
            zi = zipfile.ZipInfo(arc, (2026, 1, 1, 0, 0, 0)); zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, open(src, "rb").read())
    n_hw = sum(1 for _, a in files if a.startswith("Homework/"))
    what = ("your Fix File and " if st.get("fixfile") else "") + (f"all {n_hw} homework pages" if n_hw != 1 else "your homework page")
    return (f'<div class="sec"><h2>Keep your work</h2></div><p class="desc" style="margin-top:0">Download {what} to your computer. '
            'Each homework opens blank, so you can do it again whenever you like.</p>'
            f'<div class="btns" style="margin-top:14px"><a class="btn" href="{html.escape(name)}" download><i></i>Download my work</a></div>')


# Bianca's contact details live in private/contact.json (gitignored), not in this file: {"whatsapp": "1604...", "email": "..."}
_contact = json.load(open(f"{ROOT}/private/contact.json"))
WHATSAPP, EMAIL = _contact["whatsapp"], _contact["email"]
TQ = [("start", "When we started, what did you want to change about your English?", ""),
      ("now", "What feels different now?", "A moment when you noticed it is perfect."),
      ("fix", "Is there a fix you catch yourself using?", "Your Fix File can jog your memory."),
      ("friend", "What would you tell someone who's thinking about doing a cycle?", ""),
      ("better", "Is there anything you'd change about the program?", "This one is just for me, and honest answers help the most.")]

TSTYLE = """<style>.tform .tq{display:block;margin:18px 0 0}.tform .tq b{display:block;font-weight:700;font-size:.95rem}.tform .tq small{display:block;color:var(--dim);font-size:.82rem;margin-top:2px}
.tform textarea{display:block;width:100%;margin-top:8px;font:inherit;font-size:.95rem;padding:12px 16px;border:0;border-radius:18px;background:var(--card);color:var(--ink);resize:vertical}
.tform textarea:focus{outline:2px solid var(--gold)}.tps{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}.tp{display:inline-flex;gap:6px;align-items:center;padding:7px 14px;border-radius:999px;background:var(--card);font-size:.86rem;cursor:pointer}</style>"""


def share_section(st):
    """Replaces the testimonial form: the one sharing picture (Bianca, Dec 29, 2026: "let's do the one share image for socials") + the same fixed message for everyone.
    On a page with "inside" the Share part has the picture already (share_two), so nothing here. The picture lives in private/share/<id>/public.png (made with the sharing-image skill) and is copied next to the student's page."""
    if not st.get("handover") or st.get("inside"):
        return ""
    src = f"{ROOT}/private/share/{st['id']}"
    if not os.path.exists(f"{src}/public.png"):
        return ""
    os.makedirs(f"{ROOT}/s/{st['slug']}", exist_ok=True)
    for a, b in (("public.png", "share-public.png"),):
        # plain read/write: macOS fcopyfile fails with "Resource deadlock avoided" on Desktop files (iCloud / file provider)
        with open(f"{src}/{a}", "rb") as fi, open(f"{ROOT}/s/{st['slug']}/{b}", "wb") as fo:
            shutil.copyfileobj(fi, fo)
    pub = st.get("public_code", "")
    n_ses = int(st.get("homeworks", 10)) + 2
    t2 = (f"I just finished {n_ses} sessions with Bianca at Real English Errors. If you'd like to find your own real English errors:\n"
          f"\U0001F4C5 Book at realenglisherrors.com and mention the code {pub}")
    def card(title, desc, img, text, name):
        return (f'<div class="sharec"><h3>{title}</h3><p>{desc}</p><img src="{img}" alt="Your results picture" loading="lazy">'
                f'<div class="shbtns"><a class="btn" href="{img}" download="{name}">Download</a>'
                f'<button type="button" class="btn ghost" data-copy="{html.escape(text, quote=True)}">Copy message</button></div></div>')
    return ('<div class="sec"><h2>Share what you learned</h2><small>Only if you want to. The picture never shows your errors.</small></div>'
            + card("To post anywhere", "Your results with no name on it, for groups or social media.", "share-public.png", t2, "my-results.png")
            + SHARE_JS)


SHARE_JS = """<style>.sharec{background:var(--card);border-radius:24px;padding:18px;margin-bottom:14px}.sharec h3{font-weight:800;letter-spacing:-.02em;font-size:1.15rem}
.sharec p{color:var(--dim);font-size:.9rem;margin:4px 0 12px}.sharec img{display:block;width:100%;max-width:300px;max-height:420px;object-fit:cover;object-position:top;border-radius:14px;margin:0 auto 14px}
.shbtns{display:flex;gap:10px;flex-wrap:wrap}.shbtns .btn{flex:1;justify-content:center;min-height:48px;cursor:pointer;font-family:inherit}
.btn.ghost{background:transparent;border:2px solid var(--fill);color:var(--ink)}</style>
<script>document.addEventListener("click",function(e){var b=e.target.closest("[data-copy]");if(!b)return;var t=b.getAttribute("data-copy");
function ok(){var o=b.textContent;b.textContent="Copied!";setTimeout(function(){b.textContent=o},1800)}
if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(ok,fb)}else fb();
function fb(){var a=document.createElement("textarea");a.value=t;a.style.position="fixed";a.style.opacity="0";document.body.appendChild(a);a.select();try{document.execCommand("copy");ok()}catch(x){}a.remove()}});</script>"""


def testimonial(st, n_hw):
    """Hand-over only: a short, open testimonial form. It sends to Bianca the same way the homework does (WhatsApp, email or copy)."""
    if not st.get("handover"):
        return ""
    e, first = html.escape, st["name"].split(" ")[0]
    facts = " · ".join(x for x in [f"{st.get('homeworks', 10) + 2} sessions", (f"{n_hw} homework pages" if n_hw != 1 else "1 homework page") if n_hw else "", "your Fix File"] if x)
    qs = "".join(f'<label class="tq"><b>{e(q)}</b>{f"<small>{e(h)}</small>" if h else ""}<textarea data-k="{k}" rows="3"></textarea></label>' for k, q, h in TQ)
    perm = "".join(f'<label class="tp"><input type="radio" name="perm" value="{e(v)}"{" checked" if i == 0 else ""}> {e(v)}</label>'
                   for i, v in enumerate([f"{first} and my country", "My initials only", "No name", "Please keep it private"]))
    return f"""<div class="sec"><h2>Share your experience</h2></div>
<div class="tform" id="tform"><p class="desc" style="margin-top:0">Looking back on our cycle: {e(facts)}. If you'd like to, tell me in your own words how it went.
Honest answers help other learners decide, and help me make the program better. Short answers are perfect, and you can skip any question.</p>
{qs}<p class="tq"><b>If I share your words, how should I sign them?</b></p><div class="tps">{perm}</div>
<div class="btns"><a class="btn gold" id="twa" href="#"><i></i>Send on WhatsApp</a><a class="btn" id="tem" href="#"><i></i>Send by email</a><a class="btn" id="tcp" href="#"><i></i>Copy</a></div>
<p class="desc" id="tmsg" role="status"></p></div>
{TSTYLE}
<script>(function(){{var K="ree-testimonial-{e(st['slug'])}",f=document.getElementById("tform"),T=f.querySelectorAll("textarea");
try{{var d=JSON.parse(localStorage.getItem(K)||"{{}}");T.forEach(function(t){{t.value=d[t.dataset.k]||""}})}}catch(x){{}}
f.addEventListener("input",function(){{var d={{}};T.forEach(function(t){{d[t.dataset.k]=t.value}});try{{localStorage.setItem(K,JSON.stringify(d))}}catch(x){{}}}});
function msg(){{var out=["Testimonial from {e(st['name'])}",""];T.forEach(function(t){{if(t.value.trim()){{out.push(t.closest(".tq").querySelector("b").textContent+(t.dataset.k==="better"?" (private)":""));out.push(t.value.trim());out.push("")}}}});
var p=f.querySelector("input[name=perm]:checked");out.push("Sign it: "+(p?p.value:""));return out.join("\\n")}}
function empty(){{return ![].some.call(T,function(t){{return t.value.trim()}})}}
function say(t){{document.getElementById("tmsg").textContent=t}}
document.getElementById("twa").onclick=function(ev){{ev.preventDefault();if(empty())return say("Write a few words first.");window.open("https://wa.me/{WHATSAPP}?text="+encodeURIComponent(msg()),"_blank");say("Thank you so much!")}};
document.getElementById("tem").onclick=function(ev){{ev.preventDefault();if(empty())return say("Write a few words first.");location.href="mailto:{EMAIL}?subject="+encodeURIComponent("My Real English Errors cycle")+"&body="+encodeURIComponent(msg());say("Thank you so much!")}};
document.getElementById("tcp").onclick=function(ev){{ev.preventDefault();if(empty())return say("Write a few words first.");navigator.clipboard.writeText(msg()).then(function(){{say("Copied. Paste it to me on WhatsApp or email. Thank you!")}},function(){{say("Copy didn't work here. Try WhatsApp or email.")}})}};
}})()</script>"""


# --- the student's own page (Bianca, Dec 28, 2026): "something so clean and intuitive that it's motivating and a pleasure to use" ---
# The first screen is the mountain and the one step for now. Under it "Your roadmap": every session, words first, faint until it is done. Join is always
# at the top with the next class. Fix File, Payments and Share are buttons on the front; the archive and the rest are at the end. Nothing moves. Shapes and colours: look.css.
CALM_JS = """<script>(function(){
var $=function(q,e){return (e||document).querySelector(q)},all=function(q,e){return [].slice.call((e||document).querySelectorAll(q))};
var S=$(".steps"),K=all(".jc",S),c=$("[data-t]",S),h=$("[data-hw]",S),alt=$("[data-alt]",S),end=$("[data-end]",S),J=$(".joinbar"),now=new Date(),next=null,IN=document.body.hasAttribute("data-inside"),T0=Date.now();
function get(k){try{return localStorage.getItem(k)}catch(x){return null}}
function dates(){if(!c)return;next=(c.getAttribute("data-ts")+" "+c.getAttribute("data-t")).split(" ").filter(Boolean).map(function(x){return new Date(x)}).filter(function(x){return x>now-50*6e4}).sort(function(a,b){return a-b})[0];
var rm=c.getAttribute("data-rm");if(rm!==null){var ok=!!next&&rm.split(" ").some(function(x){return +new Date(x)===+next});[$('a[href*="/meet-"]',c),J&&$("a",J)].forEach(function(a){if(a)a.style.display=ok?"":"none"})} /* website students: no link for this class, no Join */
if(!next&&IN&&(c.getAttribute("data-t")||c.getAttribute("data-ts"))){$("p",c).textContent="";if(J)$("small",J).textContent=""} /* the last known class is over */
if(next){var z=c.getAttribute("data-z"),o={weekday:"short",month:"short",day:"numeric"},t={hour:"numeric",minute:"2-digit"};if(z){o.timeZone=z;t.timeZone=z}
var D=next.toLocaleDateString("en-US",o),T=next.toLocaleTimeString("en-US",t);if(D===now.toLocaleDateString("en-US",o))D="Today";$("p",c).textContent=D+" \\u00b7 "+T;
if(J){$("small",J).innerHTML="";$("small",J).append(D,document.createElement("br"),T)}
/* the classroom door: in the last hour the step is the class, with one line that counts down */
var m=Math.ceil((next-now)/6e4);if(IN&&m<=60)$("p",c).append(document.createElement("br"),m>0?"Your class starts in "+m+(m===1?" minute":" minutes"):"Your class has started")/*bar*/}}
dates();
var f,rev,sent,cur,DH;
function hw(){f=h&&h.getAttribute("data-hw");rev=h&&h.getAttribute("data-rev")==="1";sent=h&&!rev&&get("ree-sent:"+f);DH=h&&!rev&&+h.getAttribute("data-dl");cur=$(".rm .cur:not([hidden])")}hw();
/*duo*/
/* the one step for now */
function pick(){
if(end&&!next)return end;
if(next&&next-now<60*6e4)return c;                      /* an hour before class until it ends: Join */
if(alt)return alt;                                      /* no homework this session, or the final sessions: the Fix File */
if(!h)return c||K[0];
if(rev)return get("ree-seen:"+f)?c||h:h;
if(sent)return c||h;
var due=h.getAttribute("data-due");
return due&&now-new Date(due+"T23:59:59")>864e5?c||h:h}
function mark(){$("p",h).textContent="Sent";$("a",h).textContent="Open";if(cur)cur.className="done"}if(sent)mark();
all('.jc[data-rev="1"]').forEach(function(k){var g=k.getAttribute("data-hw");all('a[href$="'+g+'"]').forEach(function(a){a.addEventListener("click",function(){try{localStorage.setItem("ree-seen:"+g,"1")}catch(x){}})})});
/* the deadline: so many hours before the class this homework is for, which is the first class after the day it was made. A moved class moves it. Homework made less than
   two days before class gets half that time, so nobody opens it already late */
var dl=null,cz=c&&c.getAttribute("data-z")||undefined;
/* the day a homework was made and the day of a class are Bianca's days (as on the board); what the student reads is in their own time */
function bday(x){return new Intl.DateTimeFormat("en-CA",{timeZone:"America/Vancouver",year:"numeric",month:"2-digit",day:"2-digit"}).format(x)}
function day(x){return new Intl.DateTimeFormat("en-CA",{timeZone:cz,year:"numeric",month:"2-digit",day:"2-digit"}).format(x)}
function deadline(){dl=null;if(!DH||!c)return;var FX=h.getAttribute("data-done");var made=h.getAttribute("data-made"),due=h.getAttribute("data-due"),was=due&&bday(new Date(new Date(due+"T20:00:00Z").getTime()+864e5)),
L=(c.getAttribute("data-ts")+" "+c.getAttribute("data-t")).split(" ").filter(Boolean).map(function(x){return new Date(x)}).sort(function(a,b){return a-b}),k=L.filter(function(x){return bday(x)>made})[0];
if(!FX)if(!k||was&&was<bday(now)&&bday(k)>was){try{localStorage.removeItem("ree-dl:"+f)}catch(x){}return}                /* its class is already over */
dl=FX?new Date(FX):new Date(k-(k-new Date(made+"T20:00:00Z")<48*36e5?DH/2:DH)*36e5);   /* data-done: the class was moved after the homework went to Bianca, so it stays closed */
try{localStorage.setItem("ree-dl:"+f,String(+dl))}catch(x){}
var t=dl.toLocaleTimeString("en-US",{hour:"numeric",minute:"2-digit",timeZone:cz}).replace(":00",""),n=Math.round((new Date(day(dl))-new Date(day(now)))/864e5),p=$("p",h),
d=dl.toLocaleDateString("en-US",n<7?{weekday:"long",timeZone:cz}:{weekday:"short",month:"short",day:"numeric",timeZone:cz});p.className="";
if(sent)return;
if(dl<=now){p.textContent="You can still send it. You\u2019ll get your review, maybe after class.";return}
if(!n){p.textContent="Your answers are sent today at "+t;p.className="hot";return}
p.textContent="";var b=document.createElement("b");b.textContent=n+(n===1?" day left":" days left");p.append(b,document.createElement("br"),"Your answers are sent "+(n===1?"tomorrow":d)+", "+t)}
deadline();
/*duo2*/var N;function step(){N=pick();K.forEach(function(k){k.hidden=k!==N});
if(J)J.hidden=N===c}                                    /* one Join at a time */
step();
if(IN){
try{localStorage.setItem("ree-home",location.href.split("#")[0])}catch(x){}
/* homework started on this phone: Continue */
var word=function(){if(!h||rev||sent)return;try{var v=JSON.parse(get(h.getAttribute("data-key"))||"{}").v||{};if(Object.keys(v).some(function(k){return v[k]&&String(v[k]).trim()}))$("a",h).textContent="Continue"}catch(x){}};word();
/* Review opens the review, Homework opens the homework: they are one page */
all("a[data-rk]").forEach(function(a){a.addEventListener("click",function(){try{localStorage.setItem(a.getAttribute("data-rk")+":review",a.getAttribute("data-rv"))}catch(x){}})});
/* close to class: once a minute look if the class was moved or cancelled, so an open page never counts down to a class that is not there */
var look=function(){if(!c||!next||next-Date.now()>75*6e4||document.hidden||location.search)return;fetch(location.href.split("#")[0],{cache:"no-store"}).then(function(r){return r.ok?r.text():""}).then(function(t){if(!t)return;
var n=new DOMParser().parseFromString(t,"text/html").querySelector(".steps [data-t]"),w=function(e){return e?e.getAttribute("data-t")+"|"+e.getAttribute("data-ts")+"|"+e.getAttribute("data-rm"):""};if(w(n)!==w(c))location.reload()}).catch(function(){})};
var tick=function(){now=new Date();next=null;dates();deadline();step()};
/* sent, or folded away: the step for now follows at once */
var after=function(){if(h&&!rev&&!sent&&get("ree-sent:"+f)){sent=true;mark()}tick();word()};addEventListener("ree-sent",after);addEventListener("ree-shut",after);
look();setInterval(function(){tick();look()},6e4);
document.addEventListener("visibilitychange",function(){if(!document.hidden){tick();look()}})}
if(N===h&&rev){var r=$(".rm li[data-l] .rv");if(r)r.classList.add("nw")}
if(N===c||N===alt){var p=$(".rm [data-push]");if(p)p.className="cur"}
/* the buttons on the front: a tap opens the part under them, another tap closes it; the arrow folds the buttons away (remembered on this phone) */
var G=$(".tools"),B=all("[data-open]",G),P=all(".panel",G),F=$(".fold",G);
function open(id){P.forEach(function(p){p.hidden=p.id!==id});B.forEach(function(b){b.setAttribute("aria-expanded",String(b.getAttribute("data-open")===id))})}
B.forEach(function(b){b.onclick=function(){open(b.getAttribute("aria-expanded")==="true"?"":b.getAttribute("data-open"))}});
function fold(on){G.classList.toggle("shut",on);F.setAttribute("aria-expanded",String(!on));if(on)open("")}
F.onclick=function(){var on=!G.classList.contains("shut");fold(on);try{localStorage.setItem("ree-fold",on?"1":"")}catch(x){}};
if(get("ree-fold"))fold(true);
if($(".paybar.due")){G.classList.add("due");var q=$('[data-open="p-pay"]',G);q.classList.add("due");q.setAttribute("aria-label","Payments: something to pay")}
all("[data-go]").forEach(function(b){b.onclick=function(){if(b.getAttribute("data-go")==="share"){var w=$("#share"),o=$('[data-open="p-share"]');if(w)w.click();else{if(o.getAttribute("aria-expanded")!=="true")o.click();$(".tools").scrollIntoView()}}else $("#rest").scrollIntoView()}});
var pd=$(".paybar details");if(pd)pd.open=true;
addEventListener("pageshow",function(e){if(!e.persisted)return;if(!IN||Date.now()-T0>6e5||(h&&!rev&&!sent&&get("ree-sent:"+f)))return location.reload();now=new Date();tick();word()});
})()</script>"""

SHARE_PIC_JS = """<script>(function(){
/* Share: a picture of where the student is now, and one line of text. No price, no code, no steps (Bianca: "I don't want it just to feel like an ad"). */
var b=document.getElementById("share");if(!b)return;var D=JSON.parse(b.getAttribute("data-s")),file=null;
var logo=new Image();logo.onload=draw;logo.src=document.querySelector(".topbar img").src;if(document.fonts)document.fonts.load("800 40px Montserrat").then(draw,draw);
function draw(){if(!logo.complete||!logo.naturalWidth)return;var W=1080,H=1350,c=document.createElement("canvas");c.width=W;c.height=H;var x=c.getContext("2d"),F="Montserrat, Arial, sans-serif";
x.fillStyle="#2B3656";x.fillRect(0,0,W,H);x.drawImage(logo,84,84,132,132*logo.naturalHeight/logo.naturalWidth);
function t(s,px,y,f,col,al){x.font=f+" "+F;x.fillStyle=col;x.textAlign=al||"left";x.fillText(s,px,y)}
t(D.week,84,372,"600 34px","#FFFFFF");
if(D.used){t(String(D.num),78,520,"800 140px","#FFFFFF");t(D.reach?"final push so far":"my new floor",84,600,"600 38px","#FFFFFF")}else{t(String(D.worked),78,520,"800 140px","#EFBB49");t("my ceiling",84,600,"600 38px","#FFFFFF")}
/* the same mountain as on the page */
var top=690,tall=450,m=new DOMMatrix([W/390,0,0,tall/240,0,top]),shape=function(d,shut){var q=new Path2D();q.addPath(new Path2D(d+(shut?"V240H0Z":"")),m);return q};
x.fillStyle="rgba(255,255,255,.07)";x.fill(shape(D.c,1));
if(D.used){x.fillStyle=D.green?"rgba(74,162,88,.7)":"rgba(255,255,255,.2)";x.fill(shape(D.f,1))}
if(D.reach){var g=x.createLinearGradient(W*(D.reach-.02),0,W*(D.reach+.06),0);g.addColorStop(0,"rgba(74,162,88,.7)");g.addColorStop(1,"rgba(74,162,88,0)");x.fillStyle=g;x.fill(shape(D.f,1))}
x.strokeStyle="#EFBB49";x.lineWidth=6;x.stroke(shape(D.c));
if(D.used)t("ceiling "+D.worked,W-60,top+tall*(1-D.tall)-28,"600 34px","#FFFFFF","right");
t("realenglisherrors.com",W/2,1262,"700 34px","#FFFFFF","center");
c.toBlob(function(o){if(o)file=new File([o],"my-english.png",{type:"image/png"})},"image/png")}
b.onclick=function(){if(!file)return;var say=function(m){var o=b.textContent;b.textContent=m;setTimeout(function(){b.textContent=o},2200)};
if(navigator.canShare&&navigator.canShare({files:[file]})){navigator.share({files:[file],text:D.text}).catch(function(){});return}
var a=document.createElement("a");a.href=URL.createObjectURL(file);a.download=file.name;a.click();
if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(D.text).then(function(){say("Saved, text copied")},function(){say("Picture saved")});else say("Picture saved")};
})()</script>"""


def homework_source(c):
    """The homework page before it is locked: its numbers and due date are read from it. "" when it is not here."""
    for f in (f"{ROOT}/src/{c['href']}".replace("%20", " "),):
        if os.path.exists(f):
            return open(f, encoding="utf-8").read()
    return ""


def store_key(c):
    """The name under which a homework keeps the student's answers on their phone."""
    m = re.search(r'"storageKey":\s*"([^"]+)"', homework_source(c))
    return html.escape(m[1]) if m else ""


def deadline_attrs(st, c):
    """For the deadline line: how many hours before class, and the day this homework was made (its class is the first one after that day)."""
    if not st.get("deadline") or "/*ree-auto*/" not in homework_source(c):  # homework made before Dec 30, 2026 does not send by itself: its own Due line stays
        return ""
    m = re.search(r'"date":\s*"([A-Z][a-z]+ \d{1,2}, \d{4})"', homework_source(c))
    if not m:
        return ""
    made = f'{datetime.datetime.strptime(m[1], "%B %d, %Y"):%Y-%m-%d}'
    done = deadline_was(st, c, made)
    return f' data-dl="{DEADLINE_HOURS}" data-made="{made}"' + (f' data-done="{done}"' if done else "")


def deadline_was(st, c, made):
    """A class that is moved after the homework went to Bianca does not open the deadline again (Bianca, Dec 29, 2026: "It's done and would need to be done anyway").
    The page that is online still knows the class before the move: when its deadline had passed, the new page keeps that moment. "" = the deadline follows the class."""
    old = WAS.get(st.get("slug"), "")
    card = re.search(rf'data-hw="{re.escape(html.escape(c["href"].split("/")[-1]))}"[^>]*', old)
    if not card or f'data-made="{made}"' not in card[0]:
        return ""
    kept = re.search(r'data-done="([^"]+)"', card[0])
    if kept:
        return kept[1]
    dates = re.search(r'data-t="([^"]*)" data-ts="([^"]*)"', old)
    utc, here = datetime.timezone.utc, datetime.timezone(datetime.timedelta(hours=-7))  # Bianca's day, as in the page's script
    classes = lambda *x: sorted({datetime.datetime.fromisoformat(d) for d in " ".join(x).split()})
    mine = lambda L: next((d for d in L if f"{d.astimezone(here):%Y-%m-%d}" > made), None)
    k = mine(classes(*dates.groups())) if dates else None
    new = classes(st.get("next_class") or "", *(st.get("upcoming_classes") or []))
    if not k or k in new or datetime.datetime.now(utc) > k:  # nothing moved, or the class is over
        return ""
    short = k - datetime.datetime.fromisoformat(made + "T20:00:00+00:00") < datetime.timedelta(hours=48)
    dl = k - datetime.timedelta(hours=DEADLINE_HOURS / 2 if short else DEADLINE_HOURS)
    return dl.astimezone(utc).strftime("%Y-%m-%dT%H:%M:%SZ") if dl <= datetime.datetime.now(utc) else ""


def move_limit():
    """Website students move their own classes on Wix. How long before class is read from the booking rules there, never typed in (kept in private/site_rules.json for when Wix can't be reached)."""
    global MOVE
    if MOVE is None:
        f = f"{ROOT}/private/site_rules.json"
        try:
            call = lambda u, b, h={}: json.load(urllib.request.urlopen(urllib.request.Request("https://www.wixapis.com/" + u, json.dumps(b).encode(), {"Content-Type": "application/json", **h}), timeout=15))
            t = call("oauth2/token", {"clientId": "eb0006da-0798-43d4-9972-f524910bbf35", "grantType": "anonymous"})["access_token"]
            R = [(x["name"], x["bookingPolicy"]["reschedulePolicy"]) for x in call("bookings/v2/services/query", {"query": {}}, {"Authorization": t})["services"]]
            mins = lambda word: max([r["latestRescheduleInMinutes"] if r.get("limitLatestReschedule") else 0 for n, r in R if word in n and r.get("enabled")], default=None)
            MOVE = {"cycle": mins("Cycle"), "saturday": mins("Saturday")}
        except Exception:
            MOVE = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
    return MOVE


MOVE, WAS = None, {}


def due_of(src):
    """(day as 2026-12-27 or "", words) from a homework's own Due line, which already follows the calendar."""
    m = re.search(r'class="due">Due: ([^<]+)<', src)
    if not m:
        return "", ""
    d, made = re.search(r"([A-Z][a-z]+) (\d{1,2})$", m[1]), re.search(r'"date":\s*"([A-Z][a-z]+ \d{1,2}, \d{4})"', src)
    try:
        start = datetime.datetime.strptime(made[1], "%B %d, %Y")
        day = datetime.datetime.strptime(f"{d[1]} {d[2]}, {start.year}", "%B %d, %Y")
        if (start - day).days > 180:
            day = day.replace(year=start.year + 1)
        return f"{day:%Y-%m-%d}", f"Due {day:%a, %b} {day.day}"
    except (TypeError, ValueError):
        return "", f"Due {m[1]}"


def photo_css():
    """Bianca's round photo for the homework reviews on the roadmap: the same one as in the homework review (private/review_only.html)."""
    try:
        m = re.search(r"data:image/jpeg;base64,[A-Za-z0-9+/=]+", open(f"{ROOT}/private/review_only.html", encoding="utf-8").read())
    except OSError:
        m = None
    return f"<style>.rm .rv.on i{{background-image:url({m[0]})}}</style>" if m else ""


# Asking for a code (Bianca, Dec 29, 2026: "they can reach out and ask me for a code each time they have someone so it could be like FROMPAULA1").
ASK = "Hi Bianca! I know someone who would like to work on their English with you. Could I have a code for them?"
# The thank-you (Bianca, Dec 29, 2026: "each person who signs up after the consultation should get my original student 10% off their next cycle or a free class to chat and practice their words again", "each friend compounds").
# Same words as in the finished Fix File (Bianca said yes to them on Dec 29, 2026, 5:06 PM).
THANKS = "you get 10% off your next one, or a free class with me to chat and practice your words again."


# The public code on the picture (Bianca, Dec 29, 2026: "the generic code that links to my student as well, so that they still get the benefits if they share it on their page
# to a broader audience"). Never the student's name ("I don't want the shared coupon code to give away their name, really"): "share_code" in private/students.json; no code for students who pay through Preply. The offer is set here, once, and on Wix.
SHARE_OFFER = "50% off"  # settled Dec 29, 2026. Never an amount here: publish.sh stops on amounts


SHARE_LINES = ["Built from my own errors", "Homework made just for me", "All my fixes, mine to keep forever"]  # never "Fix File" here: strangers don't know the word


def share_two(st, prog, first, line):
    """One picture for social media ("actually, let's do the one share image for socials") with the public code. Under it: ask Bianca for a code
    for one person (FROMMARIA1, free consultation). Those are made on Wix one at a time, never shown on a page. The ready message opens WhatsApp; a website student copies it."""
    e = html.escape
    wk, worked, used = prog["hist"][-1]
    n, day = prog["cycle"], prog.get("day")
    num = prog["push_used"] if day == 1 else used
    kinds = prog.get("kinds") or (st.get("first_try") or {}).get("kinds")  # grammar, words, pronunciation: shown only when they add up to the number
    kinds = kinds if kinds and num and sum(kinds) == num else None
    code = "" if through_preply(st) else st.get("share_code") or ""
    data = {"num": num, "all": worked, "kinds": kinds, "lines": SHARE_LINES, "story": line + "\n" + (f"Use my code {code} for {SHARE_OFFER} your first consultation.\n" if code else "") + "realenglisherrors.com", "ask": ASK, "code": code, "brand": st.get("look") != "preply", "offer": f"for {SHARE_OFFER} your first consultation"}
    pre = through_preply(st)  # "preply people don't count" (Bianca, Dec 29, 2026): only the picture, no codes and no thank-yous
    here = st.get("site")
    ask = (f'<button type="button" class="ob" data-ask>Copy a message to me</button>' if here else
           f'<a class="ob" href="https://wa.me/{WHATSAPP}?text={urllib.parse.quote(ASK)}" target="_blank" rel="noopener">Ask me for a code</a>')
    row = lambda k, t, d, b: f'<div class="shx"><h3>{t}</h3><p>{d}</p><button type="button" class="ob" data-share="{k}">{b}</button></div>'
    return (f"<div class=\"shw\" data-s='{e(json.dumps(data), quote=True)}'><h2>{LOVE}</h2>"
            + row("story", "Please help me grow", "A picture to post on your story or anywhere you like. It shows your number, never your errors."
                  + (f" For every person who signs up for a cycle with your code {e(code)}, {THANKS}" if code else ""), "Share on social media")
            + f'<div class="shx"><h3>Have someone in mind?</h3><p>Ask me for a special code, just for them.{" Paste the message to me in our chat." if here else ""} The same thank-you counts, and it adds up with every person.</p>{ask}</div>' * (not pre) + "</div>")


SHARE_TWO_JS = """<script>(function(){
var P=document.querySelector(".shw");if(!P)return;var D=JSON.parse(P.getAttribute("data-s")),F={},logo=new Image();
if(D.brand){logo.onload=make;logo.src=document.querySelector(".topbar img").src}if(document.fonts)Promise.all([document.fonts.load("800 40px Montserrat"),document.fonts.load("600 40px Montserrat")]).then(make,make);
function make(){if(!D.brand||logo.complete&&logo.naturalWidth)draw()}
function draw(){var W=1080,H=1920,c=document.createElement("canvas");c.width=W;c.height=H;var x=c.getContext("2d"),G="#EFBB49",Q="#CED9EF";
function t(s,y,size,w,col,px,al){x.font=w+" "+size+"px Montserrat, Arial, sans-serif";x.fillStyle=col||"#fff";x.textAlign=al||"left";x.letterSpacing=size>120?"-0.015em":"0px";x.fillText(s,px||96,y)}
x.fillStyle="#2B3656";x.fillRect(0,0,W,H);if(D.brand)x.drawImage(logo,96,250,132,132*logo.naturalHeight/logo.naturalWidth);                   /* a story keeps its top and bottom free: the app puts its own buttons there */
var N="#2B3656",y=D.kinds?1100:900,b=function(l,r,w,h,o,f){x.fillStyle=f;x.beginPath();x.roundRect(l,r,w,h,o);x.fill()};
t(String(D.num||D.all),680,260,800,"#fff",84);t(D.num?"real errors and gaps, fixed":"real errors and gaps I'm fixing",762,52,800);
if(D.kinds)D.kinds.forEach(function(n,i){var a=96+i*304;b(a,820,280,180,28,"rgba(255,255,255,.1)");t(String(n),912,78,800,G,a+28);t(["grammar","vocabulary","pronunciation"][i],966,30,600,"#fff",a+28)});
D.lines.forEach(function(s,i){var h=y+i*74;x.strokeStyle=G;x.lineWidth=7;x.lineCap=x.lineJoin="round";x.beginPath();x.moveTo(100,h-14);x.lineTo(113,h-1);x.lineTo(138,h-30);x.stroke();t(s,h,42,600,"#fff",164)});y+=270;x.fillStyle="rgba(206,217,239,.3)";x.fillRect(96,y-44,888,2);y+=50;
if(D.code){t("Use my code",y,42,600);var l=96+x.measureText("Use my code").width+24;x.font="800 44px Montserrat, Arial, sans-serif";b(l,y-53,x.measureText(D.code).width+60,76,38,G);t(D.code,y,44,800,N,l+30);t(D.offer,y+72,42,600);y+=144}
t(D.brand?"realenglisherrors.com":"English with Bianca",y,42,800,G);
c.toBlob(function(o){if(o)F.story=new File([o],"my-english-results.png",{type:"image/png"})},"image/png")}
var ak=P.querySelector("[data-ask]");if(ak)ak.onclick=function(){var o=ak.textContent;if(navigator.clipboard)navigator.clipboard.writeText(D.ask).then(function(){ak.textContent="Copied";setTimeout(function(){ak.textContent=o},2200)},function(){})};
[].forEach.call(P.querySelectorAll("[data-share]"),function(b){b.onclick=function(){var k=b.getAttribute("data-share"),f=F[k],T=D.story;if(!f)return;
var say=function(m){var o=b.textContent;b.textContent=m;setTimeout(function(){b.textContent=o},2200)};
if(navigator.canShare&&navigator.canShare({files:[f]})){navigator.share({files:[f],text:T}).catch(function(){});return}
var a=document.createElement("a");a.href=URL.createObjectURL(f);a.download=f.name;a.click();
if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(T).then(function(){say("Saved, text copied")},function(){say("Picture saved")});else say("Picture saved")}});
})()</script>"""


# ---------- the glass page ("inside": true): Bianca, Dec 29, 2026, chose the clear glass look with the floating glassy bar on top ----------
# FIRST RULE (Bianca: "I do want all the elements visible though and greyed out", "so it's never a mystery what they're getting/doing", "it's very important we
# don't lose this"): from day one the road names every step: each homework, each review, both Production Push days, the finished Fix File, Share.
# road_check.py stops publish.sh when a page misses one. What a gray step will be, in one line, on a tap:
ROAD_NAME = "Your cycle"  # Bianca, Dec 29, 2026: "something like your cycle or your cycle roadmap". Change it here only
SAY = {"hw": "What we worked on in class, for you to practice.", "rv": "Your answers, checked by Bianca, with notes for you.", "push": "We go through everything you\u2019ve learned.",
       "fix": "All your words and patterns, yours to keep.", "keep": "Your Fix File, every homework and every review in one file.", "share": "A picture of your results, to post if you like."}
CHEV = '<svg class="cv" viewBox="0 0 20 20" aria-hidden="true"><path d="M5 8l5 5 5-5"/></svg>'


def glass_road(bywk, latest, total, week, fix, over, keep=None, duo=None):
    """The road (Bianca, Dec 29, 2026, not the winding line): a glass bar that fills with gold, one row a session: Homework, then Review. Gray = still to come, gold = now, lit = reached.
    What opens, opens under its own row."""
    e = html.escape
    el = []  # [kind, label, name, state, href, extra attributes, line on a tap]
    newest = max([n for n, c in bywk.items() if reviewed(c)] or [0])  # Bianca's photo stands here and nowhere else ("a lot of photos of me", Dec 29, 2026)
    for n in range(1, total + 1):
        c = bywk.get(n)
        held = n <= max(latest, min(week, total))  # this session is behind the student (or is the one now)
        if not c:
            el.append(["hw", "No homework" if held else "Homework", f"Homework {n}", "done" if held else "next", "", "", "There was no homework this session." if held else SAY["hw"]])
            el.append(["rv", "Review", f"Review of homework {n}", "past" if held else "next", "", "", "" if held else SAY["rv"]])
            continue
        rev, key = reviewed(c), store_key(c)
        el.append(["hw", "Homework", f"Homework {n}", "cur" if n == latest and not rev and week <= total else "done", c["href"], rk_attr(key, 0) if rev else "", ""])
        el.append(["rv", "Review", f"Review of homework {n}", "done", c["href"], rk_attr(key, 1) + (" data-l" if n == latest else ""), ""] if rev else
                  # an older homework whose review never went on the page: reached, and it stays gray
                  ["rv", "Review", f"Review of homework {n}", "past", "", "", ""] if n < latest - 1 else
                  ["rv", "Review", f"Review of homework {n}", "next", "", "", SAY["rv"]])
    for d in (1, 2):
        n = total + d
        now = n == week + 1 and week >= total and not over and not (week == total and bywk.get(latest) and not reviewed(bywk[latest]))
        el.append(["push", f"Production Push day {d}", f"Production Push, day {d}", "done" if week >= n or over else "cur" if now and week > total else "next", "", " data-push" if n == week + 1 and not over else "", SAY["push"]])
    el.append(["fix", "Finished Fix File", "Your finished Fix File", "done" if over and fix else "next", fix if over else "", "", SAY["fix"]])
    el.append(["keep", "Download everything", "Download everything", "next", "", "", SAY["keep"]] if not keep else
              ["keep", "Download everything", "Download everything", "next" if keep[2] else "done", "", f' data-keep="{e(keep[0])}" data-until="{e(keep[1])}"' + (" data-demo" if keep[2] else ""), SAY["keep"]])
    groups = [el[2 * n:2 * n + 2] for n in range(total)] + [[x] for x in el[2 * total:]]
    upto = max([k for k, g in enumerate(groups, 1) if k <= total + 2 and any(x[3] != "next" for x in g)] or [0])  # the gold reaches this session
    rows = ""
    for k, g in enumerate(groups, 1):
        nodes = ""
        for kind, label, name, state, href, at, say in g:
            at += f' data-el="{kind}{k if kind in ("hw", "rv") else k - total if kind == "push" else ""}" data-name="{e(name)}" aria-label="{e(name)}{", still to come" if state == "next" else ", not on this page" if state == "past" else ""}"'
            tag = f'a href="../../{e(href)}"' if href else 'button type="button"' + (f' data-say="{e(say)}"' if say else " disabled")
            nodes += f'<{tag} class="nd k-{kind} {state}"{at}><span>{label}</span>{"<i></i>" if kind == "rv" and k == newest else ""}</{tag[:tag.index(" ")]}>'
        if duo and k <= total:
            nodes = duo_row(nodes, k, duo, k == newest or any(d["weeks"].get(k) and reviewed(d["weeks"][k]) for d in duo) and k == max(n for d in duo for n, c in d["weeks"].items() if reviewed(c)), latest, k == latest and week <= total)
        bar = f'<em class="{"t0" if k == 1 else "t1" if k == total + 2 else ""}" aria-hidden="true"><b>{k}</b></em>' if k <= total + 2 else ""
        rows += f'<div class="w1{" lit" if k <= upto else ""}">{bar}{nodes}</div>'
    return f'<main class="rm"><h2>{ROAD_NAME}</h2><div class="rd">{rows}</div></main>'


def duo_row(nodes, n, duo, photo, latest, cur):
    """One session of a pair: one Homework (the page opens the one of whoever is doing it), and a review for each, by name."""
    e = html.escape
    one = [(d, d["weeks"].get(n)) for d in duo]
    if any(c for _, c in one):
        hw = "".join(f'<a href="../../{e(c["href"])}" class="nd k-hw {"cur" if cur and not reviewed(c) else "done"}"{rk_attr(store_key(c), 0) if reviewed(c) else ""} data-who="{d["id"]}"{" hidden" if i else ""} data-el="hw{n}{"b" if i else ""}" data-name="{e(d["name"])}&rsquo;s homework {n}" aria-label="Homework {n}"><span>Homework</span></a>'
                     for i, (d, c) in enumerate(one) if c)
    else:
        hw = nodes[:nodes.index('data-el="rv')].rpartition("<")[0]
    rv, photo = "", photo
    for i, (d, c) in enumerate(one):
        got = c and reviewed(c)
        state = "done" if got else "past" if n < latest - 1 else "next"
        at = f' data-el="rv{n}{"b" if i else ""}" data-name="{e(d["name"])}&rsquo;s review {n}" aria-label="{e(d["name"])}&rsquo;s review of homework {n}{"" if got else ", still to come" if state == "next" else ", not on this page"}"'
        rv += (f'<a href="../../{e(c["href"])}" class="nd k-rv done"{rk_attr(store_key(c), 1)}{" data-l" if n == latest else ""}{at}>' if got else
               f'<button type="button"{"" if state == "past" else f' data-say="{e(SAY["rv"])}"'}{" disabled" if state == "past" else ""} class="nd k-rv {state}"{at}>') + f'<span>{e(d["name"])}&rsquo;s review</span></{"a" if got else "button"}>'
    return hw + f'<div class="duo">{rv}</div>'


def class_road(bywk):
    """For students without a cycle ("road": "class": Andre, Laura, Beatriz and Oscar; Bianca, Dec 29, 2026: everyone gets the new style). Their homework so far,
    nothing that is not theirs: no steps to come, no Production Push, no download. A review is named once there is one."""
    e = html.escape
    rows, newest = "", max([n for n, c in bywk.items() if reviewed(c)] or [0])
    for n in sorted(bywk):
        c, key = bywk[n], store_key(bywk[n])
        rev, last = reviewed(c), n == max(bywk)
        nodes = (f'<a href="../../{e(c["href"])}" class="nd k-hw {"cur" if last and not rev else "done"}"{rk_attr(key, 0) if rev else ""} data-el="hw{n}" data-name="Homework {n}" aria-label="Homework {n}"><span>Homework</span></a>'
                 + (f'<a href="../../{e(c["href"])}" class="nd k-rv done"{rk_attr(key, 1)}{" data-l" if last else ""} data-el="rv{n}" data-name="Review of homework {n}" aria-label="Review of homework {n}"><span>Review</span>{"<i></i>" if n == newest else ""}</a>' if rev else ""))
        rows += f'<div class="w1 lit"><em class="{"t0 " if n == min(bywk) else ""}{"t1" if last else ""}" aria-hidden="true"><b>{n}</b></em>{nodes}</div>'
    return f'<main class="rm"><h2>Your homework</h2><div class="rd">{rows}</div></main>' if rows else ""


def pair_views(st):
    """A pair is one page (Bianca, Dec 29, 2026: "I've decided not to separate Hannah and Malte anymore"): one mountain, one list, one Fix File, and every old address opens it.
    Homework: "separate homework, just in the sense of sending me their own production and their own results". So the same homework is locked once for each of them
    (hww4, mww4): own answers, own sending, own review. "duo" holds the two names and pages. "shared_homework" (Beatriz and Oscar) has one homework done in class."""
    who = [next(x for x in students if x["id"] == m) for m in st["members"]]
    slugs = [m["slug"] for m in who]
    if st.get("shared_homework"):
        return [{**st, "slugs": slugs, "members": None}]
    both = [f"meet-{st['id']}.html", st["fixfile"].split("/")[-1], *(c["href"].split("/")[-1] for c in cards if c["student"] == st["id"])]
    keys = {f: key_for(st["meet_pw"]) for f in both if f}
    keys.update({c["href"].split("/")[-1]: key_for(m["name"]) for m in who for c in cards if c["student"] == m["id"]})
    return [{**st, "id": who[0]["id"], "members": None, "meet_id": st["id"], "extra_of": st["id"], "keys": keys, "slugs": slugs,
             "duo": [{"id": m["id"], "name": m["name"], "slug": m["slug"], "weeks": {week_key(c)[1]: c for c in cards if c["student"] == m["id"] and week_key(c) and week_key(c)[0] == int(st.get("cycle", 1))}} for m in who]}]


DUO_JS = """/* one page for two: whose homework this is. Their own address already says it; the shared one asks once, on the first tap. Remembered on this phone, one tap to change */
var DU=JSON.parse(document.body.getAttribute("data-duo")||"null"),WHO="",HAD=0;
function duoSet(w,keep){WHO=w;if(keep)try{localStorage.setItem("ree-who",w)}catch(x){}
var o=DU.filter(function(d){return d.id===(w||DU[0].id)})[0],z=DU.filter(function(d){return d!==o})[0];
all("[data-who]").forEach(function(e){if(!e.classList.contains("jc"))e.hidden=e.getAttribute("data-who")!==o.id});
var H=all('.jc[data-hw][data-who="'+o.id+'"]')[0]||$(".jc[data-hw]");h=H;hw();
all(".whose").forEach(function(e){e.hidden=!w;$("span",e).textContent=o.name+"\u2019s homework.";$("button",e).textContent="I\u2019m "+z.name})}
function duoAsk(a){all(".askwho").forEach(function(e){e.remove()});var d=document.createElement("div"),r=a.closest(".w1")||a;d.className="askwho";d.innerHTML='<p>Who\u2019s doing this one?</p>';
DU.forEach(function(x){var b=document.createElement("button");b.type="button";b.textContent=x.name;b.onclick=function(){var old=a,n=a.closest(".w1")?a.getAttribute("data-el"):"";d.remove();duoSet(x.id,1);tick0();
var t=n?all('.nd[data-el^="'+n.replace(/b$/,"")+'"]').filter(function(e){return e.getAttribute("data-who")===x.id})[0]:$("a",h);if(t)t.click();else old.click()};d.append(b)});
r.after(d);$("button",d).focus({preventScroll:true})}
function tick0(){if(sent)mark();now=new Date();next=null;dates();deadline();step();word()}
document.addEventListener("click",function(e){var a=e.target.closest&&e.target.closest(".jc[data-who] a,a.k-hw[data-who]");if(a&&!WHO){e.preventDefault();e.stopImmediatePropagation();duoAsk(a)}},true);
all(".whose button").forEach(function(b){b.onclick=function(){if(document.body.classList.contains("busy"))history.back();duoSet(DU.filter(function(d){return d.id!==WHO})[0].id,1);tick0()}});
"""
DUO_START = """var here=location.pathname.split("/").filter(Boolean).pop(),W0=get("ree-who"),W1=DU.filter(function(d){return d.id===W0||!W0&&d.slug===here})[0];duoSet(W1?W1.id:"");if(sent)mark();deadline();
"""


def glass_chart(prog, first, color="yellow"):
    """The big number and the mountain behind the glass: blue = worked on, gold = right (a dip = missed in the very next class). Before the first homework: all gray."""
    if not prog:
        line = "M0,240C60,214 92,150 140,132S214,96 246,92S330,60 390,20"
        return (f'<div class="flc real none"><b class="flc-n">0</b><span class="flc-l">used naturally<i>&nbsp;</i></span><div class="flc-m"><svg viewBox="0 0 390 240" preserveAspectRatio="none" aria-hidden="true">'
                f'<path class="f-all" d="{line}V240H0Z"/><path class="flc-cl" d="{line}"/></svg></div></div>')
    if not first:
        return floor_chart(prog)
    return real_chart(prog, first, color)


def glass_line(i, label, value="", body="", href=""):
    """One line that opens in place: Payments, Share, the archive ... or the Fix File itself (href)."""
    head = f'<span class="t">{label}</span><span class="v">{value}</span>{CHEV}'
    if href:
        return f'<div class="ro"><a href="../../{html.escape(href)}" data-name="{label}" aria-expanded="false">{head}</a></div>'
    return (f'<div class="ro" id="r-{i}"><button type="button" data-open="{i}" aria-controls="{i}" aria-expanded="false">{head}</button>'
            f'<div class="pn" id="{i}" inert><div><div class="in">{body}</div></div></div></div>')


def glass_page(st, who, prog, steps, road, lines, rest, over):
    ft = st.get("first_try") or {}
    first = (prog.get("first") or (ft.get("by") if int(ft.get("cycle", 1)) == int(st.get("cycle", st.get("fixfile_cycle", 1))) else None)) if prog else None  # from the newest homework, else first_try (the try-out pages)
    if prog:
        wk, n = prog["hist"][-1][0], prog["cycle"]
        line = (f"I just finished {n} sessions of working on my own English errors with Bianca." if prog.get("day") == 2 else
                "I'm working on my own English errors with Bianca." if st.get("road") == "class" else
                f"I'm in session {wk} of {n} of working on my own English errors with Bianca.")
        lines = [x for y in lines for x in ([y, ("p-share", "Share", "", share_two(st, prog, first, line), "")] if y[0] == "p-pay" else [y])]
    else:  # nothing to share yet: the line is there from the first day, gray
        lines = [x for y in lines for x in ([y, ("p-share", "Share", "After homework 1", f'<p class="desc">{html.escape(SAY["share"])}</p>', "")] if y[0] == "p-pay" else [y])]
    join = f'<a href="../../exercises/meet-{st.get("meet_id", st["id"])}.html" target="_blank" rel="noopener">Join class</a>' if st.get("meet") else ""
    bar = f'<div class="joinbar"><small></small>{join}</div>' if (join or st.get("next_class") or st.get("upcoming_classes")) and not over else ""
    js = CALM_JS
    if st.get("duo"):
        js = js.replace("/*duo*/", DUO_JS).replace("/*duo2*/", DUO_START)
    a, b = js.index("/* the buttons on the front"), js.index("addEventListener(\"pageshow\"")
    js = js[:a] + GLASS_JS + js[b:]
    if ' data-mv="' in steps:  # under the class time, and on the front all week: the Schedule line opens the same page
        steps = re.sub(r'(<section[^>]*data-mv=.*?</p>|<div class="jc"[^>]*data-mv=.*?</p>)', rf'\1<a class="mv" href="{SITE_AREA}" target="_blank" rel="noopener" hidden></a>', steps, count=1, flags=re.S)
    for x, y in ((';$("small",J).append(D,document.createElement("br"),T)', ';$("small",J).append(D+", "+T)'), ('/*bar*/}}', """;
if(J)J.classList.toggle("soon",m<=60);if(J&&m<=60)$("small",J).textContent=m>0?"Starts in "+m+" min":"Class has started";
/* website students move their own classes: until when, from the booking rules on Wix */
var mv=c.getAttribute("data-mv");if(mv!==null){var sat=new Intl.DateTimeFormat("en-US",{weekday:"short",timeZone:"America/Vancouver"}).format(next)==="Sat",u=new Date(next-6e4*(sat?c.getAttribute("data-mvs"):mv)),a=$(".mv");
if(a){a.hidden=u<=now;var ud=u.toLocaleDateString("en-US",o),cd=next.toLocaleDateString("en-US",o);a.textContent="Need to move it? You can until "+u.toLocaleTimeString("en-US",t)+(ud===cd?"":", "+ud)+(sat?"":", to another time the same week")}}}}"""), ('.replace(":00",""),n=', '.replace(":00","").replace(" ","\\u00a0"),n='), ('if(cur)cur.className="done"', 'if(cur)cur.classList.replace("cur","done")'),
                 ("if(J)J.hidden=N===c}", 'if(J)J.classList.toggle("noj",N===c)}'), ("tick();word()};addEventListener", "tick();word();gold()};addEventListener"),
                 ('if(N===h&&rev){var r=$(".rm li[data-l] .rv");if(r)r.classList.add("nw")}\nif(N===c||N===alt){var p=$(".rm [data-push]");if(p)p.className="cur"}',
                  'function gold(){if(N===h&&rev){var r=$(".rm .k-rv[data-l]");if(r)r.classList.add("cur")}\nif(N===c||N===alt){var p=$(".rm [data-push]");if(p&&!$(".rm .k-hw.cur")){p.classList.remove("next");p.classList.add("cur");for(var w=p.closest(".w1");w;w=w.previousElementSibling)w.classList.add("lit")}}}gold();')):
        assert js.count(x) == 1, x
        js = js.replace(x, y)
    return (photo_css().replace(".rm .rv.on i", ".rm .k-rv:is(.done,.past) i") + '<div class="topbar"><img src="../../logo-vertical-transparent.png" alt="Real English Errors">' + bar + f'</div><h1 class="who">{who}</h1>'
            + '<header class="topp">' + glass_chart(prog, first, "pink" if st.get("look") == "preply" else "yellow") + '</header><div class="sheet">' + steps + road + '<section class="tools" aria-label="Your things">' + "".join(glass_line(*x) for x in lines if x[2] or x[3] or x[4])
            + "</section>" + (f'<section class="rest" id="rest">{rest}</section>' if rest else "") + "</div>"
            + (DEMO_DOOR if st.get("demo_door") else "") + js + UNFOLD_JS + SHARE_TWO_JS + (KEEP_JS if "data-keep=" in road else ""))


# "Download everything" (Bianca, Dec 29, 2026: "it should instruct them to open it on a computer and then download everything there. And then a smaller option for a PDF as
# well", "My goal is to remove everything afterwards", "3 months is fine"). The page stays until one week after the last spaced review (13 weeks after Push day 2).


def keep_of(st, over):
    """(file, last day as text, only a demo) for the step on the road; None = still to come. "keep" in private/students.json: the page keep.py made.
    The date counts from "keep_from" (Push day 2). A student with a class still to come has no date: nothing ends."""
    if not st.get("keep") or not (over or st.get("demo_door")):
        return None
    d = datetime.date.fromisoformat(st.get("keep_from") or st.get("handover") or datetime.date.today().isoformat()) + datetime.timedelta(weeks=KEEP_WEEKS)
    ahead = over and (st.get("next_class") or st.get("upcoming_classes"))
    return st["keep"], "" if ahead else f"{d:%B} {d.day}, {d.year}", not over


KEEP_JS = """<script>(function(){
var b=document.querySelector("[data-keep]");if(!b)return;
var demo=b.hasAttribute("data-demo"),until=b.getAttribute("data-until"),F=b.getAttribute("data-keep");
if(demo){if(location.search!=="?done"){return}
b.removeAttribute("data-say");[].forEach.call(document.querySelectorAll(".rd .nd.next,.rd .nd.cur"),function(x){x.classList.remove("next","cur");x.classList.add("done")});[].forEach.call(document.querySelectorAll(".rd .w1"),function(x){x.classList.add("lit")})}
/* a computer gets the whole file; a phone can only preview it, so there the PDF, and the link for later */
var pc=matchMedia("(hover:hover) and (pointer:fine)").matches,row=b.closest(".w1"),k=document.createElement("div");k.className="kp";
k.innerHTML=(until?'<p class="un"></p>':"")+(pc?'<p>Your Fix File, every homework and every review in one file. It opens without internet.</p><button type="button" class="kb" data-f="0">Download everything</button><button type="button" class="kl" data-f="1">or as a PDF</button>':
'<p>Open this page on a computer to download everything: your Fix File, every homework and every review.</p><button type="button" class="kb" data-send>Send myself the link</button><button type="button" class="kl" data-f="1">or get a PDF here</button>');
if(until)k.firstChild.textContent="Your page is here until "+until+". Download everything to keep it.";
row.after(k);b.onclick=function(){k.scrollIntoView({block:"center",behavior:"smooth"})};
var say=function(x,t,ms){var o=x.getAttribute("data-o")||x.textContent;x.setAttribute("data-o",o);x.textContent=t;if(ms)setTimeout(function(){x.textContent=o},ms)};
var sd=k.querySelector("[data-send]");if(sd)sd.onclick=function(){var u=location.origin+location.pathname;if(navigator.share)navigator.share({title:"My English page",url:u}).catch(function(){});else navigator.clipboard.writeText(u).then(function(){say(sd,"Link copied",2200)})};
/* the file is locked like every homework. It opens unseen, with the key this page saves, and hands the file over */
function get(n){return new Promise(function(ok,no){var f=document.createElement("iframe"),t=0;f.hidden=true;f.title="Download";f.src="../../"+(n?F.replace(".html","-pdf.html"):F);document.body.appendChild(f);
(function wait(){var w=null;try{w=f.contentWindow.KEEP}catch(x){}
if(w){var s=atob(w.gz),u=new Uint8Array(s.length);for(var i=0;i<s.length;i++)u[i]=s.charCodeAt(i);var name=w.name,type=w.type;f.remove();
return new Response(new Blob([u]).stream().pipeThrough(new DecompressionStream("gzip"))).blob().then(function(o){ok(new File([o],name,{type:type}))},no)}
if(t++>600){f.remove();return no()}setTimeout(wait,100)})()})}
function save(o){var a=document.createElement("a");a.href=URL.createObjectURL(o);a.download=o.name;document.body.appendChild(a);a.click();a.remove();setTimeout(function(){URL.revokeObjectURL(a.href)},6e4)}
[].forEach.call(k.querySelectorAll("[data-f]"),function(x){var ready=null;x.onclick=function(){
if(ready){navigator.share({files:[ready]}).catch(function(){});return}
if(x.disabled)return;x.disabled=true;say(x,"Getting it ready\u2026");try{localStorage.setItem("staticrypt_passphrase",document.body.getAttribute("data-key"))}catch(e){}
get(+x.getAttribute("data-f")).then(function(o){x.disabled=false;
/* opened from the home screen an iPhone page can't download: the share sheet has "Save to Files", and it needs a tap of its own */
if(navigator.standalone&&navigator.canShare&&navigator.canShare({files:[o]})){ready=o;return say(x,"Save the PDF")}
save(o);say(x,"Downloaded",3e3)},function(){x.disabled=false;say(x,"That didn\u2019t work. Try again",3e3)})}});
if(demo)setTimeout(function(){k.scrollIntoView({block:"center"})},300);
})()</script>"""


GLASS_JS = """/* the top bar stays with the number and the mountain, and floats once they are out of sight: never glass over the progress */
var TB=$(".topbar"),TP=$(".topp"),bar=function(){TB.classList.toggle("fl",TP.getBoundingClientRect().bottom<0)};addEventListener("scroll",bar,{passive:true});bar();
/* the lines under the road: a tap opens the part in place, another tap closes it */
var B=all("[data-open]");
function open(id){B.forEach(function(b){var i=b.getAttribute("data-open"),on=i===id,p=document.getElementById(i);b.setAttribute("aria-expanded",String(on));p.classList.toggle("open",on);p.inert=!on})}
B.forEach(function(b){b.onclick=function(){open(b.getAttribute("aria-expanded")==="true"?"":b.getAttribute("data-open"))}});
var pay=$('[data-open="p-pay"]'),pb=$(".paybar .pb-head");if(pay&&pb)$(".v",pay).textContent=pb.textContent.replace(/^Payments go through/,"Through").replace(/^All your classes are paid$/,"All paid").replace(/ \\(.*$|, .*$/,"");
if($(".paybar.due")){pay.classList.add("due");pay.setAttribute("aria-label","Payments: something to pay")}
var pd=$(".paybar details");if(pd)pd.open=true;
/* a step that is still to come says in one line what it will be */
var SY=null,SB=null;all("[data-say]").forEach(function(b){b.onclick=function(){var was=SB,o=SY;if(o){o.classList.remove("open");was.classList.remove("sel");SY=SB=null;setTimeout(function(){o.remove()},400);if(was===b)return}
var d=document.createElement("div"),w=b.closest(".w1");d.className="say";d.setAttribute("role","status");d.innerHTML="<div><p></p></div>";$("p",d).textContent=b.getAttribute("data-say");w.after(d);b.classList.add("sel");SY=d;SB=b;d.offsetHeight;d.classList.add("open")}});
"""


def calm_page(st, who, prog, steps, road, panels, rest="", over=False):
    """The first screen (Join, mountain, the step for now), the buttons that open their part in place, the roadmap, and what is seldom needed (rest)
    at the end. panels: [(id, label, html)], empty ones are left out."""
    e = html.escape
    share = ""
    ft = st.get("first_try") or {}
    first = (prog.get("first") or (ft.get("by") if int(ft.get("cycle", 1)) == int(st.get("cycle", st.get("fixfile_cycle", 1))) else None)) if prog and st.get("inside") else None  # how each class went in the very next class
    if prog:
        wk, worked, used = prog["hist"][-1]
        ceil, floor, tall = mountain(prog)
        n = prog["cycle"]
        line = (f"I just finished {n} sessions of working on my own English errors with Bianca." if prog.get("day") == 2 else
                f"I'm in session {wk} of {n} of working on my own English errors with Bianca.")
        data = {"week": f"Session {wk} of {n}", "c": ceil, "f": floor, "tall": round(tall, 3), "used": used, "num": prog["push_used"] if prog.get("day") == 1 else used, "worked": worked, "green": prog.get("day") == 2,
                "reach": round(prog["reach"], 3) if prog.get("day") == 1 else 0, "text": line + "\nrealenglisherrors.com"}
        share = f"<button type=\"button\" id=\"share\" data-s='{e(json.dumps(data), quote=True)}'>Share</button>"
    if prog and st.get("inside"):
        share, sp = "", share_two(st, prog, first, line)
        panels = panels + [("p-share", "Share", sp)]
    panels = [x for x in panels if x[2]]
    tools = "".join(f'<button type="button" data-open="{i}" aria-controls="{i}" aria-expanded="false">{lbl}</button>' for i, lbl, _ in panels) + share
    tools = (f'<section class="tools" aria-label="Your things"><div class="tb">{tools}<button type="button" class="fold" aria-expanded="true" aria-label="Show or hide the buttons"><span>More</span><i></i></button></div>'
             + "".join(f'<div class="panel" id="{i}" hidden>{h}</div>' for i, _, h in panels) + "</section>") if tools else ""
    dates = st.get("next_class") or st.get("upcoming_classes")
    join = f'<a href="../../exercises/meet-{st.get("meet_id", st["id"])}.html" target="_blank" rel="noopener">Join class</a>' if st.get("meet") else ""
    bar = f'<div class="joinbar"><small></small>{join}</div>' if (join or dates) and not over else ""
    return (photo_css() + '<header class="topp"><div class="topbar"><img src="../../logo-vertical-transparent.png" alt="Real English Errors">' + bar
            + f'</div><h1 class="who">{who}</h1>' + ((real_chart(prog, first, "pink" if st.get("look") == "preply" else "yellow") if first else floor_chart(prog)) if prog else "") + steps + "</header>" + tools + road
            + (f'<section class="rest" id="rest">{rest}</section>' if rest else "")
            + (DEMO_DOOR if st.get("demo_door") else "") + CALM_JS + (UNFOLD_JS if st.get("inside") else "") + (SHARE_PIC_JS if share else SHARE_TWO_JS if st.get("inside") else ""))


def rk_attr(key, review):
    """On a link to a reviewed homework: whether it opens the homework (0) or the review (1). Both are the same page."""
    return f' data-rk="{key}" data-rv="{review}"' if key else ""


LOVE = "Love your results? Please share them!"


def step_card(ses, title, line="", button="", href="", opens="", attrs="", rk=None, more=""):
    """One possible step for now: which session, what it is, one line, one button. The page shows one of them (CALM_JS)."""
    b = (f'<a href="{href}"{" target=_blank rel=noopener" if "/meet-" in href else ""}{rk_attr(*rk) if rk else ""}>{button}</a>' if href else
         f'<button type="button" data-go="{opens}">{button}</button>' if opens else "")
    return f'<section class="jc"{attrs}>{f"<small>{ses}</small>" if ses else ""}<h2>{title}</h2><p>{line}</p>{b}{more}</section>'


def steps_now(st, bywk, latest, total, week, fix, over, sharing, name=""):
    """Every step that can be the one for now: the newest homework or its review, the Fix File, the next class, the finished picture."""
    e = html.escape
    ses = lambda n: "" if st.get("road") == "class" else (f"{name} &middot; " if name else "") + f"Session {n} of {total + 2}"
    fixgo = dict(button="Open my Fix File", href=f"../../{e(fix)}") if fix else {}
    out = ""
    each = [] if over else [(d["id"], d["weeks"].get(latest)) for d in st["duo"]] if st.get("duo") else [("", bywk.get(latest))]
    for who, c in each:  # after Push day 2 no homework is waiting. A pair: the same homework for each of them, one card a person
        if not c:
            continue
        rev, day, due = reviewed(c), "", ""
        if not rev:
            day, due = due_of(homework_source(c)) if st.get("road") != "class" else ("", "We do it together in class")
            if st.get("paused"):
                day, due = "", ""
        out += step_card(ses(latest), "Homework review" if rev else "Homework", "" if rev else due, "See my review" if rev else "Start", f"../../{c['href']}",
                         attrs=(f' data-who="{who}"' if who else "") + f' data-hw="{e(c["href"].split("/")[-1])}" data-rev="{int(rev)}" data-due="{day}" data-key="{store_key(c)}"{deadline_attrs(st, c)}', rk=(store_key(c), 1) if rev else None,
                         more='<div class="whose" hidden><span></span> <button type="button">Change</button></div>' if who else "")
    if out:
        pass
    elif latest and week == latest and not over:
        out += step_card(ses(latest), "No homework this session", "Look through your Fix File" if fix else "", **fixgo, attrs=" data-alt")
    if st.get("road") == "class":
        total = 10 ** 6  # no cycle that ends: the next class is just the next class
    if week > total and not over and fix:
        out += step_card(ses(week + 1 if st.get("inside") and week < total + 2 else week), "Fix File", "Look through it before our class", **fixgo, attrs=" data-alt")
    dates = st.get("next_class") or st.get("upcoming_classes")
    if dates or (not over and (st.get("meet") or not latest)):
        n = week + 1
        z = f' data-z="{e(st["tz"])}"' if st.get("tz") else ""
        r = move_limit() if st.get("site") and st.get("inside") else {}
        mv = f' data-mv="{r["cycle"]}" data-mvs="{r.get("saturday") or r["cycle"]}"' if r.get("cycle") is not None else ""
        out += step_card(ses(n) if n <= total + 2 and not over else "", "Production Push" if total < n <= total + 2 and not over else "Next class", "" if latest else "Your first homework appears here after it",
                         "Join" if st.get("meet") else "", f"../../exercises/meet-{st.get('meet_id', st['id'])}.html" if st.get("meet") else "",
                         attrs=f' data-t="{e(st.get("next_class") or "")}" data-ts="{e(" ".join(st.get("upcoming_classes") or []))}"{z}{mv}' + (f' data-rm="{e(" ".join(sorted(st.get("rooms") or {})))}"' if st.get("site") else ""))
    if over:
        out += step_card(ses(min(week, total + 2)), *(("You did it!", LOVE) if st.get("inside") else ("Your picture is complete", "")), "Share", opens="rest" if sharing else "share", attrs=" data-end")
    return f'<div class="steps">{out}</div>'


def roadmap(bywk, latest, total, week, fix, over, sharing, inside=False):
    """Every session of the round, words first (Bianca, Dec 28, 2026: "Like they see the full roadmap", "I just don't think I want it to be all pictures",
    "Only homework is bigger and homework review is smaller", "the homework should be a button and then the review a little off to the side. Maybe same row?"). Faint = not yet, gold = now, white = done. No class here: Join is at the top."""
    e = html.escape
    li = lambda cls, n, body, attrs="": f'<li class="{cls}"{attrs}><b>{n}</b><div>{body}</div></li>'
    word = lambda t, href="", at="": f'<a class="hw bt" href="../../{e(href)}"{at}>{t}</a>' if href else f'<span class="hw{" bt" if t == "Homework" else ""}">{t}</span>'
    out = ""
    for n in range(1, total + 1):
        c = bywk.get(n)
        if not c:
            out += li("done", n, '<span class="hw no">No homework</span>') if n <= max(latest, min(week, total)) else li("", n, word("Homework") + '<span class="rv"><i></i><span>Review</span></span>')
            continue
        rev = reviewed(c)
        # an older homework whose review never went on the page shows no empty place for it
        r = (f'<a class="rv on" aria-label="Homework review" href="../../{e(c["href"])}"{rk_attr(store_key(c), 1)}><i></i><span>Review</span></a>' if rev else
             '<span class="rv"><i></i><span>Review</span></span>' if n >= latest - 1 else "")
        out += li("cur" if n == latest and not rev and week <= total else "done", n, word("Homework", c["href"], rk_attr(store_key(c), 0) if rev else "") + r, " data-l" if n == latest else "")
    for n in range(total + 1, total + 3):
        out += li("done" if week >= n or over else "", n, '<span class="hw">Production Push</span>', " data-push" if n == week + 1 and not over else "")
    out += li("done end" if over else "end", "", word("Your finished Fix File", fix if over else ""))
    if inside:  # Bianca, Dec 29, 2026: "Your Picture isn't very clear. Something like 'If you loved your results, please share'"
        out += li("done end" if over else "end", "", f'<div class="shr">{LOVE}<button type="button" class="bt" data-go="{"rest" if sharing else "share"}">Share</button></div>')
    else:
        out += li("done end" if over else "end", "", f'<button type="button" class="hw bt" data-go="{"rest" if sharing else "share"}">Your picture</button>' if over else word("Your picture"))
    return f'<main class="rm"><h2>Your roadmap</h2><ol>{out}</ol></main>'


if os.path.isdir(f"{ROOT}/s"):  # the pages as they are online, for deadline_was
    for _d in os.listdir(f"{ROOT}/s"):
        _p = f"{ROOT}/s/{_d}/index.html"
        if os.path.exists(_p):
            WAS[_d] = open(_p, encoding="utf-8").read()
shutil.rmtree(f"{ROOT}/s", ignore_errors=True)
_new = {m for x in ACTIVE if x.get("members") and x.get("inside") for m in x["members"]}  # their page is made from the pair
for st in [v for x in ACTIVE if x["id"] not in _new for v in (pair_views(x) if x.get("members") and x.get("inside") else [x])]:
    if st.get("members"):
        names = [next(x for x in students if x["id"] == m) for m in st["members"]]
        out = HEAD.format(look=look_links(), robots='<meta name="robots" content="noindex">\n', title=f"{html.escape(st['name'])} · Real English Errors", css=CSS + PWA_CSS,
                          extra=PWA_HEAD.format(short=html.escape(st['name'], quote=True)))
        btn = (f'<div class="btns"><a class="btn" href="../../exercises/meet-{st["id"]}.html" target="_blank" rel="noopener"><i></i>Join our class on Google Meet</a></div>' if st["meet"] else "")
        out += ('<header class="band"><div class="band-in"><img src="../../logo-vertical-transparent.png" alt="Real English Errors">'
                f'<div><p class="eyebrow">Your shared page</p><h1 class="hi">Hi, {html.escape(st["name"])}</h1>'
                + ('<p class="lede">One page for your shared class: payments and one shared homework each session.</p>' if st.get("shared_homework") else
                   '<p class="lede">One page for your shared class: payments for everyone, and a homework column each.</p>') +
                f'{btn}</div>{next_chip(st)}</div></header><main class="main">' + (pay_bar(st["payment"], st.get("booked_dates")) if st.get("payment") and not through_preply(st) else "") + site_block(st))
        # shared_homework: one homework page per session for the whole pair (cards use the pair's id), so one column
        cols = [dict(st, name="Your homework")] if st.get("shared_homework") else names
        out += '<div class="duo">' if len(cols) > 1 else '<div>'
        for m in cols:
            wk = sorted(((week_key(c), c) for c in cards if c["student"] == m["id"] and week_key(c)), key=lambda x: x[0], reverse=True)
            out += f'<section class="col"><div class="sec"><h2>{html.escape(m["name"])}</h2></div>'
            # the timeline shows from day one, like solo students' pages (no "appears here" placeholder)
            bywk, latest = {}, 0
            if wk:
                cyc = max(k[0] for k, _ in wk)
                out += card_html(wk[0][1], "../../")
                bywk = {k[1]: c for k, c in wk if k[0] == cyc}
                latest = max(bywk)
            total = int(m.get("homeworks", 10))
            out += f'<div class="sec"><h2>Your {total + 2} sessions</h2><small>Each homework appears here when it&rsquo;s ready</small></div><ol class="tl">'
            for n in range(1, total + 1):
                c = bywk.get(n)
                if c:
                    cur_ = n == latest
                    out += (f'<li class="{"cur" if cur_ else "done"}"><span class="dot">{str(n) if cur_ else "&#10003;"}</span>'
                            f'<a class="tl-btn{" cur" if cur_ else ""}" href="../../{c["href"]}">Session {n} Homework&nbsp;&rarr;</a></li>')
                elif n < latest:
                    out += f'<li class="done"><span class="dot">&#10003;</span><span class="lbl">Session {n} Homework</span><span class="soon">done in class</span></li>'
                else:
                    out += f'<li><span class="dot">{n}</span><span class="lbl">Session {n} Homework</span></li>'
            if st["fixfile"]:
                out += f'<li class="fixnode"><span class="dot">&#9733;</span><a class="tl-btn cur" href="../../{html.escape(st["fixfile"])}">Sessions {total + 1} &amp; {total + 2}: complete Production Push&nbsp;&rarr;</a></li>'
            else:
                out += f'<li class="fixnode"><span class="dot">&#9733;</span><span class="lbl">Sessions {total + 1} &amp; {total + 2}: complete Production Push</span></li>'
            out += ('<li class="note"><span class="dot"></span><span class="soon">We use your Fix File in class for a complete Production Push of everything from the cycle. No new homework.</span></li>'
                    "</ol>")
            out += "</section>"
        out += "</div>"
        ielts = [c for c in cards if c["student"] == st["id"] and not week_key(c)]
        if ielts:
            out += (f'<details class="arch"><summary><h2>IELTS Materials</h2>'
                    f'<small>{len(ielts)} item{"s" if len(ielts) != 1 else ""}</small>'
                    f'<span class="chev" aria-hidden="true"></span></summary><div class="rows">')
            out += "".join(row_html(c, None, "../../") for c in ielts)
            out += "</div></details>"
        if st["fixfile"]:
            out += f'<div class="btns" style="margin-top:22px"><a class="btn gold" href="../../{html.escape(st["fixfile"])}">Open our shared Fix File</a></div>'
        else:
            out += f'<p class="desc" style="margin-top:22px;text-align:center">Your shared Fix File opens after session {total + 1}.</p>'
        os.makedirs(f"{ROOT}/s/{st['slug']}", exist_ok=True)
        out += keep_pack(st, names)
        out += share_section(st)
        out += pwa_hint()
        out += "</main>" + TAIL.replace("</body>", NEXT_JS + present_js(st) + "</body>")
        # the pair's own name AND each member's first name open this same page
        for sl in {st["slug"]} | {m["slug"] for m in names}:
            os.makedirs(f"{ROOT}/s/{sl}", exist_ok=True)
            open(f"{ROOT}/s/{sl}/index.html", "w").write(out)
            pwa_files(sl, st["name"], st["name"])
        continue
    if st["id"] in {m for x in students for m in x.get("members", [])} - _new:
        continue  # members of a shared page have no individual page
    WORD = st.get("cycle_word", "Cycle")
    mine = [c for c in cards if c["student"] in (st["id"], st.get("extra_of"))]
    weekly = sorted(((week_key(c), c) for c in mine if week_key(c)), key=lambda x: x[0], reverse=True)
    fix = st.get("fixfile", "")
    extra = [c for c in mine if not week_key(c) and c["href"] != fix]
    esc = html.escape(st["name"])
    out = HEAD.format(look=look_links(), robots='<meta name="robots" content="noindex">\n', title=f"{esc} · Real English Errors", css=CSS + PWA_CSS,
                      extra=PWA_HEAD.format(short=html.escape(st['name'].split()[0], quote=True)))
    if (weekly or st.get("inside")) and st.get("new_page"):  # the calm page, one student at a time: "new_page": true in private/students.json (calm_page above, look2.css)
        out = HEAD.format(look=look_links("look2.css"), robots='<meta name="robots" content="noindex">\n', title=f"{esc} · Real English Errors",
                          css=(CSS + PWA_CSS).replace("--gold:#D9AE4A", "--gold:#EFBB49"), extra=PWA_HEAD.format(short=html.escape(st['name'].split()[0], quote=True)))
        st_cycle = int(st.get("cycle", 1))  # the cycle (round) the student is on now, from the board
        cur_cycle = max([k[0] for k, _ in weekly] + [st_cycle])
        total = int(st.get("homeworks", 10))
        bywk = {k[1]: c for k, c in weekly if k[0] == cur_cycle}
        for d in st.get("duo", []):
            bywk = {**d["weeks"], **bywk}
        nohw = {int(n) for n in st.get("no_homework", []) if int(n) not in bywk}  # sessions held with no homework (this cycle)
        latest = max(set(bywk) | nohw | {0})
        fix_now = bool(fix) and int(st.get("fixfile_cycle", cur_cycle)) >= cur_cycle
        fixc = fix_counts(fix) if fix_now else None  # an old cycle's Fix File: its session counts don't belong on this cycle's sessions
        push_ses = max([k for k, v in (fixc or {}).get("ses", {}).items() if k > total and v] or [0])
        # the chart's numbers: the newest homework of this round that carries them
        srcs = [homework_source(c) for k, c in weekly if k[0] == cur_cycle]
        prog = next((x for x in map(progress_of, srcs) if x), None)
        sharing = share_section(st)
        arch = ""
        final = st.get("final_push") if prog and int((st.get("final_push") or {}).get("cycle", 1)) == cur_cycle else None
        over = bool(sharing) or bool(st.get("inside") and st.get("handover")) or bool(final and int(final.get("day", 2)) == 2)
        fix_old = bool(fix) and int(st.get("fixfile_cycle", cur_cycle)) < cur_cycle
        older = [(k, c) for k, c in weekly if k[0] < cur_cycle]
        prev = st.get("fixfile_prev") or {}  # a finished cycle's Fix File, once "fixfile" points at the current cycle's
        if older or fix_old or prev:
            n_old = len(older) + (1 if fix_old else 0) + (1 if prev else 0)
            arch += (f'<details class="arch"><summary><h2>Your archive</h2>'
                    f'<small>Previous {WORD.lower()}{"s" if cur_cycle > 2 else ""} &middot; {n_old} item{"s" if n_old != 1 else ""}</small>'
                    f'<span class="chev" aria-hidden="true"></span></summary><div class="rows">')
            if prev:
                arch += (f'<a class="row" href="../../{html.escape(prev["href"])}"><span class="badge alt">&#9733;</span>'
                        f'<span class="wk">{WORD} {prev["cycle"]} Fix File</span><span class="sub">Final review</span><span class="go">&rarr;</span></a>')
            if fix_old:
                arch += (f'<a class="row" href="../../{html.escape(fix)}"><span class="badge alt">&#9733;</span>'
                        f'<span class="wk">{WORD} {st["fixfile_cycle"]} Fix File</span><span class="sub">Final review</span><span class="go">&rarr;</span></a>')
            arch += "".join(row_html(c, k, "../../") for k, c in older)
            arch += "</div></details>"
        practice = ('<div class="sec"><h2>Practice</h2></div><div class="rows">' + "".join(row_html(c, None, "../../") for c in extra) + "</div>") if extra and (st.get("show_practice") or st.get("extra_of")) else ""
        door = '<div class="sec"><h2>Try it</h2></div><p class="desc" style="margin-top:0"><a href="?">Homework time</a> &middot; <a href="?today">The last day</a> &middot; <a href="?late">After the deadline</a> &middot; <a href="?class">10 minutes before class</a> &middot; ' + ('<a href="?done">After the cycle: download everything</a> &middot; ' if st.get("keep") else "") + '<a href="?page">The first version, on its own page</a></p>' if st.get("demo_door") else ""
        more = (door + ('<div class="btns"></div>' if st["id"] == "sm" else "") + sharing + keep_pack(st) + arch + practice + pwa_hint())  # .btns: where the Sample page's notebook button goes
        week = max(latest, push_ses, total + int(final.get("day", 2)) if final else 0)
        eye = " &middot; ".join(x for x in [esc, f"{WORD} {cur_cycle}" if cur_cycle > 1 and "cycle_word" in st else "",
                                            f"Session {week} of {total + 2}" if week and st.get("road") != "class" else ""] if x)
        if prog and st.get("demo_hist"):  # the Sample page: a cycle in the middle, so the mountain has something to show
            prog = {**prog, "hist": [[i + 1, sum(x[4] for x in st["first_try"]["by"][:i + 1]), sum(x[2] for x in st["first_try"]["by"][:i])] for i in range(len(st["first_try"]["by"]))]}
        if final:
            prog = after_final(prog, final)
        rnd = f"{WORD} {cur_cycle}" if cur_cycle > 1 and "cycle_word" in st else ""
        fx = fix if fix_now else ""
        steps = steps_now(st, bywk, latest, total, week, fx, over, bool(sharing), rnd)
        out = out.replace("<body>", '<body class="calm" data-inside data-key="' + saved_key(st) + '"' + (f" data-keys='{json.dumps(st['keys'])}'" if st.get("keys") else "") + (f" data-duo='{html.escape(json.dumps([{k: d[k] for k in ('id', 'name', 'slug')} for d in st['duo']]), quote=False)}'" if st.get("duo") else "") + '>' if st.get("inside") else '<body class="calm">')  # "inside": Sample first, then everyone (Bianca's yes)
        if st.get("inside"):
            demo = f'<div class="btns"></div>' if st["id"] == "sm" else ""
            out += glass_page(st, eye, prog, steps, class_road(bywk) if st.get("road") == "class" else glass_road(bywk, latest, total, week, fx, over, keep_of(st, over), st.get("duo")), [
                ("p-fix", "Fix File", f'{fixc["total"]} cards' if fixc else "", "", fix if fix_now else ""),
                ("p-pay", "Payments", "", pay_bar(st["payment"], st.get("booked_dates")) if st.get("payment") and not through_preply(st) else "", ""),
                ("p-ses", "Schedule", "", site_block(st), ""),
                ("p-keep", "Keep your work", "", sharing + keep_pack(st), ""),
                ("p-arch", "Your archive", f"Previous {WORD.lower()}{'s' if cur_cycle > 2 else ''}" if arch else "", re.sub(r"^.*?</summary>|</details>$", "", arch), ""),
                ("p-prac", "IELTS Materials" if st.get("extra_of") else "Practice", "", practice.replace('<div class="sec"><h2>Practice</h2></div>', ""), "")], door + demo + pwa_hint(), over)
        else:
            out += calm_page(st, eye, prog, steps, roadmap(bywk, latest, total, week, fx, over, bool(sharing), st.get("inside")), [
            ("p-fix", "Fix File", fix_card(fix, fixc, push_ses or latest) if fix_now else ""),
            ("p-pay", "Payments", pay_bar(st["payment"], st.get("booked_dates")) if st.get("payment") and not through_preply(st) else ""),
            ("p-ses", "Schedule", site_block(st))], more, over)
        out += TAIL.replace("</body>", present_js(st) + "</body>")
        if st.get("look") == "preply":
            out = preply_page(out)
        for sl in [st["slug"], *st.get("slugs", [])]:
            os.makedirs(f"{ROOT}/s/{sl}", exist_ok=True)
            open(f"{ROOT}/s/{sl}/index.html", "w").write(out)
            pwa_files(sl, st["name"] if st.get("shared_homework") or st.get("duo") else st["name"].split()[0], st["name"], st.get("inside"), st.get("look") == "preply")
        continue
    btns = ""
    if st["meet"]:
        btns += f'<a class="btn" href="../../exercises/meet-{st["id"]}.html" target="_blank" rel="noopener"><i></i>Join my class on Google Meet</a>'
    st_cycle = int(st.get("cycle", 1))  # the cycle (round) the student is on now, from the board
    fix_is_old = bool(fix) and bool(weekly) and int(st.get("fixfile_cycle", 1)) < max([k[0] for k, _ in weekly] + [st_cycle])
    if fix and not fix_is_old and not weekly:
        btns += f'<a class="btn gold" href="../../{html.escape(fix)}">Open my Fix File</a>'
    btns = f'<div class="btns">{btns}</div>' if btns else ""
    on_cycle = bool(weekly)
    lede = (("This week&rsquo;s homework, every week before it, and your class link: everything you need between lessons, in one place."
             if st["meet"] else "This week&rsquo;s homework and every week before it: everything you need between lessons, in one place.")
            if on_cycle else ("Your homework, your Fix File and your next class: everything you need between lessons, in one place."
                              if st.get("start") else "Your practice exercises, all in one place."))
    out += ('<header class="band"><div class="band-in"><img src="../../logo-vertical-transparent.png" alt="Real English Errors">'
            f'<div><p class="eyebrow">Your personal page</p><h1 class="hi">Hi, {esc}</h1>'
            f'<p class="lede">{lede}</p>'
            f'{btns}</div>{next_chip(st)}</div></header><main class="main">' + (pay_bar(st["payment"], st.get("booked_dates")) if st.get("payment") and not through_preply(st) else "") + site_block(st))
    if weekly:
        cur_cycle = max([k[0] for k, _ in weekly] + [st_cycle])
        this = weekly[0]
        total = int(st.get("homeworks", 10))
        bywk = {k[1]: c for k, c in weekly if k[0] == cur_cycle}
        nohw = {int(n) for n in st.get("no_homework", []) if int(n) not in bywk}  # sessions held with no homework (this cycle)
        latest = max(set(bywk) | nohw | {0})
        if latest == 0:  # a new round, before its first class: welcome them to it; the earlier round sits in the archive below
            out += (f'<div class="sec"><h2>{WORD} {cur_cycle}</h2></div><div class="hero-card"><span class="now">{WORD} {cur_cycle}</span>'
                    f'<div class="title">{WORD} {cur_cycle} starts at our next class</div>'
                    f'<div class="subtitle">Your first {WORD} {cur_cycle} homework appears here after it</div>'
                    f'<p class="desc">Everything from {WORD} {cur_cycle - 1} is saved below in your archive, with its Fix File.</p></div>')
        elif latest in nohw:
            out += ('<div class="sec"><h2>This week</h2></div><div class="hero-card"><span class="now">This week</span>'
                    f'<div class="title">No homework this week</div><div class="subtitle">Session {latest} was a class-only session</div>'
                    '<p class="desc">Take a few minutes before our next class to look through your Fix File, or go back to any earlier homework below.</p></div>')
        else:
            out += f'<div class="sec"><h2>This week</h2></div>{card_html(this[1], "../../")}'
        fix_now = bool(fix) and int(st.get("fixfile_cycle", cur_cycle)) >= cur_cycle
        fixc = fix_counts(fix) if fix_now else None  # an old cycle's Fix File: its session counts don't belong on this cycle's sessions
        push_add = sum(v for k, v in (fixc or {}).get("ses", {}).items() if k > total)  # cards added in the Production Push sessions (after the last homework session)
        push_ses = max([k for k, v in (fixc or {}).get("ses", {}).items() if k > total and v] or [0])
        if fix_now:
            out += fix_card(fix, fixc, push_ses or latest)
        out += f'<div class="sec"><h2>{(WORD + " " + str(cur_cycle) + ": your") if cur_cycle > 1 and "cycle_word" in st else "Your"} {total + 2} sessions</h2><small>Each homework appears here when it&rsquo;s ready</small></div><ol class="tl">'
        for n in range(1, total + 1):
            c = bywk.get(n)
            if c:
                is_cur = (n == latest) and not push_ses
                cls = "cur" if is_cur else "done"
                add = (fixc or {}).get("ses", {}).get(n, 0)
                inner = (f'<a class="tl-btn{" cur" if is_cur else ""}" href="../../{c["href"]}">Session {n} Homework&nbsp;&rarr;</a>'
                         + (f'<span class="fc-add">+{add} card{"" if add == 1 else "s"}</span>' if add else ""))
                mark = "&#10003;" if not is_cur else str(n)
            elif n in nohw:
                cls, inner, mark = ("cur" if n == latest else "done"), f'<span class="lbl">Session {n}</span><span class="soon">no homework</span>', ("&#10003;" if n < latest else str(n))
            elif n < latest:
                cls, inner, mark = "done", f'<span class="lbl">Session {n} Homework</span><span class="soon">done in class</span>', "&#10003;"
            else:
                cls, inner, mark = "", f'<span class="lbl">Session {n} Homework</span>', str(n)
            out += f'<li class="{cls}"><span class="dot">{mark}</span>{inner}</li>'
        fix_old = bool(fix) and int(st.get("fixfile_cycle", cur_cycle)) < cur_cycle
        if fix and not fix_old:
            out += (f'<li class="fixnode"><span class="dot">&#9733;</span><a class="tl-btn cur" href="../../{html.escape(fix)}">Sessions {total + 1} &amp; {total + 2}: complete Production Push&nbsp;&rarr;</a>'
                    + (f'<span class="fc-add">+{push_add} card{"" if push_add == 1 else "s"}</span>' if push_add else "") + '</li>'
                    '<li class="note"><span class="dot"></span><span class="soon">We use your Fix File in class for a complete Production Push of everything from the cycle. No new homework.</span></li>')
        else:
            out += (f'<li class="fixnode"><span class="dot">&#9733;</span><span class="lbl">Sessions {total + 1} &amp; {total + 2}: complete Production Push</span></li>'
                    '<li class="note"><span class="dot"></span><span class="soon">We use your Fix File in class for a complete Production Push of everything from the cycle. No new homework.</span></li>')
        out += "</ol>"
        older = [(k, c) for k, c in weekly if k[0] < cur_cycle]
        prev = st.get("fixfile_prev") or {}  # a finished cycle's Fix File, once "fixfile" points at the current cycle's
        if older or fix_old or prev:
            n_old = len(older) + (1 if fix_old else 0) + (1 if prev else 0)
            out += (f'<details class="arch"><summary><h2>Your archive</h2>'
                    f'<small>Previous {WORD.lower()}{"s" if cur_cycle > 2 else ""} &middot; {n_old} item{"s" if n_old != 1 else ""}</small>'
                    f'<span class="chev" aria-hidden="true"></span></summary><div class="rows">')
            if prev:
                out += (f'<a class="row" href="../../{html.escape(prev["href"])}"><span class="badge alt">&#9733;</span>'
                        f'<span class="wk">{WORD} {prev["cycle"]} Fix File</span><span class="sub">Final review</span><span class="go">&rarr;</span></a>')
            if fix_old:
                out += (f'<a class="row" href="../../{html.escape(fix)}"><span class="badge alt">&#9733;</span>'
                        f'<span class="wk">{WORD} {st["fixfile_cycle"]} Fix File</span><span class="sub">Final review</span><span class="go">&rarr;</span></a>')
            out += "".join(row_html(c, k, "../../") for k, c in older)
            out += "</div></details>"
    if extra and (not on_cycle or st.get("show_practice")):
        out += '<div class="sec"><h2>Practice</h2></div><div class="rows">'
        out += "".join(row_html(c, None, "../../") for c in extra)
        out += "</div>"
    if not on_cycle and st.get("start"):  # enrolled, cycle not started yet: welcome them, never the sales box
        out += ('<div class="sec"><h2>Welcome</h2></div><div class="hero-card"><span class="now">Your 12-session cycle</span>'
                '<div class="title">We&rsquo;re about to start</div>'
                '<ul class="hl"><li><b>After every class</b> your homework appears here, made from your own errors</li>'
                '<li><b>Your Fix File</b> grows with every session, so the corrections stay</li>'
                '<li><b>Your next class</b> is always in the top corner of this page</li></ul></div>')
    elif not on_cycle:
        out += PROMO
    os.makedirs(f"{ROOT}/s/{st['slug']}", exist_ok=True)
    out += keep_pack(st)
    out += share_section(st)
    out += pwa_hint()
    out += "</main>" + TAIL.replace("</body>", NEXT_JS + present_js(st) + "</body>")
    os.makedirs(f"{ROOT}/s/{st['slug']}", exist_ok=True)
    open(f"{ROOT}/s/{st['slug']}/index.html", "w").write(out)
    pwa_files(st["slug"], st["name"].split()[0], st["name"])

LANDING = """<header class="band"><div class="band-in"><img src="logo-vertical-transparent.png" alt="Real English Errors: Real students. Real errors. Real fixes.">
<div><p class="eyebrow">Student page</p><h1>Your homework, <em>all in one place</em></h1>
<p class="lede">Open your personal page to find this week&rsquo;s exercises, and every week before it.</p></div></div></header>
<main class="main"><div class="enter-card"><form id="f" autocomplete="off"><label for="n">What&rsquo;s your name?</label>
<div class="enter"><input id="n" type="text" placeholder="Your name" autocapitalize="words" required><button type="submit">Open my page</button></div>
<p id="msg" class="msg" role="alert"></p></form></div>
<div class="feats"><div class="feat"><span class="n">1</span><b>This week&rsquo;s homework</b><span>New homework is added here when it&rsquo;s ready, made for your errors.</span></div>
<div class="feat"><span class="n">2</span><b>Every past week</b><span>Come back to any lesson to review it again.</span></div>
<div class="feat"><span class="n">3</span><b>Your class link</b><span>If we meet on Google Meet, join your lessons from the same page.</span></div></div></main>
<script>
var SALT="__SALT__";
var CYR={"а":"a","б":"b","в":"v","г":"g","д":"d","е":"e","ё":"e","ж":"zh","з":"z","и":"i","й":"i","к":"k","л":"l","м":"m","н":"n","о":"o","п":"p","р":"r","с":"s","т":"t","у":"u","ф":"f","х":"kh","ц":"ts","ч":"ch","ш":"sh","щ":"shch","ъ":"","ы":"y","ь":"","э":"e","ю":"yu","я":"ya"};
function norm(s){s=s.toLowerCase().replace(/\u0131/g,"i").replace(/./g,function(c){return c in CYR?CYR[c]:c});return s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().replace(/\u0131/g,"i").replace(/[^a-z0-9]/g,"");}
async function slug(s){var d=await crypto.subtle.digest("SHA-256",new TextEncoder().encode(SALT+":"+norm(s)));
return Array.from(new Uint8Array(d)).map(function(x){return x.toString(16).padStart(2,"0")}).join("").slice(0,16);}
document.getElementById("f").addEventListener("submit",async function(e){
e.preventDefault();var msg=document.getElementById("msg");msg.textContent="";
var v=document.getElementById("n").value;if(!norm(v)){return;}
try{var u="s/"+await slug(v)+"/";var r=await fetch(u,{cache:"no-store"});
if(r.ok){location.href=u;}else{msg.textContent="We couldn\u2019t find that name. Check the spelling, or message Bianca.";}}
catch(x){msg.textContent="Something went wrong. Please try again.";}});
</script>"""
# every student's page and current homework, for the Students board (read by sync_board.py; private, never committed)
SITE = "https://realenglisherrors.github.io/practice/"
_links = {}
for st in ACTIVE:
    host = next((x for x in students if st["id"] in x.get("members", [])), st)  # pair members share the pair's page
    wk = sorted(((week_key(c), c) for c in cards if c["student"] == st["id"] and week_key(c)), key=lambda x: x[0], reverse=True)
    _links[st["id"]] = {"page": f"{SITE}s/{host['slug']}/",
                        "hw": (SITE + wk[0][1]["href"]) if wk else "",
                        "hw_title": wk[0][1]["title"] if wk else ""}
json.dump(_links, open(f"{ROOT}/private/site_links.json", "w"), indent=1, ensure_ascii=False)

idx = HEAD.format(look=look_links(), robots='<meta name="robots" content="noindex">\n', title="Real English Errors", css=CSS, extra="")
idx += LANDING.replace("__SALT__", SALT) + TAIL
open(f"{ROOT}/index.html", "w").write(idx)
print(f"Built index + {len(students)} student pages, {len(cards)} cards")
