"""
Locust Load Testing Script — CloudVault Multi-Cloud Scalability Proof
Usage:
  locust -f loadtest/locustfile.py --host https://<YOUR_AWS_API_URL> -u 25 -r 5 -t 60s --headless --csv results/aws
  locust -f loadtest/locustfile.py --host https://<YOUR_CF_WORKER_URL> -u 25 -r 5 -t 60s --headless --csv results/cloudflare
"""

from locust import HttpUser, task, between


class CloudVaultUser(HttpUser):
    wait_time = between(0.2, 0.8)

    @task(1)
    def check_health(self):
        with self.client.get("/health", catch_response=True) as res:
            if res.status_code == 200 and res.json().get("status") == "healthy":
                res.success()
            else:
                res.failure(f"Unhealthy response: {res.status_code}")

    @task(4)
    def run_benchmark(self):
        with self.client.get("/api/benchmark?iterations=20000", name="/api/benchmark", catch_response=True) as res:
            try:
                data = res.json()
                if res.status_code == 200 and data.get("status") == "success":
                    res.success()
                else:
                    res.failure(f"Benchmark failed: {res.status_code}")
            except ValueError:
                res.failure("Invalid JSON response")
