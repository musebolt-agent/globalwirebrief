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

## Email subscribe (free)

Form on every page + `/subscribe/` posts to the `globalwirebrief-api`
Cloudflare Worker (`worker/worker.js`), stored in KV namespace
`gwb-subscribers`. Honeypot + per-IP rate limit; `/unsubscribe/` removes an
address immediately. No email is sent yet (no sender/domain configured), so
the list cannot be spammed. Double opt-in code is built in: set Worker vars
`DOUBLE_OPT_IN=1`, `RESEND_API_KEY`, `MAIL_FROM` (verified domain) to enable
confirmation emails. Deploy worker: `python3 worker/deploy.py`.

## Telegram bot (free)

Same Worker broadcasts new articles (cron checks `feed.xml` every 15 min) to
bot subscribers / optional channel. Setup (BotFather token) is 3 steps, see
`telegram-bot/README.md`. Token is a Worker variable, never in this repo.
