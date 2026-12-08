"""
CloudVault — AWS Serverless Backend (Lambda + API Gateway + DynamoDB + S3)
SET 472 Cloud Computing Team Project: Multi-Cloud with Terraform
Zero external dependencies beyond Python stdlib + boto3 (built into Lambda runtime).
"""

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
import urllib.parse
import uuid
from datetime import datetime, timezone

# Environment configuration (injected by Terraform — no hardcoded secrets)
NOTES_TABLE_NAME = os.environ.get("NOTES_TABLE", "cloudvault-notes")
USERS_TABLE_NAME = os.environ.get("USERS_TABLE", "cloudvault-users")
FILES_BUCKET_NAME = os.environ.get("FILES_BUCKET", "")
APP_SECRET = os.environ.get("APP_SECRET", "")
AWS_REGION = os.environ.get("AWS_REGION", "eu-north-1")
CLOUDFLARE_URL = os.environ.get("CLOUDFLARE_URL", "")

# Lazy AWS clients so unit tests run with zero external dependencies
_dynamodb = None
_s3 = None


def get_dynamodb():
    global _dynamodb
    if _dynamodb is None:
        import boto3
        _dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)
    return _dynamodb


def get_s3():
    global _s3
    if _s3 is None:
        import boto3
        _s3 = boto3.client("s3", region_name=AWS_REGION)
    return _s3


# ---------------------------------------------------------------------------
# Security helpers: PBKDF2-HMAC-SHA256 password hashing & HMAC-SHA256 tokens
# ---------------------------------------------------------------------------

def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return f"{salt}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, expected_hex = stored.split("$", 1)
    except ValueError:
        return False
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return hmac.compare_digest(dk.hex(), expected_hex)


def _get_signing_key() -> bytes:
    secret = APP_SECRET or os.environ.get("APP_SECRET", "dev-only-change-in-terraform")
    return secret.encode("utf-8")


def create_token(username: str, ttl_seconds: int = 86400) -> str:
    payload = {
        "sub": username,
        "iat": int(time.time()),
        "exp": int(time.time()) + ttl_seconds,
    }
    raw = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode()).decode().rstrip("=")
    sig = hmac.new(_get_signing_key(), raw.encode(), hashlib.sha256).hexdigest()
    return f"{raw}.{sig}"


def verify_token(token: str) -> str | None:
    if not token or "." not in token:
        return None
    raw, sig = token.rsplit(".", 1)
    expected = hmac.new(_get_signing_key(), raw.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        return None
    padded = raw + "=" * (-len(raw) % 4)
    try:
        payload = json.loads(base64.urlsafe_b64decode(padded).decode())
    except Exception:
        return None
    if payload.get("exp", 0) < int(time.time()):
        return None
    return payload.get("sub")


def extract_user(event: dict) -> str | None:
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    auth = headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        return verify_token(auth[7:].strip())
    return None


# ---------------------------------------------------------------------------
# Response helpers
# ---------------------------------------------------------------------------

CORS_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Headers": "Content-Type,Authorization",
    "Access-Control-Allow-Methods": "GET,POST,DELETE,OPTIONS",
}


def json_response(status_code: int, body: dict) -> dict:
    return {
        "statusCode": status_code,
        "headers": {**CORS_HEADERS, "Content-Type": "application/json"},
        "body": json.dumps(body),
    }


def html_response(status_code: int, html: str) -> dict:
    return {
        "statusCode": status_code,
        "headers": {**CORS_HEADERS, "Content-Type": "text/html; charset=utf-8"},
        "body": html,
    }


def parse_json_body(event: dict) -> dict:
    body = event.get("body") or "{}"
    if event.get("isBase64Encoded"):
        body = base64.b64decode(body).decode("utf-8")
    try:
        return json.loads(body)
    except json.JSONDecodeError:
        return {}


# ---------------------------------------------------------------------------
# Route handlers
# ---------------------------------------------------------------------------

def handle_health() -> dict:
    return json_response(200, {
        "status": "healthy",
        "project": "CloudVault — Multi-Cloud with Terraform",
        "cloud": "AWS",
        "service": "AWS Lambda + API Gateway (HTTP API)",
        "region": AWS_REGION,
        "encryption_in_transit": "HTTPS (TLS 1.2+)",
        "encryption_at_rest": "DynamoDB SSE + S3 SSE-S3 (AES256)",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })


def handle_benchmark(event: dict) -> dict:
    qs = event.get("queryStringParameters") or {}
    try:
        iterations = min(max(int(qs.get("iterations", 50000)), 1000), 200000)
    except ValueError:
        iterations = 50000

    start = time.perf_counter()
    digest = b"CloudVault-MultiCloud-Terraform-SET472"
    for _ in range(iterations):
        digest = hashlib.sha256(digest).digest()
    elapsed_ms = round((time.perf_counter() - start) * 1000, 2)

    return json_response(200, {
        "status": "success",
        "cloud": "AWS",
        "service": "AWS Lambda",
        "region": AWS_REGION,
        "iterations": iterations,
        "execution_time_ms": elapsed_ms,
        "digest_prefix": digest.hex()[:12],
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })


def handle_register(event: dict) -> dict:
    data = parse_json_body(event)
    username = str(data.get("username", "")).strip().lower()
    password = str(data.get("password", ""))

    if len(username) < 3 or len(password) < 6:
        return json_response(400, {"error": "Username must be >= 3 chars and password >= 6 chars"})

    users_table = get_dynamodb().Table(USERS_TABLE_NAME)
    try:
        users_table.put_item(
            Item={
                "username": username,
                "password_hash": hash_password(password),
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
            ConditionExpression="attribute_not_exists(username)",
        )
    except Exception as exc:
        code = getattr(exc, "response", {}).get("Error", {}).get("Code", "")
        if code == "ConditionalCheckFailedException":
            return json_response(409, {"error": "Username already exists"})
        return json_response(500, {"error": "Database error during registration"})

    token = create_token(username)
    return json_response(201, {"message": "User registered", "username": username, "token": token})


def handle_login(event: dict) -> dict:
    data = parse_json_body(event)
    username = str(data.get("username", "")).strip().lower()
    password = str(data.get("password", ""))

    if not username or not password:
        return json_response(400, {"error": "Username and password are required"})

    users_table = get_dynamodb().Table(USERS_TABLE_NAME)
    res = users_table.get_item(Key={"username": username})
    user = res.get("Item")
    if not user or not verify_password(password, user.get("password_hash", "")):
        return json_response(401, {"error": "Invalid username or password"})

    token = create_token(username)
    return json_response(200, {"message": "Login successful", "username": username, "token": token})


def handle_list_notes(username: str) -> dict:
    from boto3.dynamodb.conditions import Key
    table = get_dynamodb().Table(NOTES_TABLE_NAME)
    res = table.query(KeyConditionExpression=Key("username").eq(username))
    items = sorted(res.get("Items", []), key=lambda x: x.get("created_at", ""), reverse=True)
    return json_response(200, {"username": username, "count": len(items), "notes": items})


def handle_create_note(event: dict, username: str) -> dict:
    data = parse_json_body(event)
    title = str(data.get("title", "")).strip()
    content = str(data.get("content", "")).strip()
    if not title or not content:
        return json_response(400, {"error": "Title and content are required"})

    note = {
        "username": username,
        "note_id": str(uuid.uuid4())[:8],
        "title": title[:120],
        "content": content[:2000],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    table = get_dynamodb().Table(NOTES_TABLE_NAME)
    table.put_item(Item=note)
    return json_response(201, {"message": "Note saved to DynamoDB", "note": note})


def handle_delete_note(username: str, note_id: str) -> dict:
    table = get_dynamodb().Table(NOTES_TABLE_NAME)
    table.delete_item(Key={"username": username, "note_id": note_id})
    return json_response(200, {"message": "Note deleted", "note_id": note_id})


def handle_list_files(username: str) -> dict:
    if not FILES_BUCKET_NAME:
        return json_response(500, {"error": "S3 bucket not configured"})
    prefix = f"{username}/"
    res = get_s3().list_objects_v2(Bucket=FILES_BUCKET_NAME, Prefix=prefix)
    files = [
        {
            "filename": obj["Key"][len(prefix):],
            "size_bytes": obj["Size"],
            "last_modified": obj["LastModified"].isoformat(),
        }
        for obj in res.get("Contents", [])
        if obj["Key"] != prefix
    ]
    return json_response(200, {"bucket": FILES_BUCKET_NAME, "encryption": "AES256 (SSE-S3)", "files": files})


def handle_upload_file(event: dict, username: str) -> dict:
    if not FILES_BUCKET_NAME:
        return json_response(500, {"error": "S3 bucket not configured"})
    data = parse_json_body(event)
    filename = os.path.basename(str(data.get("filename", "")).strip())
    content = str(data.get("content", ""))

    if not filename or not content:
        return json_response(400, {"error": "Filename and content are required"})

    key = f"{username}/{filename}"
    get_s3().put_object(
        Bucket=FILES_BUCKET_NAME,
        Key=key,
        Body=content.encode("utf-8"),
        ContentType="text/plain; charset=utf-8",
        ServerSideEncryption="AES256",
    )
    return json_response(201, {
        "message": "File stored in S3 with AES256 encryption at rest",
        "filename": filename,
        "key": key,
    })


def handle_download_file(username: str, filename: str) -> dict:
    if not FILES_BUCKET_NAME:
        return json_response(500, {"error": "S3 bucket not configured"})
    safe_name = os.path.basename(urllib.parse.unquote(filename))
    key = f"{username}/{safe_name}"
    try:
        obj = get_s3().get_object(Bucket=FILES_BUCKET_NAME, Key=key)
        text = obj["Body"].read().decode("utf-8", errors="replace")
        return json_response(200, {
            "filename": safe_name,
            "content": text,
            "encryption": obj.get("ServerSideEncryption", "AES256"),
        })
    except Exception as exc:
        code = getattr(exc, "response", {}).get("Error", {}).get("Code", "")
        if code in ("NoSuchKey", "404"):
            return json_response(404, {"error": "File not found"})
        return json_response(500, {"error": "S3 read error"})


# ---------------------------------------------------------------------------
# Built-in Web UI (served directly at GET / over HTTPS)
# ---------------------------------------------------------------------------

def render_ui() -> str:
    cf_url_js = json.dumps(CLOUDFLARE_URL)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>CloudVault · Multi-Cloud with Terraform (SET 472)</title>
<style>
  :root {{
    --bg: #0b1020; --surface: #121a2e; --surface2: #192440; --border: #273556;
    --text: #eef3fc; --muted: #93a4c3; --aws: #ff9900; --cf: #f38020;
    --accent: #4f8cff; --ok: #34d399; --err: #f87171;
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: system-ui, -apple-system, Segoe UI, sans-serif; background: var(--bg); color: var(--text); line-height: 1.5; }}
  .wrap {{ max-width: 1080px; margin: 0 auto; padding: 28px 20px 60px; }}
  header {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 16px; border-bottom: 1px solid var(--border); padding-bottom: 18px; margin-bottom: 22px; }}
  .badge {{ display: inline-block; font-size: 11px; letter-spacing: 1.4px; text-transform: uppercase; color: var(--accent); font-weight: 700; }}
  h1 {{ margin: 4px 0 2px; font-size: clamp(22px, 3.5vw, 32px); }}
  .sub {{ color: var(--muted); font-size: 14px; margin: 0; }}
  .pills {{ display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; }}
  .pill {{ background: var(--surface2); border: 1px solid var(--border); padding: 4px 10px; border-radius: 999px; font-size: 12px; color: var(--muted); }}
  .pill b {{ color: var(--ok); }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 16px; margin-top: 16px; }}
  .card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 20px; }}
  .card h2 {{ margin: 0 0 12px; font-size: 17px; display: flex; justify-content: space-between; align-items: center; }}
  input, textarea {{ width: 100%; background: var(--bg); color: var(--text); border: 1px solid var(--border); border-radius: 8px; padding: 10px 12px; font: inherit; margin-bottom: 10px; }}
  input:focus, textarea:focus {{ outline: none; border-color: var(--accent); }}
  button {{ background: var(--accent); color: #fff; border: 0; border-radius: 8px; padding: 9px 15px; font: inherit; font-weight: 600; cursor: pointer; }}
  button.sec {{ background: var(--surface2); border: 1px solid var(--border); color: var(--text); }}
  button.danger {{ background: #3b1c26; border: 1px solid #7f2a3e; color: #fca5a5; padding: 5px 10px; font-size: 12px; }}
  .row {{ display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }}
  .item {{ background: var(--bg); border: 1px solid var(--border); border-radius: 10px; padding: 12px; margin-top: 10px; }}
  .item-head {{ display: flex; justify-content: space-between; align-items: center; gap: 8px; }}
  .meta {{ font-size: 12px; color: var(--muted); }}
  .msg {{ font-size: 13px; margin-top: 8px; min-height: 20px; }}
  .msg.ok {{ color: var(--ok); }} .msg.err {{ color: var(--err); }}
  .hidden {{ display: none; }}
  pre {{ background: var(--bg); border: 1px solid var(--border); border-radius: 8px; padding: 10px; overflow: auto; font-size: 12px; color: #cbd5e1; }}
  footer {{ margin-top: 32px; border-top: 1px solid var(--border); padding-top: 14px; font-size: 12px; color: var(--muted); display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px; }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <div class="badge">SET 472 Cloud Computing · Multi-Cloud with Terraform</div>
      <h1>CloudVault</h1>
      <p class="sub">Secure Serverless Notes &amp; Encrypted S3 File Vault · AWS + Cloudflare</p>
      <div class="pills">
        <span class="pill"><b>●</b> HTTPS (TLS)</span>
        <span class="pill">AWS Lambda + API Gateway</span>
        <span class="pill">DynamoDB + S3 (AES256)</span>
        <span class="pill">CloudWatch + SNS Alert</span>
        <span class="pill">Cloudflare Workers + KV</span>
      </div>
    </div>
    <div id="userBar" class="row hidden">
      <span class="pill">Signed in as <b id="who"></b></span>
      <button class="sec" onclick="logout()">Logout</button>
    </div>
  </header>

  <div id="authCard" class="card" style="max-width:460px;margin:0 auto 20px;">
    <h2>Sign In / Register <span class="meta">PBKDF2 + Signed Token</span></h2>
    <input id="u" placeholder="Username (min 3 chars)" autocomplete="username">
    <input id="p" type="password" placeholder="Password (min 6 chars)" autocomplete="current-password">
    <div class="row">
      <button onclick="auth('login')">Sign In</button>
      <button class="sec" onclick="auth('register')">Create Account</button>
    </div>
    <div id="authMsg" class="msg"></div>
  </div>

  <div id="appArea" class="grid hidden">
    <section class="card">
      <h2>Cloud Notes <span class="meta">Amazon DynamoDB</span></h2>
      <input id="noteTitle" placeholder="Note title">
      <textarea id="noteContent" rows="3" placeholder="Write a note stored encrypted in DynamoDB..."></textarea>
      <button onclick="saveNote()">Save Note</button>
      <div id="noteMsg" class="msg"></div>
      <div id="notesList"></div>
    </section>

    <section class="card">
      <h2>Encrypted File Vault <span class="meta">Amazon S3 (SSE-S3)</span></h2>
      <input id="fileName" placeholder="Filename (e.g. report.txt)">
      <textarea id="fileContent" rows="3" placeholder="File text content to store encrypted in S3..."></textarea>
      <button onclick="uploadFile()">Upload to S3</button>
      <div id="fileMsg" class="msg"></div>
      <div id="filesList"></div>
    </section>
  </div>

  <section class="card" style="margin-top:16px;">
    <h2>Live Multi-Cloud Benchmark <span class="meta">50,000 SHA-256 iterations</span></h2>
    <div class="row">
      <button onclick="runBench('aws')">Run on AWS Lambda</button>
      <button class="sec" onclick="runBench('cf')">Run on Cloudflare Worker</button>
      <input id="cfInput" placeholder="Cloudflare Worker URL (https://...workers.dev)" style="margin:0;flex:1;min-width:220px;">
    </div>
    <pre id="benchOut">Click a button to test live latency across AWS Lambda and Cloudflare Workers...</pre>
  </section>

  <footer>
    <span>Team: Abdallah Reda · Fathy Ahmed · Mohamed Mohsen · Ahmed Ragab</span>
    <span>Provisioned with Terraform · Dr. Cherry Aly · SET 472</span>
  </footer>
</div>

<script>
const BASE = window.location.pathname.replace(/\\/$/, '');
const DEFAULT_CF = {cf_url_js};
document.getElementById('cfInput').value = localStorage.getItem('cv_cf') || DEFAULT_CF || '';
document.getElementById('cfInput').addEventListener('change', e => localStorage.setItem('cv_cf', e.target.value.trim()));

function token() {{ return localStorage.getItem('cv_token') || ''; }}
function setMsg(id, txt, ok) {{ const el = document.getElementById(id); el.textContent = txt; el.className = 'msg ' + (ok ? 'ok' : 'err'); }}

async function api(path, opts = {{}}) {{
  const headers = {{ 'Content-Type': 'application/json', ...(opts.headers || {{}}) }};
  if (token()) headers['Authorization'] = 'Bearer ' + token();
  const res = await fetch(BASE + path, {{ ...opts, headers }});
  const data = await res.json().catch(() => ({{}}));
  if (!res.ok) throw new Error(data.error || ('HTTP ' + res.status));
  return data;
}}

async function auth(mode) {{
  try {{
    const username = document.getElementById('u').value.trim();
    const password = document.getElementById('p').value;
    const data = await api('/api/' + mode, {{ method: 'POST', body: JSON.stringify({{ username, password }}) }});
    localStorage.setItem('cv_token', data.token);
    localStorage.setItem('cv_user', data.username);
    setMsg('authMsg', data.message, true);
    enterApp();
  }} catch (e) {{ setMsg('authMsg', e.message, false); }}
}}

function logout() {{
  localStorage.removeItem('cv_token'); localStorage.removeItem('cv_user');
  document.getElementById('authCard').classList.remove('hidden');
  document.getElementById('appArea').classList.add('hidden');
  document.getElementById('userBar').classList.add('hidden');
}}

function enterApp() {{
  document.getElementById('who').textContent = localStorage.getItem('cv_user') || '';
  document.getElementById('authCard').classList.add('hidden');
  document.getElementById('appArea').classList.remove('hidden');
  document.getElementById('userBar').classList.remove('hidden');
  loadNotes(); loadFiles();
}}

async function loadNotes() {{
  try {{
    const data = await api('/api/notes');
    document.getElementById('notesList').innerHTML = data.notes.map(n => `
      <div class="item">
        <div class="item-head"><strong>${{esc(n.title)}}</strong>
        <button class="danger" onclick="delNote('${{n.note_id}}')">Delete</button></div>
        <div style="margin-top:6px;">${{esc(n.content)}}</div>
        <div class="meta" style="margin-top:4px;">${{n.created_at}}</div>
      </div>`).join('') || '<p class="meta">No notes yet.</p>';
  }} catch (e) {{ setMsg('noteMsg', e.message, false); }}
}}

async function saveNote() {{
  try {{
    const title = document.getElementById('noteTitle').value.trim();
    const content = document.getElementById('noteContent').value.trim();
    await api('/api/notes', {{ method: 'POST', body: JSON.stringify({{ title, content }}) }});
    document.getElementById('noteTitle').value = ''; document.getElementById('noteContent').value = '';
    setMsg('noteMsg', 'Saved to DynamoDB', true); loadNotes();
  }} catch (e) {{ setMsg('noteMsg', e.message, false); }}
}}

async function delNote(id) {{
  await api('/api/notes/' + id, {{ method: 'DELETE' }});
  loadNotes();
}}

async function loadFiles() {{
  try {{
    const data = await api('/api/files');
    document.getElementById('filesList').innerHTML = data.files.map(f => `
      <div class="item">
        <div class="item-head"><strong>${{esc(f.filename)}}</strong>
        <button class="sec" style="padding:5px 10px;font-size:12px;" onclick="viewFile('${{encodeURIComponent(f.filename)}}')">View</button></div>
        <div class="meta">${{f.size_bytes}} bytes · AES256 · ${{f.last_modified}}</div>
      </div>`).join('') || '<p class="meta">No files uploaded yet.</p>';
  }} catch (e) {{ setMsg('fileMsg', e.message, false); }}
}}

async function uploadFile() {{
  try {{
    const filename = document.getElementById('fileName').value.trim();
    const content = document.getElementById('fileContent').value;
    await api('/api/files', {{ method: 'POST', body: JSON.stringify({{ filename, content }}) }});
    document.getElementById('fileName').value = ''; document.getElementById('fileContent').value = '';
    setMsg('fileMsg', 'Uploaded to S3 (AES256)', true); loadFiles();
  }} catch (e) {{ setMsg('fileMsg', e.message, false); }}
}}

async function viewFile(name) {{
  try {{
    const data = await api('/api/files/' + name);
    alert(data.filename + ' (' + data.encryption + ')\\n\\n' + data.content);
  }} catch (e) {{ setMsg('fileMsg', e.message, false); }}
}}

async function runBench(target) {{
  const out = document.getElementById('benchOut');
  const t0 = performance.now();
  try {{
    let url = BASE + '/api/benchmark';
    if (target === 'cf') {{
      const cf = document.getElementById('cfInput').value.trim().replace(/\\/$/, '');
      if (!cf) {{ out.textContent = 'Enter your Cloudflare Worker URL first.'; return; }}
      url = cf + '/api/benchmark';
    }}
    const res = await fetch(url);
    const data = await res.json();
    data.round_trip_ms = Number((performance.now() - t0).toFixed(2));
    out.textContent = JSON.stringify(data, null, 2);
  }} catch (e) {{ out.textContent = 'Error: ' + e.message; }}
}}

function esc(s) {{ return String(s).replace(/[&<>"]/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}}[c])); }}
if (token()) enterApp();
</script>
</body>
</html>"""


# ---------------------------------------------------------------------------
# Main AWS Lambda entrypoint (API Gateway HTTP API v2.0)
# ---------------------------------------------------------------------------

def lambda_handler(event, context):
    req_ctx = event.get("requestContext") or {}
    http = req_ctx.get("http") or {}
    method = http.get("method", event.get("httpMethod", "GET")).upper()
    path = event.get("rawPath", event.get("path", "/"))

    # Strip stage prefix if present (e.g. /prod/health -> /health)
    stage = req_ctx.get("stage")
    if stage and stage != "$default" and path.startswith(f"/{stage}"):
        path = path[len(stage) + 1:] or "/"

    if method == "OPTIONS":
        return {"statusCode": 204, "headers": CORS_HEADERS, "body": ""}

    # Public routes
    if method == "GET" and path in ("/", ""):
        return html_response(200, render_ui())
    if method == "GET" and path == "/health":
        return handle_health()
    if method == "GET" and path == "/api/benchmark":
        return handle_benchmark(event)
    if method == "POST" and path == "/api/register":
        return handle_register(event)
    if method == "POST" and path == "/api/login":
        return handle_login(event)

    # Protected routes
    username = extract_user(event)
    if not username:
        return json_response(401, {"error": "Authentication required (Bearer token missing or expired)"})

    if method == "GET" and path == "/api/notes":
        return handle_list_notes(username)
    if method == "POST" and path == "/api/notes":
        return handle_create_note(event, username)
    if method == "DELETE" and path.startswith("/api/notes/"):
        return handle_delete_note(username, path[len("/api/notes/"):])

    if method == "GET" and path == "/api/files":
        return handle_list_files(username)
    if method == "POST" and path == "/api/files":
        return handle_upload_file(event, username)
    if method == "GET" and path.startswith("/api/files/"):
        return handle_download_file(username, path[len("/api/files/"):])

    return json_response(404, {"error": f"Route not found: {method} {path}"})
