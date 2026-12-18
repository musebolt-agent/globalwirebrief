// GlobalWireBrief API Worker (free tier: Workers + KV).
// - POST /subscribe    {email, website?}  email list signup (honeypot + rate limit)
// - POST /unsubscribe  {email}            remove from list
// - GET  /health
// - POST /telegram/webhook                Telegram bot updates (needs TELEGRAM_BOT_TOKEN var)
// - scheduled (cron)                      checks feed.xml, broadcasts new articles to
//                                         Telegram subscribers / channel, self-registers webhook
//
// Email double opt-in: when an email sender is configured later (RESEND_API_KEY +
// MAIL_FROM vars), set DOUBLE_OPT_IN=1 and subscribers start as "pending" until
// they open GET /confirm?email=..&token=.. (HMAC token, see confirmToken()).
// Until then signups are confirmed immediately and NO email is sent, so the
// list never receives spam from this worker.

const SITE = "https://globalwirebrief.pages.dev";
const FEED = SITE + "/feed.xml";
const ALLOWED_ORIGINS = new Set([SITE]);

function cors(req) {
  const origin = req.headers.get("Origin") || "";
  const allow = ALLOWED_ORIGINS.has(origin) ? origin : SITE;
  return {
    "Access-Control-Allow-Origin": allow,
    "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
    "Vary": "Origin",
  };
}
function json(req, obj, status = 200) {
  return new Response(JSON.stringify(obj), {
    status,
    headers: { "Content-Type": "application/json", ...cors(req) },
  });
}
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
async function sha256(s) {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
}
async function confirmToken(env, email) {
  const secret = env.WEBHOOK_SECRET || "gwb";
  return (await sha256(secret + ":" + email)).slice(0, 32);
}
async function sendConfirmEmail(env, email) {
  // Only runs when a sender is configured; free tiers need a verified domain.
  if (!env.RESEND_API_KEY || !env.MAIL_FROM) return false;
  const token = await confirmToken(env, email);
  const url = `https://globalwirebrief-api.magiccosmos765.workers.dev/confirm?email=${encodeURIComponent(email)}&token=${token}`;
  const r = await fetch("https://api.resend.com/emails", {
    method: "POST",
    headers: { Authorization: `Bearer ${env.RESEND_API_KEY}`, "Content-Type": "application/json" },
    body: JSON.stringify({
      from: env.MAIL_FROM, to: [email],
      subject: "Confirm your GlobalWireBrief subscription",
      text: `Confirm your free GlobalWireBrief subscription:\n${url}\n\nIf you did not sign up, ignore this email.`,
    }),
  });
  return r.ok;
}

async function handleSubscribe(req, env) {
  let body;
  try { body = await req.json(); } catch { return json(req, { ok: false, error: "Invalid request." }, 400); }
  if (body.website) return json(req, { ok: true, message: "Subscribed." }); // honeypot: silently drop bots
  const email = String(body.email || "").trim().toLowerCase();
  if (!EMAIL_RE.test(email) || email.length > 254)
    return json(req, { ok: false, error: "Please enter a valid email address." }, 400);

  // Rate limit: 10 signups per IP per hour.
  const ip = req.headers.get("CF-Connecting-IP") || "unknown";
  const rlKey = `rl:${await sha256(ip)}:${new Date().toISOString().slice(0, 13)}`;
  const count = parseInt((await env.SUBSCRIBERS.get(rlKey)) || "0", 10);
  if (count >= 10) return json(req, { ok: false, error: "Too many attempts. Try again later." }, 429);
  await env.SUBSCRIBERS.put(rlKey, String(count + 1), { expirationTtl: 7200 });

  const key = "sub:" + (await sha256(email));
  const existing = await env.SUBSCRIBERS.get(key, "json");
  const now = new Date().toISOString();
  const doubleOptIn = env.DOUBLE_OPT_IN === "1" && env.RESEND_API_KEY && env.MAIL_FROM;
  if (existing && existing.status === "confirmed")
    return json(req, { ok: true, message: "You are already subscribed." });
  const record = {
    email,
    status: doubleOptIn ? "pending" : "confirmed",
    created_at: existing?.created_at || now,
    updated_at: now,
    source: "website",
  };
  await env.SUBSCRIBERS.put(key, JSON.stringify(record));
  if (doubleOptIn) {
    await sendConfirmEmail(env, email);
    return json(req, { ok: true, message: "Almost done — check your inbox to confirm." });
  }
  return json(req, { ok: true, message: "Subscribed. Welcome to GlobalWireBrief." });
}

async function handleUnsubscribe(req, env) {
  let body;
  try { body = await req.json(); } catch { return json(req, { ok: false, error: "Invalid request." }, 400); }
  const email = String(body.email || "").trim().toLowerCase();
  if (!EMAIL_RE.test(email)) return json(req, { ok: false, error: "Please enter a valid email address." }, 400);
  const key = "sub:" + (await sha256(email));
  const existing = await env.SUBSCRIBERS.get(key, "json");
  if (existing) {
    existing.status = "unsubscribed";
    existing.updated_at = new Date().toISOString();
    await env.SUBSCRIBERS.put(key, JSON.stringify(existing));
  }
  return json(req, { ok: true, message: "Unsubscribed. You will not receive further emails." });
}

async function handleConfirm(req, env, url) {
  const email = (url.searchParams.get("email") || "").trim().toLowerCase();
  const token = url.searchParams.get("token") || "";
  const page = (msg) => new Response(
    `<!DOCTYPE html><meta charset="utf-8"><title>GlobalWireBrief</title><body style="font-family:Georgia,serif;max-width:560px;margin:60px auto;padding:0 16px"><h1>GlobalWireBrief</h1><p>${msg}</p><p><a href="${SITE}/">Back to the latest briefings</a></p>`,
    { headers: { "Content-Type": "text/html; charset=utf-8" } });
  if (!EMAIL_RE.test(email) || token !== (await confirmToken(env, email)))
    return page("This confirmation link is invalid.");
  const key = "sub:" + (await sha256(email));
  const existing = await env.SUBSCRIBERS.get(key, "json");
  if (!existing) return page("This confirmation link is invalid.");
  existing.status = "confirmed";
  existing.updated_at = new Date().toISOString();
  await env.SUBSCRIBERS.put(key, JSON.stringify(existing));
  return page("Subscription confirmed. Welcome to GlobalWireBrief.");
}

// ---------- Telegram bot ----------
async function tg(env, method, payload) {
  if (!env.TELEGRAM_BOT_TOKEN) return null;
  const r = await fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/${method}`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return r.json().catch(() => null);
}
const escHtml = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
async function latestArticles(n = 3) {
  const xml = await (await fetch(FEED)).text();
  const items = [...xml.matchAll(/<item><title>(.*?)<\/title><link>(.*?)<\/link><guid>(.*?)<\/guid>.*?<description>(.*?)<\/description><\/item>/gs)];
  return items.slice(0, n).map((m) => ({
    title: m[1].replace(/&amp;/g, "&"), link: m[2], guid: m[3],
    desc: m[4].replace(/&amp;/g, "&"),
  }));
}
async function handleTelegram(req, env) {
  if ((req.headers.get("X-Telegram-Bot-Api-Secret-Token") || "") !== (env.WEBHOOK_SECRET || ""))
    return new Response("forbidden", { status: 403 });
  const update = await req.json().catch(() => ({}));
  const msg = update.message;
  if (!msg || !msg.chat) return new Response("ok");
  const chatId = String(msg.chat.id);
  const text = (msg.text || "").trim();
  if (text.startsWith("/start")) {
    await env.SUBSCRIBERS.put("tg:" + chatId, JSON.stringify({ chat_id: chatId, since: new Date().toISOString() }));
    await tg(env, "sendMessage", { chat_id: chatId, parse_mode: "HTML",
      text: "📰 <b>GlobalWireBrief</b> — world, markets and politics, brief and sourced.\nYou will get new briefings here. /latest for the newest, /stop to unsubscribe." });
  } else if (text.startsWith("/stop")) {
    await env.SUBSCRIBERS.delete("tg:" + chatId);
    await tg(env, "sendMessage", { chat_id: chatId, text: "Unsubscribed. Send /start anytime to rejoin." });
  } else if (text.startsWith("/latest")) {
    const arts = await latestArticles(3);
    const body = arts.map((a) => `• <a href="${a.link}">${escHtml(a.title)}</a>`).join("\n") || "No briefings yet.";
    await tg(env, "sendMessage", { chat_id: chatId, parse_mode: "HTML", disable_web_page_preview: true,
      text: "<b>Latest briefings</b>\n" + body });
  }
  return new Response("ok");
}
async function broadcastNew(env) {
  if (!env.TELEGRAM_BOT_TOKEN) return;
  // Self-register webhook (idempotent) so setup needs no manual curl.
  await tg(env, "setWebhook", {
    url: "https://globalwirebrief-api.magiccosmos765.workers.dev/telegram/webhook",
    secret_token: env.WEBHOOK_SECRET || "",
    allowed_updates: ["message"],
  });
  const arts = await latestArticles(5);
  if (!arts.length) return;
  const last = await env.SUBSCRIBERS.get("tg:last_guid");
  if (!last) { // first run: set baseline, do not spam old articles
    await env.SUBSCRIBERS.put("tg:last_guid", arts[0].guid);
    return;
  }
  const fresh = [];
  for (const a of arts) { if (a.guid === last) break; fresh.push(a); }
  if (!fresh.length) return;
  const targets = [];
  let cursor;
  do {
    const page = await env.SUBSCRIBERS.list({ prefix: "tg:", cursor });
    for (const k of page.keys) if (k.name !== "tg:last_guid") targets.push(k.name.slice(3));
    cursor = page.list_complete ? undefined : page.cursor;
  } while (cursor);
  if (env.TELEGRAM_CHANNEL) targets.push(env.TELEGRAM_CHANNEL);
  for (const a of fresh.reverse()) {
    const text = `📰 <b>${escHtml(a.title)}</b>\n${escHtml(a.desc)}\n<a href="${a.link}">Read the briefing</a>`;
    for (const chatId of targets)
      await tg(env, "sendMessage", { chat_id: chatId, parse_mode: "HTML", text });
  }
  await env.SUBSCRIBERS.put("tg:last_guid", arts[0].guid);
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    if (req.method === "OPTIONS") return new Response(null, { headers: cors(req) });
    if (url.pathname === "/health") return json(req, { ok: true, service: "globalwirebrief-api" });
    if (url.pathname === "/subscribe" && req.method === "POST") return handleSubscribe(req, env);
    if (url.pathname === "/unsubscribe" && req.method === "POST") return handleUnsubscribe(req, env);
    if (url.pathname === "/confirm" && req.method === "GET") return handleConfirm(req, env, url);
    if (url.pathname === "/telegram/webhook" && req.method === "POST") return handleTelegram(req, env);
    return json(req, { ok: false, error: "Not found." }, 404);
  },
  async scheduled(event, env, ctx) {
    ctx.waitUntil(broadcastNew(env));
  },
};
