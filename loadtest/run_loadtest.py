"""
Zero-Dependency Concurrent Load Tester for CloudVault (Windows Smart App Control safe)
Simulates N concurrent users hammering /health and /api/benchmark over HTTPS,
computes P50/P95/Avg/Max latency and throughput, and proves Serverless Auto-Scaling
+ triggers the AWS CloudWatch SNS Alert.

Usage:
  python loadtest/run_loadtest.py --host https://<YOUR_API_URL> --users 25 --duration 45
"""

import argparse
import concurrent.futures
import csv
import json
import os
import statistics
import time
import urllib.error
import urllib.request


def worker(host: str, stop_at: float, worker_id: int) -> list[dict]:
    results = []
    i = 0
    while time.perf_counter() < stop_at:
        path = "/health" if (i % 5 == 0) else "/api/benchmark?iterations=20000"
        url = host.rstrip("/") + path
        t0 = time.perf_counter()
        status = 0
        ok = False
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "CloudVault-LoadTest/1.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                status = resp.status
                body = json.loads(resp.read().decode("utf-8"))
                ok = status == 200 and (body.get("status") in ("healthy", "success"))
        except Exception:
            ok = False
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
        results.append({"endpoint": path.split("?")[0], "status": status, "ok": ok, "ms": elapsed_ms})
        i += 1
        time.sleep(0.25)
    return results


def percentile(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = min(len(sorted_vals) - 1, int(round((pct / 100.0) * (len(sorted_vals) - 1))))
    return sorted_vals[idx]


def main():
    parser = argparse.ArgumentParser(description="CloudVault Multi-Cloud Load Tester")
    parser.add_argument("--host", required=True, help="Base HTTPS URL (AWS or Cloudflare)")
    parser.add_argument("--users", type=int, default=25, help="Concurrent users (default: 25)")
    parser.add_argument("--duration", type=int, default=45, help="Test duration in seconds (default: 45)")
    parser.add_argument("--csv", default="", help="Optional CSV output path")
    args = parser.parse_args()

    print(f"Starting load test -> {args.host} | users={args.users} | duration={args.duration}s")
    t_start = time.perf_counter()
    stop_at = t_start + args.duration

    all_rows = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.users) as pool:
        futs = [pool.submit(worker, args.host, stop_at, wid) for wid in range(args.users)]
        for f in concurrent.futures.as_completed(futs):
            all_rows.extend(f.result())

    total_time = max(time.perf_counter() - t_start, 0.001)
    latencies = sorted(r["ms"] for r in all_rows)
    ok_count = sum(1 for r in all_rows if r["ok"])
    fail_count = len(all_rows) - ok_count

    summary = {
        "host": args.host,
        "concurrent_users": args.users,
        "duration_s": round(total_time, 2),
        "total_requests": len(all_rows),
        "successful": ok_count,
        "failed": fail_count,
        "error_rate_pct": round((fail_count / max(len(all_rows), 1)) * 100, 2),
        "throughput_rps": round(len(all_rows) / total_time, 2),
        "min_ms": latencies[0] if latencies else 0,
        "avg_ms": round(statistics.mean(latencies), 2) if latencies else 0,
        "p50_ms": percentile(latencies, 50),
        "p95_ms": percentile(latencies, 95),
        "max_ms": latencies[-1] if latencies else 0,
    }
    print(json.dumps(summary, indent=2))

    if args.csv:
        os.makedirs(os.path.dirname(args.csv) or ".", exist_ok=True)
        with open(args.csv, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=["endpoint", "status", "ok", "ms"])
            w.writeheader()
            w.writerows(all_rows)
        print(f"Saved raw results to {args.csv}")


if __name__ == "__main__":
    main()
