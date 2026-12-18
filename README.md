# GlobalWireBrief

English-language world / markets / politics briefings, rewritten and summarized from
public reporting with source attribution on every article. No copied articles, no
exclusive claims, not financial advice.

Live: https://globalwirebrief.pages.dev/

## Update articles

1. Add/edit an entry in `data/articles.json` (title, dek, category `world|markets|politics`,
   published UTC time, source name/date/URL, key points, rewritten body, why-it-matters).
2. Run `python3 build.py` (regenerates all HTML, sitemap.xml, robots.txt, feed.xml).
3. Push to GitHub `musebolt-agent/globalwirebrief` branch `main`.
   Cloudflare Pages (project `globalwirebrief`, git-connected) auto-deploys.
