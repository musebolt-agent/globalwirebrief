# GlobalWireBrief Telegram bot

Broadcasts new GlobalWireBrief articles to Telegram subscribers (and optionally
a channel). Runs free on the existing Cloudflare Worker
(`globalwirebrief-api`, cron every 15 minutes checks `feed.xml`); no server to
pay for. Bot code: `../worker/worker.js` (webhook + scheduled broadcast).
`bot.py` in this folder is an equivalent standalone polling version if you
ever prefer running it on your own machine.

Commands for readers: `/start` subscribe, `/stop` unsubscribe, `/latest` newest briefings.

## Setup — 3 steps (user)

1. In Telegram, open **@BotFather**, send `/newbot`, pick a name and username
   (e.g. `GlobalWireBriefBot`). BotFather replies with a bot **token**.
   Never commit or share the token in chat/repo.
2. Put the token into the Worker: Cloudflare dashboard → Workers & Pages →
   `globalwirebrief-api` → Settings → Variables → add `TELEGRAM_BOT_TOKEN`
   (encrypt it). Optional: also add `TELEGRAM_CHANNEL` = `@yourchannel` after
   creating a channel and adding the bot as admin. (Or hand the token to Bolt
   via the Secure Vault and Bolt deploys it.)
3. Open your bot in Telegram and send `/start`. Within 15 minutes the Worker
   registers its webhook automatically; from then on every new article is
   broadcast to subscribers/channel. Test with `/latest`.

Notes: the first cron run after setup only records the current latest article
as a baseline, so old articles are not spammed. New articles published after
that are sent once.
