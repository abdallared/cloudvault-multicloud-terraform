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
    cf_url_js = json.dumps(CLOUDFLARE_URL or "https://cloudvault-edge.abdreda4444.workers.dev")
    return f"""<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="CloudVault encrypted serverless workspace on AWS Lambda, DynamoDB, and S3 provisioned with Terraform.">
<meta name="theme-color" content="#ffffff" id="themeMeta">
<title>CloudVault: Encrypted Serverless Workspace</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
/* Hallmark · v2.0.0 · shape: app screen · genre: modern-minimal · posture: restrained · theme: paper-graphite (custom) · nav: edge-aligned · footer: rule · hero: masthead · signature: encrypted dynamodb and s3 vault */
/* critique: operate-mode authenticated cloud workspace; bespoke paper-graphite palette, strict 4px grid, native dialog inspector, zero nested cards */

:root {{
  color-scheme: light;
  --font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  --font-mono: 'JetBrains Mono', ui-monospace, 'SFMono-Regular', Consolas, monospace;

  --bg: #fafbfd;
  --surface: #ffffff;
  --surface-subtle: #f2f4f8;
  --border: #e1e5ee;
  --border-strong: #c5cddb;

  --ink: #101622;
  --ink-secondary: #323c4e;
  --ink-muted: #586376;
  --on-accent: #ffffff;

  --accent: #1a44b8;
  --accent-hover: #143694;

  --aws: #9a4406;
  --aws-soft: #fdf6ec;
  --aws-border: #f3d4a0;

  --ok: #06694b;
  --ok-soft: #eafaf4;
  --ok-border: #a3e6cf;

  --err: #a81818;
  --err-soft: #fdf2f2;
  --err-border: #f5c2c2;

  --selection-bg: #d8e4fc;
  --selection-ink: #142e75;
  --backdrop: rgba(18, 22, 31, 0.48);
  --shadow-sm: 0 1px 2px rgba(18, 22, 31, 0.04);
  --shadow-lg: 0 20px 44px rgba(18, 22, 31, 0.18);
}}

[data-theme="dark"] {{
  color-scheme: dark;
  --bg: #0c1017;
  --surface: #121824;
  --surface-subtle: #182030;
  --border: #243044;
  --border-strong: #344560;

  --ink: #eef2f7;
  --ink-secondary: #c5cfde;
  --ink-muted: #8e9cb2;
  --on-accent: #ffffff;

  --accent: #1e4fd6;
  --accent-hover: #295ee8;

  --aws: #f4b740;
  --aws-soft: #231a0a;
  --aws-border: #61430e;

  --ok: #38d39f;
  --ok-soft: #0a251d;
  --ok-border: #15523d;

  --err: #f87272;
  --err-soft: #2b1215;
  --err-border: #7d1e1e;

  --selection-bg: #1d3c8c;
  --selection-ink: #eef4ff;
  --backdrop: rgba(4, 8, 16, 0.72);
  --shadow-sm: 0 2px 6px rgba(0, 0, 0, 0.28);
  --shadow-lg: 0 20px 48px rgba(0, 0, 0, 0.55);
}}

*, *::before, *::after {{ box-sizing: border-box; }}

html, body {{
  margin: 0;
  padding: 0;
  overflow-x: clip;
  background: var(--bg);
  color: var(--ink);
  font-family: var(--font-sans);
  font-size: 16px;
  line-height: 1.55;
  font-synthesis: none;
  -webkit-font-smoothing: antialiased;
  caret-color: var(--accent);
}}

h1, h2, h3 {{ overflow-wrap: break-word; min-width: 0; text-wrap: balance; }}
::selection {{ background: var(--selection-bg); color: var(--selection-ink); }}
:focus-visible {{ outline: 2px solid var(--accent); outline-offset: 2px; }}

.topbar {{
  background: var(--surface);
  border-bottom: 1px solid var(--border);
}}

.topbar-inner {{
  width: 100%;
  max-width: 1760px;
  margin: 0 auto;
  padding: 12px 36px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}}

.brand {{
  display: inline-flex;
  align-items: center;
  gap: 12px;
  font-weight: 600;
  font-size: 0.9375rem;
  color: var(--ink);
  text-decoration: none;
}}

.brand-mark {{
  width: 28px;
  height: 28px;
  border-radius: 6px;
  background: var(--ink);
  color: var(--surface);
  display: inline-flex;
  align-items: center;
  justify-content: center;
}}

.top-actions {{
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}}

.nav-link {{
  color: var(--ink-secondary);
  text-decoration: none;
  font-size: 0.8125rem;
  font-weight: 500;
  padding: 8px 12px;
  border-radius: 6px;
  transition: background-color 150ms ease, color 150ms ease;
}}
.nav-link:hover {{ background: var(--surface-subtle); color: var(--ink); }}

.container {{
  width: 100%;
  max-width: 1760px;
  margin: 0 auto;
  padding: 0 36px 64px;
}}

.masthead {{
  padding: 32px 0 24px;
  border-bottom: 1px solid var(--border);
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: flex-end;
  gap: 16px;
}}

.masthead h1 {{
  margin: 0 0 8px;
  font-size: 1.75rem;
  font-weight: 600;
  letter-spacing: -0.025em;
  line-height: 1.2;
}}

.masthead p {{
  margin: 0;
  font-size: 0.9375rem;
  color: var(--ink-secondary);
  max-width: 65ch;
}}

.badge {{
  display: inline-flex;
  align-items: center;
  padding: 4px 8px;
  border-radius: 6px;
  font-size: 0.75rem;
  font-weight: 500;
  border: 1px solid transparent;
  font-variant-numeric: tabular-nums;
}}
.badge-aws {{ background: var(--aws-soft); color: var(--aws); border-color: var(--aws-border); }}
.badge-ok {{ background: var(--ok-soft); color: var(--ok); border-color: var(--ok-border); }}

.btn {{
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 8px 16px;
  border-radius: 8px;
  font-family: var(--font-sans);
  font-size: 0.8125rem;
  font-weight: 500;
  cursor: pointer;
  border: 1px solid transparent;
  text-decoration: none;
  touch-action: manipulation;
  transition: background-color 150ms ease, border-color 150ms ease, color 150ms ease, transform 120ms ease;
}}
.btn:active:not(:disabled) {{ transform: translateY(1px); }}
.btn:disabled {{ opacity: 0.55; cursor: not-allowed; }}

.btn-primary {{ background: var(--accent); color: var(--on-accent); }}
.btn-primary:hover:not(:disabled) {{ background: var(--accent-hover); }}

.btn-secondary {{ background: transparent; color: var(--ink); border-color: var(--border-strong); }}
.btn-secondary:hover:not(:disabled) {{ background: var(--surface-subtle); }}

.btn-danger {{ background: var(--err-soft); color: var(--err); border-color: var(--err-border); padding: 4px 12px; font-size: 0.75rem; }}

.btn-sm {{ padding: 4px 12px; font-size: 0.75rem; }}

.unauth-grid {{
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1.35fr);
  gap: 24px;
  margin-top: 28px;
  align-items: start;
}}

.auth-panel {{
  background: var(--surface);
  color: var(--ink);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 24px;
}}

.auth-panel h2 {{
  margin: 0 0 8px;
  font-size: 1.125rem;
  font-weight: 600;
}}

.auth-sub {{
  margin: 0 0 20px;
  font-size: 0.8125rem;
  color: var(--ink-muted);
}}

.field {{ margin-bottom: 16px; }}

label {{
  display: block;
  font-size: 0.8125rem;
  font-weight: 500;
  color: var(--ink-secondary);
  margin-bottom: 4px;
}}

input, textarea {{
  width: 100%;
  padding: 8px 12px;
  background: var(--bg);
  color: var(--ink);
  border: 1px solid var(--border-strong);
  border-radius: 8px;
  font-family: var(--font-sans);
  font-size: 0.875rem;
  transition: border-color 150ms ease;
}}
input.mono, textarea.mono {{ font-family: var(--font-mono); font-size: 0.8125rem; }}
input:focus, textarea:focus {{ outline: none; border-color: var(--accent); }}

.row {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }}

.status-msg {{
  font-size: 0.8125rem;
  margin-top: 12px;
  min-height: 20px;
}}
.status-msg.ok {{ color: var(--ok); }}
.status-msg.err {{ color: var(--err); }}

.workbench {{
  margin-top: 28px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px;
  box-shadow: var(--shadow-sm);
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
}}

.pane {{
  padding: 24px;
  min-width: 0;
}}
.pane + .pane {{ border-left: 1px solid var(--border); }}

.pane-head {{
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  margin-bottom: 16px;
}}

.pane-head h2 {{
  margin: 0;
  font-size: 1.0625rem;
  font-weight: 600;
}}

.ledger {{
  margin-top: 20px;
  border-top: 1px solid var(--border);
}}

.ledger-item {{
  padding: 12px 0;
  border-bottom: 1px solid var(--border);
}}
.ledger-item:last-child {{ border-bottom: none; }}

.ledger-top {{
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
}}

.ledger-title {{
  font-weight: 600;
  font-size: 0.875rem;
  color: var(--ink);
  overflow-wrap: break-word;
  min-width: 0;
}}

.ledger-body {{
  margin-top: 4px;
  font-size: 0.875rem;
  color: var(--ink-secondary);
  white-space: pre-wrap;
  overflow-wrap: break-word;
}}

.ledger-meta {{
  margin-top: 4px;
  font-size: 0.75rem;
  color: var(--ink-muted);
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
}}

.empty-state {{
  padding: 20px 0 8px;
  font-size: 0.8125rem;
  color: var(--ink-muted);
}}

.bench-panel {{
  background: var(--surface);
  color: var(--ink);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 24px;
}}
.bench-spaced {{ margin-top: 28px; }}

.bench-head {{
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: baseline;
  gap: 12px;
  margin-bottom: 16px;
}}
.bench-head h2 {{ margin: 0; font-size: 1.0625rem; font-weight: 600; }}

pre.console {{
  margin: 16px 0 0;
  padding: 12px 16px;
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: 8px;
  font-family: var(--font-mono);
  font-size: 0.75rem;
  color: var(--ink-secondary);
  white-space: pre-wrap;
  overflow-wrap: break-word;
  overflow-y: auto;
}}

dialog {{
  width: min(560px, calc(100% - 32px));
  background: var(--surface);
  color: var(--ink);
  border: none;
  border-radius: 12px;
  padding: 0;
  box-shadow: var(--shadow-lg);
  overscroll-behavior: contain;
}}
dialog::backdrop {{ background: var(--backdrop); }}

.dialog-head {{
  padding: 16px 20px;
  border-bottom: 1px solid var(--border);
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}}
.dialog-head h3 {{ margin: 0; font-size: 0.9375rem; font-family: var(--font-mono); }}
.dialog-body {{ padding: 20px; }}

.hidden {{ display: none !important; }}

footer {{
  margin-top: 48px;
  padding-top: 20px;
  border-top: 1px solid var(--border);
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 12px;
  font-size: 0.8125rem;
  color: var(--ink-muted);
}}

@media (max-width: 960px) {{
  .topbar-inner, .container {{ padding-left: 20px; padding-right: 20px; }}
  .unauth-grid {{ grid-template-columns: minmax(0, 1fr); }}
  .workbench {{ grid-template-columns: minmax(0, 1fr); }}
  .pane + .pane {{ border-left: none; border-top: 1px solid var(--border); }}
}}

@media (prefers-reduced-motion: reduce) {{
  *, *::before, *::after {{ transition-duration: 0.01ms !important; }}
}}
</style>
</head>
<body>
<nav class="topbar" aria-label="Workspace navigation">
  <div class="topbar-inner">
    <a class="brand" href="/" translate="no">
      <span class="brand-mark" aria-hidden="true">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M12 2L3 7v10l9 5 9-5V7l-9-5z"/><path d="M12 22V12"/><path d="M21 7l-9 5-9-5"/>
        </svg>
      </span>
      CloudVault Workspace
    </a>
    <div class="top-actions">
      <a class="nav-link" href="https://abdallared.github.io/cloudvault-multicloud-terraform/dashboard.html" target="_blank" rel="noopener">Control Plane</a>
      <a class="nav-link" href="https://cloudvault-edge.abdreda4444.workers.dev" target="_blank" rel="noopener">Cloudflare Edge</a>
      <span id="userBar" class="row hidden">
        <span class="badge badge-ok">User: <strong id="who" style="margin-left:4px;" translate="no"></strong></span>
        <button type="button" class="btn btn-secondary btn-sm" id="logoutBtn">Sign Out</button>
      </span>
      <button type="button" class="btn btn-secondary btn-sm" id="themeBtn" aria-label="Toggle color theme">Dark theme</button>
    </div>
  </div>
</nav>

<main class="container">
  <header class="masthead">
    <div>
      <h1>Encrypted Serverless Notes &amp; S3 File Vault</h1>
      <p>Running on AWS Lambda &amp; API Gateway (eu-north-1) with DynamoDB Server-Side Encryption, private AES-256 S3 object storage, and ARN-scoped least-privilege IAM.</p>
    </div>
    <div class="row">
      <span class="badge badge-aws" translate="no">AWS Lambda Python 3.12</span>
      <span class="badge badge-ok" translate="no">Encrypted via TLS 1.2+</span>
    </div>
  </header>

  <div id="topGrid" class="unauth-grid">
    <section id="authCard" class="auth-panel" aria-labelledby="authHeading">
      <h2 id="authHeading">Workspace Authentication</h2>
      <p class="auth-sub">Credentials use 120,000-round PBKDF2-HMAC-SHA256 salted hashing and signed session tokens.</p>
      <form id="authForm">
        <div class="field">
          <label for="u">Username</label>
          <input id="u" name="username" autocomplete="username" spellcheck="false" required minlength="3" placeholder="e.g. abdallah…">
        </div>
        <div class="field">
          <label for="p">Password</label>
          <input id="p" name="password" type="password" autocomplete="current-password" required minlength="6" placeholder="Minimum 6 characters…">
        </div>
        <div class="row">
          <button type="submit" class="btn btn-primary" id="loginBtn">Sign In</button>
          <button type="button" class="btn btn-secondary" id="regBtn">Create Account</button>
        </div>
        <div id="authMsg" class="status-msg" aria-live="polite"></div>
      </form>
    </section>

    <section id="benchSection" class="bench-panel" aria-labelledby="benchHeading">
      <div class="bench-head">
        <h2 id="benchHeading">Cross-Cloud SHA-256 Compute Benchmark</h2>
        <span style="font-size:0.8125rem;color:var(--ink-muted);">Compare AWS Lambda microVM execution against Cloudflare Edge Workers</span>
      </div>
      <div class="row">
        <button type="button" class="btn btn-primary" id="benchAwsBtn">Run on AWS Lambda</button>
        <button type="button" class="btn btn-secondary" id="benchCfBtn">Run on Cloudflare Edge</button>
        <label for="cfInput" class="hidden">Cloudflare Worker URL</label>
        <input id="cfInput" class="mono" type="url" spellcheck="false" autocomplete="off" placeholder="https://…workers.dev" style="flex:1;min-width:240px;">
      </div>
      <pre id="benchOut" class="console" style="min-height:148px;" aria-live="polite">Select a provider above to measure live HTTPS compute &amp; round-trip latency.</pre>
    </section>
  </div>

  <div id="appArea" class="workbench hidden">
    <section class="pane" aria-labelledby="notesHeading">
      <div class="pane-head">
        <h2 id="notesHeading">Cloud Notes</h2>
        <span class="badge badge-ok" translate="no">DynamoDB SSE</span>
      </div>
      <form id="noteForm">
        <div class="field">
          <label for="noteTitle">Note title</label>
          <input id="noteTitle" name="title" autocomplete="off" required placeholder="Deployment checklist…">
        </div>
        <div class="field">
          <label for="noteContent">Content</label>
          <textarea id="noteContent" name="content" rows="3" required placeholder="Write note content persisted in DynamoDB…"></textarea>
        </div>
        <button type="submit" class="btn btn-primary" id="saveNoteBtn">Save Note</button>
        <div id="noteMsg" class="status-msg" aria-live="polite"></div>
      </form>
      <div id="notesList" class="ledger"></div>
    </section>

    <section class="pane" aria-labelledby="filesHeading">
      <div class="pane-head">
        <h2 id="filesHeading">Encrypted File Vault</h2>
        <span class="badge badge-ok" translate="no">S3 AES-256</span>
      </div>
      <form id="fileForm">
        <div class="field">
          <label for="fileName">File name</label>
          <input id="fileName" class="mono" name="filename" autocomplete="off" spellcheck="false" required placeholder="config-notes.txt…">
        </div>
        <div class="field">
          <label for="fileContent">File body</label>
          <textarea id="fileContent" class="mono" name="filecontent" rows="3" required placeholder="Plaintext encrypted at rest with S3 SSE-S3…"></textarea>
        </div>
        <button type="submit" class="btn btn-primary" id="uploadBtn">Upload Encrypted File</button>
        <div id="fileMsg" class="status-msg" aria-live="polite"></div>
      </form>
      <div id="filesList" class="ledger"></div>
    </section>
  </div>

  <footer>
    <span>Team: Abdallah Reda, Fathy Ahmed, Mohamed Mohsen, Ahmed Ragab</span>
    <span>SET 472 Cloud Computing, supervised by Dr. Cherry Aly</span>
  </footer>
</main>

<dialog id="fileDialog" aria-labelledby="dlgTitle">
  <div class="dialog-head">
    <div>
      <h3 id="dlgTitle">file.txt</h3>
      <span class="badge badge-ok" id="dlgEnc" style="margin-top:4px;">Encryption: AES-256</span>
    </div>
    <button type="button" class="btn btn-secondary btn-sm" id="dlgClose">Close</button>
  </div>
  <div class="dialog-body">
    <pre class="console" id="dlgContent" style="margin:0;max-height:320px;"></pre>
  </div>
</dialog>

<script>
const BASE = window.location.pathname.replace(/\\/$/, '');
const DEFAULT_CF = {cf_url_js};

(function initTheme() {{
  const html = document.documentElement;
  const btn = document.getElementById('themeBtn');
  const meta = document.getElementById('themeMeta');
  function apply(t) {{
    html.dataset.theme = t;
    localStorage.setItem('cv_mode_v2', t);
    btn.textContent = t === 'dark' ? 'White theme' : 'Dark theme';
    meta.setAttribute('content', t === 'dark' ? '#0c1017' : '#ffffff');
  }}
  apply(localStorage.getItem('cv_mode_v2') || 'light');
  btn.addEventListener('click', () => apply(html.dataset.theme === 'dark' ? 'light' : 'dark'));
}})();

const cfInput = document.getElementById('cfInput');
cfInput.value = localStorage.getItem('cv_cf') || DEFAULT_CF || '';
cfInput.addEventListener('change', e => localStorage.setItem('cv_cf', e.target.value.trim()));

function token() {{ return localStorage.getItem('cv_token') || ''; }}
function setMsg(id, txt, ok) {{
  const el = document.getElementById(id);
  el.textContent = txt;
  el.className = 'status-msg ' + (ok ? 'ok' : 'err');
}}
function esc(s) {{ return String(s).replace(/[&<>"]/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}}[c])); }}
function fmtDate(iso) {{
  if (!iso) return '';
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? iso : new Intl.DateTimeFormat('en-GB', {{ dateStyle: 'medium', timeStyle: 'short' }}).format(d);
}}

async function api(path, opts = {{}}) {{
  const headers = {{ 'Content-Type': 'application/json', ...(opts.headers || {{}}) }};
  if (token()) headers['Authorization'] = 'Bearer ' + token();
  const res = await fetch(BASE + path, {{ ...opts, headers }});
  const data = await res.json().catch(() => ({{}}));
  if (!res.ok) throw new Error(data.error || ('HTTP ' + res.status));
  return data;
}}

async function submitAuth(mode) {{
  const btn = document.getElementById(mode === 'login' ? 'loginBtn' : 'regBtn');
  const orig = btn.textContent;
  btn.disabled = true;
  btn.textContent = mode === 'login' ? 'Signing in…' : 'Creating account…';
  try {{
    const username = document.getElementById('u').value.trim();
    const password = document.getElementById('p').value;
    const data = await api('/api/' + mode, {{ method: 'POST', body: JSON.stringify({{ username, password }}) }});
    localStorage.setItem('cv_token', data.token);
    localStorage.setItem('cv_user', data.username);
    setMsg('authMsg', data.message, true);
    enterApp();
  }} catch (e) {{
    setMsg('authMsg', e.message, false);
  }} finally {{
    btn.disabled = false;
    btn.textContent = orig;
  }}
}}

document.getElementById('authForm').addEventListener('submit', e => {{ e.preventDefault(); submitAuth('login'); }});
document.getElementById('regBtn').addEventListener('click', () => submitAuth('register'));

document.getElementById('logoutBtn').addEventListener('click', () => {{
  localStorage.removeItem('cv_token');
  localStorage.removeItem('cv_user');
  document.getElementById('authCard').classList.remove('hidden');
  document.getElementById('topGrid').style.gridTemplateColumns = '';
  document.getElementById('appArea').classList.add('hidden');
  document.getElementById('userBar').classList.add('hidden');
}});

function enterApp() {{
  document.getElementById('who').textContent = localStorage.getItem('cv_user') || '';
  document.getElementById('authCard').classList.add('hidden');
  document.getElementById('topGrid').style.gridTemplateColumns = 'minmax(0, 1fr)';
  document.getElementById('appArea').classList.remove('hidden');
  document.getElementById('userBar').classList.remove('hidden');
  loadNotes();
  loadFiles();
}}

async function loadNotes() {{
  try {{
    const data = await api('/api/notes');
    const box = document.getElementById('notesList');
    if (!data.notes.length) {{
      box.innerHTML = '<div class="empty-state">No notes saved yet. Add your first note above to store it in DynamoDB.</div>';
      return;
    }}
    box.innerHTML = data.notes.map(n => `
      <div class="ledger-item">
        <div class="ledger-top">
          <span class="ledger-title">${{esc(n.title)}}</span>
          <button type="button" class="btn btn-danger" data-del="${{esc(n.note_id)}}">Delete</button>
        </div>
        <div class="ledger-body">${{esc(n.content)}}</div>
        <div class="ledger-meta">ID ${{esc(n.note_id)}}, ${{esc(fmtDate(n.created_at))}}</div>
      </div>`).join('');

    box.querySelectorAll('button[data-del]').forEach(btn => {{
      btn.addEventListener('click', async () => {{
        if (btn.dataset.armed !== '1') {{
          btn.dataset.armed = '1';
          btn.textContent = 'Confirm delete?';
          setTimeout(() => {{ if (btn.isConnected) {{ btn.dataset.armed = '0'; btn.textContent = 'Delete'; }} }}, 3000);
          return;
        }}
        btn.disabled = true;
        btn.textContent = 'Deleting…';
        await api('/api/notes/' + btn.dataset.del, {{ method: 'DELETE' }});
        loadNotes();
      }});
    }});
  }} catch (e) {{ setMsg('noteMsg', e.message, false); }}
}}

document.getElementById('noteForm').addEventListener('submit', async e => {{
  e.preventDefault();
  const btn = document.getElementById('saveNoteBtn');
  btn.disabled = true;
  btn.textContent = 'Saving…';
  try {{
    const title = document.getElementById('noteTitle').value.trim();
    const content = document.getElementById('noteContent').value.trim();
    await api('/api/notes', {{ method: 'POST', body: JSON.stringify({{ title, content }}) }});
    document.getElementById('noteTitle').value = '';
    document.getElementById('noteContent').value = '';
    setMsg('noteMsg', 'Saved to encrypted DynamoDB table.', true);
    loadNotes();
  }} catch (err) {{
    setMsg('noteMsg', err.message, false);
  }} finally {{
    btn.disabled = false;
    btn.textContent = 'Save Note';
  }}
}});

async function loadFiles() {{
  try {{
    const data = await api('/api/files');
    const box = document.getElementById('filesList');
    if (!data.files.length) {{
      box.innerHTML = '<div class="empty-state">Vault is empty. Upload a text file above to encrypt it with S3 SSE-S3 (AES-256).</div>';
      return;
    }}
    box.innerHTML = data.files.map(f => `
      <div class="ledger-item">
        <div class="ledger-top">
          <span class="ledger-title" style="font-family:var(--font-mono);">${{esc(f.filename)}}</span>
          <button type="button" class="btn btn-secondary btn-sm" data-view="${{encodeURIComponent(f.filename)}}">Inspect</button>
        </div>
        <div class="ledger-meta">${{f.size_bytes}} B, SSE-S3 AES-256, ${{esc(fmtDate(f.last_modified))}}</div>
      </div>`).join('');

    box.querySelectorAll('button[data-view]').forEach(btn => {{
      btn.addEventListener('click', async () => {{
        const orig = btn.textContent;
        btn.disabled = true;
        btn.textContent = 'Reading…';
        try {{
          const file = await api('/api/files/' + btn.dataset.view);
          document.getElementById('dlgTitle').textContent = file.filename;
          document.getElementById('dlgEnc').textContent = 'Server-Side Encryption: ' + file.encryption;
          document.getElementById('dlgContent').textContent = file.content;
          document.getElementById('fileDialog').showModal();
        }} catch (err) {{
          setMsg('fileMsg', err.message, false);
        }} finally {{
          btn.disabled = false;
          btn.textContent = orig;
        }}
      }});
    }});
  }} catch (e) {{ setMsg('fileMsg', e.message, false); }}
}}

document.getElementById('fileForm').addEventListener('submit', async e => {{
  e.preventDefault();
  const btn = document.getElementById('uploadBtn');
  btn.disabled = true;
  btn.textContent = 'Uploading…';
  try {{
    const filename = document.getElementById('fileName').value.trim();
    const content = document.getElementById('fileContent').value;
    await api('/api/files', {{ method: 'POST', body: JSON.stringify({{ filename, content }}) }});
    document.getElementById('fileName').value = '';
    document.getElementById('fileContent').value = '';
    setMsg('fileMsg', 'Encrypted & stored in private Amazon S3 bucket.', true);
    loadFiles();
  }} catch (err) {{
    setMsg('fileMsg', err.message, false);
  }} finally {{
    btn.disabled = false;
    btn.textContent = 'Upload Encrypted File';
  }}
}});

const dlg = document.getElementById('fileDialog');
document.getElementById('dlgClose').addEventListener('click', () => dlg.close());
dlg.addEventListener('click', e => {{ if (e.target === dlg) dlg.close(); }});

async function runBench(target, btn) {{
  const out = document.getElementById('benchOut');
  const orig = btn.textContent;
  btn.disabled = true;
  btn.textContent = 'Running…';
  const t0 = performance.now();
  try {{
    let url = BASE + '/api/benchmark';
    if (target === 'cf') {{
      const cf = cfInput.value.trim().replace(/\\/$/, '');
      if (!cf) {{ out.textContent = 'Enter the Cloudflare Worker HTTPS URL first.'; return; }}
      url = cf + '/api/benchmark';
    }}
    const res = await fetch(url, {{ headers: {{ 'Accept': 'application/json' }} }});
    const data = await res.json();
    data.client_round_trip_ms = Number((performance.now() - t0).toFixed(2));
    out.textContent = JSON.stringify(data, null, 2);
  }} catch (e) {{
    out.textContent = 'Benchmark error: ' + e.message;
  }} finally {{
    btn.disabled = false;
    btn.textContent = orig;
  }}
}}

document.getElementById('benchAwsBtn').addEventListener('click', e => runBench('aws', e.currentTarget));
document.getElementById('benchCfBtn').addEventListener('click', e => runBench('cf', e.currentTarget));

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
