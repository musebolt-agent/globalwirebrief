#!/usr/bin/env python3
"""Deploy globalwirebrief-api Worker (KV binding + cron) via Cloudflare API.

Secrets: WEBHOOK_SECRET is generated once and kept in worker/.webhook_secret
(gitignored, never committed). TELEGRAM_BOT_TOKEN is NOT set here: add it in
Cloudflare dashboard > Workers > globalwirebrief-api > Settings > Variables,
or pass env GWB_TELEGRAM_BOT_TOKEN when deploying (never commit it).
Optional vars: GWB_TELEGRAM_CHANNEL=@channel, GWB_DOUBLE_OPT_IN=1 with
GWB_RESEND_API_KEY + GWB_MAIL_FROM for email confirmation.
"""
import json, os, sys, secrets, urllib.request, urllib.error, uuid
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

ACCT = "12ea19387f3903be7c763822576b9328"
SCRIPT = "globalwirebrief-api"
KV_NAMESPACE_ID = "09dcd0aada5947eea0c1cd0f669af8b6"  # gwb-subscribers
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "worker.js")
SECRET_FILE = os.path.join(HERE, ".webhook_secret")

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused")

def call(method, path, data=None, ctype="application/json"):
    req = urllib.request.Request(
        f"https://api.cloudflare.com/client/v4{path}", data=data, method=method,
        headers={"Content-Type": ctype})
    add_surrogate_to_request(req, "custom.cloudflare", allowed_hosts=["api.cloudflare.com"])
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=60) as r:
            return r.status, read_json_response(r)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="replace")[:1500]

if os.path.exists(SECRET_FILE):
    webhook_secret = open(SECRET_FILE).read().strip()
else:
    webhook_secret = secrets.token_urlsafe(24)
    open(SECRET_FILE, "w").write(webhook_secret)
    os.chmod(SECRET_FILE, 0o600)

bindings = [
    {"type": "kv_namespace", "name": "SUBSCRIBERS", "namespace_id": KV_NAMESPACE_ID},
    {"type": "plain_text", "name": "WEBHOOK_SECRET", "text": webhook_secret},
]
for env_name, var_name in [
    ("GWB_TELEGRAM_BOT_TOKEN", "TELEGRAM_BOT_TOKEN"),
    ("GWB_TELEGRAM_CHANNEL", "TELEGRAM_CHANNEL"),
    ("GWB_DOUBLE_OPT_IN", "DOUBLE_OPT_IN"),
    ("GWB_RESEND_API_KEY", "RESEND_API_KEY"),
    ("GWB_MAIL_FROM", "MAIL_FROM"),
]:
    if os.environ.get(env_name):
        bindings.append({"type": "plain_text", "name": var_name, "text": os.environ[env_name]})

boundary = "----gwb" + uuid.uuid4().hex
metadata = json.dumps({
    "main_module": "worker.js",
    "compatibility_date": "2025-06-01",
    "bindings": bindings,
})
code = open(SRC, "rb").read()
body = b""
body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"metadata\"\r\nContent-Type: application/json\r\n\r\n{metadata}\r\n".encode()
body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"worker.js\"; filename=\"worker.js\"\r\nContent-Type: application/javascript+module\r\n\r\n".encode()
body += code + f"\r\n--{boundary}--\r\n".encode()
st, resp = call("PUT", f"/accounts/{ACCT}/workers/scripts/{SCRIPT}", body,
                f"multipart/form-data; boundary={boundary}")
print("upload", st, json.dumps(resp)[:400] if isinstance(resp, dict) else resp)
if st not in (200, 201):
    sys.exit(1)

st, resp = call("POST", f"/accounts/{ACCT}/workers/scripts/{SCRIPT}/subdomain",
                json.dumps({"enabled": True}).encode())
print("enable subdomain", st, json.dumps(resp)[:300] if isinstance(resp, dict) else resp)

st, resp = call("PUT", f"/accounts/{ACCT}/workers/scripts/{SCRIPT}/schedules",
                json.dumps([{"cron": "*/15 * * * *"}]).encode())
print("cron", st, json.dumps(resp)[:300] if isinstance(resp, dict) else resp)
print("URL https://globalwirebrief-api.magiccosmos765.workers.dev/")
