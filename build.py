#!/usr/bin/env python3
"""GlobalWireBrief static builder. Edit data/articles.json, run python3 build.py, push to GitHub; Cloudflare Pages auto-deploys."""
import json, os, html, datetime
ROOT=os.path.dirname(os.path.abspath(__file__))
BASE="https://globalwirebrief.pages.dev"
BRAND="GlobalWireBrief"
TAG="World, markets and politics — brief, sourced, in plain English."
CATS={"world":"World / War","markets":"Markets","politics":"Politics"}
arts=json.load(open(os.path.join(ROOT,"data/articles.json")))
arts.sort(key=lambda a:a["published"],reverse=True)
_latest=datetime.datetime.fromisoformat(arts[0]["published"].replace("Z","+00:00"))
TOPDATE=_latest.strftime("%A, %B %-d, %Y"); TOPUPD=_latest.strftime("%H:%M UTC")
LASTMOD=_latest.strftime("%Y-%m-%d"); METADATE=_latest.strftime("%B %-d, %Y")
def esc(s): return html.escape(s,quote=True)
def fmt(iso):
    d=datetime.datetime.fromisoformat(iso.replace("Z","+00:00"))
    return d.strftime("%B %-d, %Y · %H:%M UTC")
CSS="""*{box-sizing:border-box}body{margin:0;font-family:Georgia,'Times New Roman',serif;color:#161616;background:#fff;line-height:1.6}
a{color:#0b3d91;text-decoration:none}a:hover{text-decoration:underline}
.topbar{background:#111;color:#fff;font-family:Arial,sans-serif;font-size:13px;padding:7px 16px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:6px}
header{border-bottom:3px solid #111;padding:22px 16px 12px;text-align:center}
.logo{font-size:42px;font-weight:900;letter-spacing:-1px;color:#111}.logo span{color:#b3001b}
.tag{font-family:Arial,sans-serif;color:#555;font-size:14px;margin-top:2px}
nav{font-family:Arial,sans-serif;font-weight:700;font-size:14px;text-transform:uppercase;letter-spacing:.06em;padding:10px;border-bottom:1px solid #ddd;text-align:center}
nav a{color:#111;margin:0 14px}
.wrap{max-width:1080px;margin:0 auto;padding:24px 16px 40px}
.lead{border-bottom:1px solid #ddd;padding-bottom:22px;margin-bottom:22px}
.kicker{font-family:Arial,sans-serif;font-size:12px;font-weight:800;letter-spacing:.12em;text-transform:uppercase;color:#b3001b}
h1{font-size:38px;line-height:1.15;margin:8px 0}h2{font-size:26px;line-height:1.25;margin:6px 0}
.dek{font-size:19px;color:#333}.meta{font-family:Arial,sans-serif;font-size:13px;color:#666;margin:10px 0}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:22px}
.card{border-top:2px solid #111;padding-top:12px}.card p{color:#333}
.article{max-width:760px;margin:0 auto}.article p{font-size:18px}
.keybox{background:#f6f6f2;border-left:4px solid #b3001b;padding:14px 18px;margin:20px 0;font-family:Arial,sans-serif;font-size:15px}
.sourcebox{background:#eef3fb;border:1px solid #c9d8f2;padding:14px 18px;margin:24px 0;font-family:Arial,sans-serif;font-size:14px}
footer{background:#111;color:#ddd;font-family:Arial,sans-serif;font-size:13px;padding:28px 16px;margin-top:30px}
footer .wrap{padding:0}footer a{color:#fff}
.subscribe{background:#f6f6f2;border:1px solid #ddd;border-top:3px solid #b3001b;padding:22px;margin:34px 0 6px;text-align:center}
.subscribe h2{margin:0 0 6px}.subscribe p{font-family:Arial,sans-serif;color:#444;margin:0 auto 14px;max-width:560px}
.subscribe form{display:flex;gap:8px;justify-content:center;flex-wrap:wrap}
.subscribe input[type=email]{font-family:Arial,sans-serif;font-size:16px;padding:11px 14px;border:1px solid #999;min-width:min(320px,85vw)}
.subscribe button{font-family:Arial,sans-serif;font-size:15px;font-weight:700;background:#b3001b;color:#fff;border:0;padding:11px 22px;cursor:pointer}
.subscribe button:hover{background:#8f0016}.subscribe .hp{position:absolute;left:-9999px}
.subscribe .msg{font-family:Arial,sans-serif;font-size:14px;margin-top:10px;min-height:20px}
.subscribe .fine{font-size:12px;color:#777;margin-top:4px}
@media(max-width:640px){.logo{font-size:32px}h1{font-size:29px}.dek{font-size:17px}nav a{margin:0 7px}}
"""
API="https://globalwirebrief-api.magiccosmos765.workers.dev"
SUBSCRIBE_BOX=f"""<section class="subscribe" id="subscribe"><h2>The briefing, in your inbox</h2>
<p>Free email updates when new world, markets and politics briefings publish. No spam, unsubscribe anytime.</p>
<form id="gwb-sub-form"><input type="email" name="email" placeholder="you@example.com" required autocomplete="email" aria-label="Email address">
<input class="hp" type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">
<button type="submit">Subscribe free</button></form>
<div class="msg" id="gwb-sub-msg" role="status"></div>
<div class="fine">We store only your email address to send briefings. <a href="/unsubscribe/">Unsubscribe</a></div></section>
<script>
document.getElementById('gwb-sub-form').addEventListener('submit',async function(e){{
e.preventDefault();var f=e.target,m=document.getElementById('gwb-sub-msg');
m.textContent='Subscribing…';
try{{var r=await fetch('{API}/subscribe',{{method:'POST',headers:{{'Content-Type':'application/json'}},
body:JSON.stringify({{email:f.email.value,website:f.website.value}})}});
var d=await r.json();m.textContent=d.message||d.error||'Something went wrong.';
if(d.ok)f.reset();}}catch(err){{m.textContent='Network error. Please try again.';}}}});
</script>"""
UNSUBSCRIBE_BODY=f"""<article class="article"><h1>Unsubscribe</h1>
<p>Enter the email address you subscribed with and we will remove it from the GlobalWireBrief list immediately.</p>
<section class="subscribe"><form id="gwb-unsub-form">
<input type="email" name="email" placeholder="you@example.com" required autocomplete="email" aria-label="Email address">
<button type="submit">Unsubscribe</button></form>
<div class="msg" id="gwb-unsub-msg" role="status"></div></section>
<script>
document.getElementById('gwb-unsub-form').addEventListener('submit',async function(e){{
e.preventDefault();var f=e.target,m=document.getElementById('gwb-unsub-msg');
m.textContent='Working…';
try{{var r=await fetch('{API}/unsubscribe',{{method:'POST',headers:{{'Content-Type':'application/json'}},
body:JSON.stringify({{email:f.email.value}})}});
var d=await r.json();m.textContent=d.message||d.error||'Something went wrong.';
if(d.ok)f.reset();}}catch(err){{m.textContent='Network error. Please try again.';}}}});
</script></article>"""
def page(title,desc,path,body,extra="",subscribe=True):
    url=BASE+path
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} | {BRAND}</title><meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website"><meta property="og:site_name" content="{BRAND}">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}"><meta name="twitter:card" content="summary">
{extra}<link rel="stylesheet" href="/styles.css">
<link rel="alternate" type="application/rss+xml" title="{BRAND}" href="/feed.xml"></head><body>
<div class="topbar"><span>{TOPDATE}</span><span>Summaries from public sources · Updated {TOPUPD}</span></div>
<header><a class="logo" href="/">Global<span>Wire</span>Brief</a><div class="tag">{TAG}</div></header>
<nav><a href="/">Latest</a><a href="/world/">World / War</a><a href="/markets/">Markets</a><a href="/politics/">Politics</a><a href="/about/">About &amp; Sources</a><a href="/subscribe/">Subscribe</a></nav>
<main class="wrap">{body}{SUBSCRIBE_BOX if subscribe else ""}</main>
<footer><div class="wrap"><strong>{BRAND}</strong> publishes short English-language briefings rewritten and summarized from publicly available reporting by established news organizations. We do not claim exclusives and we credit and link the original source on every article.<br><br>
<strong>Disclaimer:</strong> Content is for general information only and is not financial, investment, legal or other professional advice. Markets and fast-moving events can change after publication; always check the linked original source before acting.<br><br>
<a href="/about/">About &amp; Sources</a> · <a href="/subscribe/">Subscribe</a> · <a href="/unsubscribe/">Unsubscribe</a> · <a href="/sitemap.xml">Sitemap</a> · <a href="/feed.xml">RSS</a> · © 2026 {BRAND}</div></footer>
</body></html>"""
def card(a):
    return f"""<article class="card"><div class="kicker">{esc(a['category_label'])}</div>
<h2><a href="/article/{a['slug']}/">{esc(a['title'])}</a></h2><p>{esc(a['dek'])}</p>
<div class="meta">{fmt(a['published'])} · Source: {esc(a['source_name'])}</div></article>"""
def write(path,content):
    p=os.path.join(ROOT,path); os.makedirs(os.path.dirname(p),exist_ok=True)
    open(p,"w").write(content); print(path)
write("styles.css",CSS)
lead=arts[0]
body=f"""<section class="lead"><div class="kicker">Top story · {esc(lead['category_label'])}</div>
<h1><a href="/article/{lead['slug']}/" style="color:#111">{esc(lead['title'])}</a></h1>
<p class="dek">{esc(lead['dek'])}</p><div class="meta">{fmt(lead['published'])} · Source: {esc(lead['source_name'])}, {esc(lead['source_date'])}</div></section>
<h2>Latest briefings</h2><div class="grid">{''.join(card(a) for a in arts[1:])}</div>"""
write("index.html",page("World, Markets and Politics News Briefings",TAG+" Summarized from public sources with attribution, updated "+METADATE+".","/",body))
for slug,label in CATS.items():
    items=[a for a in arts if a["category"]==slug]
    b=f"<h1>{label}</h1><p class='dek'>Latest {label.lower()} briefings, summarized from public reporting with full source attribution.</p><div class='grid'>{''.join(card(a) for a in items)}</div>"
    write(f"{slug}/index.html",page(f"{label} News",f"Latest {label} news briefings summarized from trusted public sources.",f"/{slug}/",b))
for a in arts:
    kp="".join(f"<li>{esc(k)}</li>" for k in a["key_points"])
    paras="".join(f"<p>{esc(p)}</p>" for p in a["body"])
    ld=json.dumps({"@context":"https://schema.org","@type":"NewsArticle","headline":a["title"],"description":a["dek"],"datePublished":a["published"],"dateModified":a["published"],"mainEntityOfPage":f"{BASE}/article/{a['slug']}/","publisher":{"@type":"Organization","name":BRAND},"isBasedOn":a["source_url"]})
    b=f"""<article class="article"><div class="kicker"><a href="/{a['category']}/">{esc(a['category_label'])}</a></div>
<h1>{esc(a['title'])}</h1><p class="dek">{esc(a['dek'])}</p>
<div class="meta">Published {fmt(a['published'])} · Briefing by {BRAND} · Source: {esc(a['source_name'])}, {esc(a['source_date'])}</div>
<div class="keybox"><strong>Key points</strong><ul>{kp}</ul></div>{paras}
<h2>Why it matters</h2><p>{esc(a['why'])}</p>
<div class="sourcebox"><strong>Source &amp; attribution:</strong> This briefing is an original summary rewritten from public reporting by {esc(a['source_name'])} ({esc(a['source_date'])}). It is not a copy of the original article and {BRAND} claims no exclusive reporting. Read the full original here: <a href="{esc(a['source_url'])}" rel="noopener" target="_blank">{esc(a['source_url'])}</a><br><br>Not financial advice. Events may develop after publication.</div>
<p><a href="/{a['category']}/">More {esc(a['category_label'])} briefings →</a></p></article>"""
    write(f"article/{a['slug']}/index.html",page(a["title"],a["dek"],f"/article/{a['slug']}/",b,f'<script type="application/ld+json">{ld}</script>'))
about="""<article class="article"><h1>About &amp; Sources</h1>
<p>GlobalWireBrief is an English-language news briefing site for readers outside any single country. We cover world and war developments, markets, and politics in short, plain-English summaries.</p>
<h2>How we work</h2><p>Every briefing is rewritten in our own words from publicly available reporting by established news organizations and wire services. We do not copy articles, we do not claim exclusives, and we do not present other outlets' reporting as our own. Each article names its source, gives the source date, and links to the original so readers can verify and read further.</p>
<p>Where a story is developing, facts may change after publication. Timestamps on this site are shown in UTC unless stated otherwise.</p>
<h2>Sources we rely on</h2><p>Primary reliance is on reputable public wire and news reporting, including Reuters and other established international outlets named on each article. Public channels and social posts are treated only as leads, never as sole confirmation for a briefing.</p>
<h2>Disclaimer</h2><p>Content is for general information only. Nothing on GlobalWireBrief is financial, investment, legal or other professional advice, and nothing here is a recommendation to buy, sell or hold any asset. Always check the linked original source and, for financial decisions, a qualified adviser.</p>
<h2>Corrections</h2><p>If a summary misstates the underlying reporting, the original source linked on the article controls, and the briefing should be corrected to match it.</p></article>"""
write("about/index.html",page("About & Sources","How GlobalWireBrief summarizes public reporting with attribution, and its disclaimer.","/about/",about))
write("subscribe/index.html",page("Subscribe Free","Get GlobalWireBrief world, markets and politics briefings by free email. No spam, unsubscribe anytime.","/subscribe/","<article class='article'><h1>Subscribe free</h1><p>Join the GlobalWireBrief email list for short, sourced briefings on world events, markets and politics. Free forever, no spam, unsubscribe anytime.</p></article>"))
write("unsubscribe/index.html",page("Unsubscribe","Remove your email from the GlobalWireBrief list.","/unsubscribe/",UNSUBSCRIBE_BODY,subscribe=False))
urls=["/","/world/","/markets/","/politics/","/about/","/subscribe/"]+[f"/article/{a['slug']}/" for a in arts]
write("sitemap.xml",'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+
 "".join(f"<url><loc>{BASE}{u}</loc><lastmod>{LASTMOD}</lastmod></url>\n" for u in urls)+"</urlset>\n")
write("robots.txt",f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n")
items="".join(f"<item><title>{esc(a['title'])}</title><link>{BASE}/article/{a['slug']}/</link><guid>{BASE}/article/{a['slug']}/</guid><pubDate>{datetime.datetime.fromisoformat(a['published'].replace('Z','+00:00')).strftime('%a, %d %b %Y %H:%M:%S GMT')}</pubDate><description>{esc(a['dek'])} Source: {esc(a['source_name'])}.</description></item>" for a in arts)
write("feed.xml",f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>{BRAND}</title><link>{BASE}/</link><description>{TAG}</description>{items}</channel></rss>\n')
write("404.html",page("Page not found","The page you requested was not found on GlobalWireBrief.","/404.html","<h1>Page not found</h1><p><a href='/'>Return to the latest briefings</a>.</p>"))
print("done",len(arts),"articles")
