/**
 * CloudVault — Cloudflare Edge Serverless Worker + Workers KV
 * SET 472 Cloud Computing Team Project: Multi-Cloud with Terraform
 *
 * Deployed to Cloudflare's global edge network via Terraform.
 * Provides HTTPS (TLS 1.3), global serverless auto-scaling, and KV storage.
 */

const CORS_HEADERS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "Content-Type,Authorization",
  "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
};

function json(data, status = 200) {
  return new Response(JSON.stringify(data, null, 2), {
    status,
    headers: { ...CORS_HEADERS, "Content-Type": "application/json; charset=utf-8" },
  });
}

async function runBenchmark(iterations) {
  const safeIter = Math.min(Math.max(iterations || 10000, 1000), 50000);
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

export default {
  async fetch(request, env) {
    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: CORS_HEADERS });
    }

    const url = new URL(request.url);
    const colo = request.cf?.colo || "EDGE";

    if (request.method === "GET" && url.pathname === "/") {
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

      // Persist latest benchmark & counter in Cloudflare Workers KV (if bound)
      if (env.EDGE_KV) {
        try {
          const prevCount = parseInt((await env.EDGE_KV.get("benchmark_count")) || "0", 10);
          await env.EDGE_KV.put("benchmark_count", String(prevCount + 1));
          await env.EDGE_KV.put("last_benchmark", JSON.stringify(record));
          record.kv_total_runs = prevCount + 1;
        } catch (_) {
          // Non-fatal if KV write quota is hit on free tier
        }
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
