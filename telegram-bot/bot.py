#!/usr/bin/env python3
"""Standalone GlobalWireBrief Telegram bot (stdlib only, long polling).

Prefer the Cloudflare Worker version (../worker/worker.js) — it needs no host.
Use this only on a machine that stays on:
  TELEGRAM_BOT_TOKEN=... TELEGRAM_CHANNEL=@yourchannel python3 bot.py
Token comes from the environment only; never commit it.
State (subscribers, last article) is kept in state.json beside this file.
"""
import html, json, os, re, threading, time, urllib.request

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHANNEL = os.environ.get("TELEGRAM_CHANNEL", "")
FEED = "https://globalwirebrief.pages.dev/feed.xml"
STATE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "state.json")

def api(method, payload):
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{TOKEN}/{method}",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)

def load_state():
    if os.path.exists(STATE_FILE):
        return json.load(open(STATE_FILE))
    return {"subscribers": [], "last_guid": None, "offset": 0}

def save_state(s):
    json.dump(s, open(STATE_FILE, "w"))

def latest(n=5):
    xml = urllib.request.urlopen(FEED, timeout=30).read().decode()
    items = re.findall(
        r"<item><title>(.*?)</title><link>(.*?)</link><guid>(.*?)</guid>.*?"
        r"<description>(.*?)</description></item>", xml, re.S)
    return [{"title": html.unescape(t), "link": l, "guid": g,
             "desc": html.unescape(d)} for t, l, g, d in items[:n]]

def send(chat_id, text):
    try:
        api("sendMessage", {"chat_id": chat_id, "parse_mode": "HTML", "text": text})
    except Exception as e:
        print("send failed", chat_id, e)

def broadcast_loop(state):
    while True:
        try:
            arts = latest()
            if arts:
                if state["last_guid"] is None:
                    state["last_guid"] = arts[0]["guid"]  # baseline, no spam
                    save_state(state)
                else:
                    fresh = []
                    for a in arts:
                        if a["guid"] == state["last_guid"]:
                            break
                        fresh.append(a)
                    targets = list(state["subscribers"]) + ([CHANNEL] if CHANNEL else [])
                    for a in reversed(fresh):
                        text = (f"📰 <b>{html.escape(a['title'])}</b>\n"
                                f"{html.escape(a['desc'])}\n"
                                f"<a href=\"{a['link']}\">Read the briefing</a>")
                        for t in targets:
                            send(t, text)
                    if fresh:
                        state["last_guid"] = arts[0]["guid"]
                        save_state(state)
        except Exception as e:
            print("broadcast check failed", e)
        time.sleep(900)

def main():
    state = load_state()
    threading.Thread(target=broadcast_loop, args=(state,), daemon=True).start()
    print("bot running; /start /stop /latest")
    while True:
        try:
            updates = api("getUpdates", {"offset": state["offset"], "timeout": 50})
            for u in updates.get("result", []):
                state["offset"] = u["update_id"] + 1
                msg = u.get("message") or {}
                chat = str((msg.get("chat") or {}).get("id", ""))
                text = (msg.get("text") or "").strip()
                if not chat:
                    continue
                if text.startswith("/start"):
                    if chat not in state["subscribers"]:
                        state["subscribers"].append(chat)
                    send(chat, "📰 <b>GlobalWireBrief</b> — world, markets and politics, "
                               "brief and sourced.\n/latest for the newest, /stop to unsubscribe.")
                elif text.startswith("/stop"):
                    state["subscribers"] = [c for c in state["subscribers"] if c != chat]
                    send(chat, "Unsubscribed. Send /start anytime to rejoin.")
                elif text.startswith("/latest"):
                    body = "\n".join(
                        f"• <a href=\"{a['link']}\">{html.escape(a['title'])}</a>"
                        for a in latest(3)) or "No briefings yet."
                    send(chat, "<b>Latest briefings</b>\n" + body)
                save_state(state)
        except Exception as e:
            print("poll failed", e)
            time.sleep(5)

if __name__ == "__main__":
    main()
