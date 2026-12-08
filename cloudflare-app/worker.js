/**
 * CloudVault — Cloudflare Edge Serverless Worker + Workers KV
 * SET 472 Cloud Computing Team Project: Multi-Cloud with Terraform
 *
 * Serves an editorial Paper & Graphite Edge Telemetry UI when opened in a browser,
 * and clean JSON responses for API clients (/health, /api/benchmark, /api/edge-stats, /?format=json).
 */

const CORS_HEADERS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "Content-Type,Authorization,Accept",
  "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
};

function json(data, status = 200) {
  return new Response(JSON.stringify(data, null, 2), {
    status,
    headers: { ...CORS_HEADERS, "Content-Type": "application/json; charset=utf-8" },
  });
}

function html(markup, status = 200) {
  return new Response(markup, {
    status,
    headers: { ...CORS_HEADERS, "Content-Type": "text/html; charset=utf-8" },
  });
}

async function runBenchmark(iterations) {
  const safeIter = Math.min(Math.max(iterations || 5000, 1000), 50000);
  const encoder = new TextEncoder();
  let buf = encoder.encode("CloudVault-MultiCloud-Terraform-SET472");
  const t0 = Date.now();
  for (let i = 0; i < safeIter; i++) {
    buf = new Uint8Array(await crypto.subtle.digest("SHA-256", buf));
  }
  const elapsedMs = Date.now() - t0;
  const hex = Array.from(buf.slice(0, 6))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
  return { iterations: safeIter, execution_time_ms: elapsedMs, digest_prefix: hex };
}

function renderEdgeUi(colo, country, kvCount, lastBench) {
  const lastJson = lastBench ? JSON.stringify(lastBench, null, 2) : "No benchmark recorded in KV yet.";
  return `<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="CloudVault secondary cloud deployment on Cloudflare Global Edge Workers and Workers KV.">
<meta name="theme-color" content="#f7f7f4" id="themeMeta">
<title>CloudVault: Cloudflare Edge Node (${colo})</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
/* Hallmark · v2.0.0 · shape: app screen · genre: modern-minimal · posture: restrained · theme: paper-graphite (custom) · nav: edge-aligned · footer: rule · hero: masthead · signature: live edge node and kv inspector */
/* critique: matching cloudflare edge status surface; bespoke paper-graphite palette, strict 4px grid, zero nested cards */
:root {
  color-scheme: light;
  --font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  --font-mono: 'JetBrains Mono', ui-monospace, 'SFMono-Regular', Consolas, monospace;
  --bg: #f7f7f4; --surface: #ffffff; --surface-subtle: #eff0ec;
  --border: #dfe2dc; --border-strong: #c6cbc3;
  --ink: #12161f; --ink-secondary: #343d4d; --ink-muted: #566073; --on-accent: #ffffff;
  --accent: #1a44b8; --accent-hover: #143694;
  --cf: #a63a0a; --cf-soft: #fef3ec; --cf-border: #f5c6a5;
  --ok: #06694b; --ok-soft: #eafaf4; --ok-border: #a3e6cf;
}
[data-theme="dark"] {
  color-scheme: dark;
  --bg: #0c1017; --surface: #121824; --surface-subtle: #182030;
  --border: #243044; --border-strong: #344560;
  --ink: #eef2f7; --ink-secondary: #c5cfde; --ink-muted: #8e9cb2; --on-accent: #ffffff;
  --accent: #1e4fd6; --accent-hover: #295ee8;
  --cf: #f78c40; --cf-soft: #26150a; --cf-border: #693110;
  --ok: #38d39f; --ok-soft: #0a251d; --ok-border: #15523d;
}
*, *::before, *::after { box-sizing: border-box; }
html, body { margin: 0; overflow-x: clip; background: var(--bg); color: var(--ink); font-family: var(--font-sans); font-size: 16px; line-height: 1.55; font-synthesis: none; -webkit-font-smoothing: antialiased; }
h1, h2, h3 { overflow-wrap: break-word; min-width: 0; text-wrap: balance; }
:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.topbar { background: var(--surface); border-bottom: 1px solid var(--border); }
.topbar-inner { max-width: 1040px; margin: 0 auto; padding: 12px 24px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; }
.brand { display: inline-flex; align-items: center; gap: 12px; font-weight: 600; font-size: 0.9375rem; color: var(--ink); text-decoration: none; }
.brand-mark { width: 28px; height: 28px; border-radius: 6px; background: var(--ink); color: var(--surface); display: inline-flex; align-items: center; justify-content: center; }
.nav-links { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.nav-link { color: var(--ink-secondary); text-decoration: none; font-size: 0.8125rem; font-weight: 500; padding: 8px 12px; border-radius: 6px; }
.nav-link:hover { background: var(--surface-subtle); color: var(--ink); }
.container { max-width: 1040px; margin: 0 auto; padding: 0 24px 64px; }
.masthead { padding: 32px 0 24px; border-bottom: 1px solid var(--border); display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 16px; }
.masthead h1 { margin: 0 0 8px; font-size: 1.75rem; font-weight: 600; letter-spacing: -0.025em; }
.masthead p { margin: 0; font-size: 0.9375rem; color: var(--ink-secondary); max-width: 62ch; }
.badge { display: inline-flex; align-items: center; padding: 4px 8px; border-radius: 6px; font-size: 0.75rem; font-weight: 500; border: 1px solid transparent; font-variant-numeric: tabular-nums; }
.badge-cf { background: var(--cf-soft); color: var(--cf); border-color: var(--cf-border); }
.badge-ok { background: var(--ok-soft); color: var(--ok); border-color: var(--ok-border); }
.strip { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); border-bottom: 1px solid var(--border); }
.cell { padding: 20px 20px 20px 0; }
.cell + .cell { padding-left: 20px; border-left: 1px solid var(--border); }
.cell-label { font-size: 0.8125rem; color: var(--ink-muted); }
.cell-val { font-size: 1.375rem; font-weight: 600; font-variant-numeric: tabular-nums; font-family: var(--font-mono); margin-top: 4px; }
.btn { display: inline-flex; align-items: center; gap: 8px; padding: 8px 16px; border-radius: 8px; font-family: var(--font-sans); font-size: 0.8125rem; font-weight: 500; white-space: nowrap; cursor: pointer; border: 1px solid transparent; text-decoration: none; transition: background-color 150ms ease, transform 120ms ease; }
.btn:active:not(:disabled) { transform: translateY(1px); }
.btn-primary { background: var(--accent); color: var(--on-accent); }
.btn-primary:hover:not(:disabled) { background: var(--accent-hover); }
.btn-secondary { background: transparent; color: var(--ink); border-color: var(--border-strong); }
.btn-secondary:hover:not(:disabled) { background: var(--surface-subtle); }
.btn:disabled { opacity: 0.55; cursor: not-allowed; }
.panel { margin-top: 28px; background: var(--surface); color: var(--ink); border: 1px solid var(--border); border-radius: 12px; padding: 24px; }
.panel h2 { margin: 0 0 12px; font-size: 1.0625rem; font-weight: 600; }
.row { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
pre { margin: 16px 0 0; padding: 12px 16px; background: var(--bg); border: 1px solid var(--border); border-radius: 8px; font-family: var(--font-mono); font-size: 0.75rem; color: var(--ink-secondary); overflow-x: auto; }
footer { margin-top: 48px; padding-top: 20px; border-top: 1px solid var(--border); display: flex; flex-wrap: wrap; justify-content: space-between; gap: 12px; font-size: 0.8125rem; color: var(--ink-muted); }
@media (max-width: 720px) { .strip { grid-template-columns: repeat(2, minmax(0, 1fr)); } .cell:nth-child(3) { border-left: none; padding-left: 0; border-top: 1px solid var(--border); } .cell:nth-child(4) { border-top: 1px solid var(--border); } }
@media (prefers-reduced-motion: reduce) { *, *::before, *::after { transition-duration: 0.01ms !important; } }
</style>
</head>
<body>
<nav class="topbar" aria-label="Edge node navigation">
  <div class="topbar-inner">
    <a class="brand" href="/" translate="no">
      <span class="brand-mark" aria-hidden="true">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2L3 7v10l9 5 9-5V7l-9-5z"/><path d="M12 22V12"/><path d="M21 7l-9 5-9-5"/></svg>
      </span>
      CloudVault Edge Node
    </a>
    <div class="nav-links">
      <a class="nav-link" href="https://abdallared.github.io/cloudvault-multicloud-terraform/dashboard.html">Control Plane</a>
      <a class="nav-link" href="https://8oxvnsi5ia.execute-api.eu-north-1.amazonaws.com">AWS Workspace</a>
      <a class="nav-link" href="/?format=json">Raw JSON</a>
      <button type="button" class="btn btn-secondary" id="themeBtn" style="padding:4px 12px;font-size:0.75rem;">Dark theme</button>
    </div>
  </div>
</nav>
<main class="container">
  <header class="masthead">
    <div>
      <h1>Cloudflare Global Edge Compute &amp; KV Store</h1>
      <p>Secondary public cloud deployment managed via Terraform, executing Web Crypto SHA-256 benchmarks and persisting telemetry in encrypted Cloudflare Workers KV.</p>
    </div>
    <div class="row">
      <span class="badge badge-cf" translate="no">Edge location: ${colo}</span>
      <span class="badge badge-ok" translate="no">Encrypted via TLS 1.3</span>
    </div>
  </header>

  <section class="strip" aria-label="Edge node metrics">
    <div class="cell"><div class="cell-label">Active datacenter</div><div class="cell-val">${colo}</div></div>
    <div class="cell"><div class="cell-label">Client region</div><div class="cell-val">${country}</div></div>
    <div class="cell"><div class="cell-label">KV recorded runs</div><div class="cell-val" id="kvCount">${kvCount}</div></div>
    <div class="cell"><div class="cell-label">Storage encryption</div><div class="cell-val">AES-256</div></div>
  </section>

  <section class="panel">
    <h2>Interactive Edge Telemetry</h2>
    <div class="row">
      <button type="button" class="btn btn-primary" data-ep="/api/benchmark?iterations=5000">Execute Edge SHA-256 Benchmark</button>
      <button type="button" class="btn btn-secondary" data-ep="/health">Inspect /health</button>
      <button type="button" class="btn btn-secondary" data-ep="/api/edge-stats">Read Workers KV Snapshot</button>
    </div>
    <pre id="out" aria-live="polite">${lastJson.replace(/[<>&]/g, (c) => ({ "<": "&lt;", ">": "&gt;", "&": "&amp;" }[c]))}</pre>
  </section>

  <footer>
    <span>Team: Abdallah Reda, Fathy Ahmed, Mohamed Mohsen, Ahmed Ragab</span>
    <span>SET 472 Cloud Computing, Multi-Cloud with Terraform</span>
  </footer>
</main>
<script>
const html = document.documentElement;
const btn = document.getElementById('themeBtn');
const meta = document.getElementById('themeMeta');
function apply(t) {
  html.dataset.theme = t;
  localStorage.setItem('cv_theme', t);
  btn.textContent = t === 'dark' ? 'Light theme' : 'Dark theme';
  meta.setAttribute('content', t === 'dark' ? '#0c1017' : '#f7f7f4');
}
apply(localStorage.getItem('cv_theme') || (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'));
btn.addEventListener('click', () => apply(html.dataset.theme === 'dark' ? 'light' : 'dark'));

document.querySelectorAll('button[data-ep]').forEach(b => {
  b.addEventListener('click', async () => {
    const orig = b.textContent;
    b.disabled = true; b.textContent = 'Running…';
    const t0 = performance.now();
    try {
      const r = await fetch(b.dataset.ep, { headers: { 'Accept': 'application/json' } });
      const d = await r.json();
      d.client_round_trip_ms = Number((performance.now() - t0).toFixed(1));
      if (d.kv_total_runs) document.getElementById('kvCount').textContent = d.kv_total_runs;
      if (d.benchmark_count !== undefined) document.getElementById('kvCount').textContent = d.benchmark_count;
      document.getElementById('out').textContent = JSON.stringify(d, null, 2);
    } catch (e) {
      document.getElementById('out').textContent = 'Error: ' + e.message;
    } finally {
      b.disabled = false; b.textContent = orig;
    }
  });
});
</script>
</body>
</html>`;
}

export default {
  async fetch(request, env) {
    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: CORS_HEADERS });
    }

    const url = new URL(request.url);
    const colo = request.cf?.colo || "EDGE";
    const country = request.cf?.country || "GLOBAL";

    if (request.method === "GET" && url.pathname === "/") {
      const accept = request.headers.get("Accept") || "";
      const wantsJson = url.searchParams.get("format") === "json" || !accept.includes("text/html");
      if (wantsJson) {
        return json({
          project: "CloudVault — Multi-Cloud with Terraform",
          cloud: "Cloudflare",
          service: "Cloudflare Workers + Workers KV",
          edge_location: colo,
          encryption_in_transit: "HTTPS (TLS 1.3)",
          encryption_at_rest: "Cloudflare KV AES-256",
          endpoints: ["/health", "/api/benchmark", "/api/edge-stats"],
        });
      }

      let count = 0;
      let lastBench = null;
      if (env.EDGE_KV) {
        try {
          count = parseInt((await env.EDGE_KV.get("benchmark_count")) || "0", 10);
          const raw = await env.EDGE_KV.get("last_benchmark");
          if (raw) lastBench = JSON.parse(raw);
        } catch (_) {}
      }
      return html(renderEdgeUi(colo, country, count, lastBench));
    }

    if (request.method === "GET" && url.pathname === "/health") {
      return json({
        status: "healthy",
        cloud: "Cloudflare",
        service: "Cloudflare Workers + KV",
        edge_location: colo,
        timestamp: new Date().toISOString(),
      });
    }

    if (request.method === "GET" && url.pathname === "/api/benchmark") {
      const requested = parseInt(url.searchParams.get("iterations") || "5000", 10);
      const result = await runBenchmark(Number.isNaN(requested) ? 5000 : requested);

      const record = {
        status: "success",
        cloud: "Cloudflare",
        service: "Cloudflare Workers",
        edge_location: colo,
        ...result,
        timestamp: new Date().toISOString(),
      };

      if (env.EDGE_KV) {
        try {
          const prevCount = parseInt((await env.EDGE_KV.get("benchmark_count")) || "0", 10);
          await env.EDGE_KV.put("benchmark_count", String(prevCount + 1));
          await env.EDGE_KV.put("last_benchmark", JSON.stringify(record));
          record.kv_total_runs = prevCount + 1;
        } catch (_) {}
      }

      return json(record);
    }

    if (request.method === "GET" && url.pathname === "/api/edge-stats") {
      if (!env.EDGE_KV) {
        return json({ error: "KV namespace not bound" }, 500);
      }
      const count = parseInt((await env.EDGE_KV.get("benchmark_count")) || "0", 10);
      const lastRaw = await env.EDGE_KV.get("last_benchmark");
      return json({
        cloud: "Cloudflare",
        storage: "Workers KV",
        benchmark_count: count,
        last_benchmark: lastRaw ? JSON.parse(lastRaw) : null,
      });
    }

    return json({ error: `Route not found: ${request.method} ${url.pathname}` }, 404);
  },
};
