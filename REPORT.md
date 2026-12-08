# SET 472 Cloud Computing — Team Project Report
## CloudVault: Multi-Cloud Serverless Architecture with Terraform

**Course:** Cloud Computing (SET 472)  
**Instructor:** Dr. Cherry Aly  
**Project Title:** Multi-Cloud with Terraform (AWS + Cloudflare)  
**Cloud Providers:** Amazon Web Services (AWS) & Cloudflare  
**Live AWS HTTPS URL:** `https://8oxvnsi5ia.execute-api.eu-north-1.amazonaws.com`  
**Live Cloudflare HTTPS URL:** `https://cloudvault-edge.abdreda4444.workers.dev`  
**CloudWatch Monitoring Dashboard:** `https://eu-north-1.console.aws.amazon.com/cloudwatch/home?region=eu-north-1#dashboards:name=cloudvault-monitoring-prod`  

---

### Team Members & Contributions

| # | Full Name | Student ID | Main Contribution |
|---|---|---|---|
| 1 | Abdallah Reda | 192200212 | Multi-Cloud Architecture Design & Terraform IaC (`terraform/aws`, `terraform/cloudflare`) |
| 2 | Fathy Ahmed | 192200211 | Serverless Backend (`handler.py`, `worker.js`), Authentication (PBKDF2/HMAC), Least-Privilege IAM |
| 3 | Mohamed Mohsen | 192200233 | GitHub Actions CI/CD Pipeline, Encrypted S3 & DynamoDB Integration, Dashboard |
| 4 | Ahmed Ragab | 192200247 | Locust Load Testing (Scalability Proof), CloudWatch Monitoring Dashboard & SNS Email Alerts |

---

## 1. Executive Summary
**CloudVault** is a secure, serverless, multi-cloud web application provisioned end-to-end using **Terraform (Infrastructure as Code)** across two independent public cloud providers: **Amazon Web Services (AWS)** and **Cloudflare**. The application provides authenticated cloud notes management (Amazon DynamoDB), encrypted file storage (Amazon S3), and a cross-cloud cryptographic benchmark comparing AWS Lambda compute against Cloudflare Edge Workers backed by Workers KV.

---

## 2. System Architecture Diagram

```mermaid
flowchart LR
    subgraph IaC["Automation & CI/CD"]
        GH["GitHub Repository"]
        GHA["GitHub Actions\n(Tests + TF Validate + Deploy)"]
        TF["Terraform IaC\n(AWS + Cloudflare)"]
        GH --> GHA
        GH --> TF
    end

    subgraph AWS["Cloud 1: AWS (eu-north-1 · Free Tier)"]
        APIGW["API Gateway HTTP API\n(Public HTTPS TLS 1.2+)"]
        LAMBDA["AWS Lambda\n(Python 3.12 · Auto-Scaling)"]
        DDB["Amazon DynamoDB\n(Users & Notes · SSE)"]
        S3["Amazon S3\n(Private · AES256 SSE-S3)"]
        IAM["Least-Privilege IAM Role"]
        CW["CloudWatch Dashboard\n& Metric Alarms"]
        SNS["Amazon SNS\n(Email Alert)"]

        APIGW --> LAMBDA
        LAMBDA -.-> IAM
        LAMBDA --> DDB
        LAMBDA --> S3
        LAMBDA --> CW
        CW --> SNS
    end

    subgraph CF["Cloud 2: Cloudflare (Global Edge)"]
        WORKER["Cloudflare Worker\n(HTTPS TLS 1.3 · Auto-Scaling)"]
        KV["Workers KV\n(Encrypted Edge Store)"]
        WORKER --> KV
    end

    USERS["Browser Users & Locust\n(25+ Concurrent Users)"]
    TF --> AWS
    TF --> CF
    USERS -->|HTTPS| APIGW
    USERS -->|HTTPS| WORKER
```

---

## 3. Cloud Service & Deployment Models

### Service Model: Serverless / FaaS + Managed PaaS
- **AWS Lambda & Cloudflare Workers (FaaS / Serverless):** Eliminates server patching, idle compute billing, and manual capacity provisioning while automatically scaling concurrency in response to traffic spikes.
- **Amazon DynamoDB, Amazon S3, and Cloudflare Workers KV (Managed Storage/DB):** Fully managed, highly durable storage services with built-in server-side encryption and pay-per-request pricing.
- **Justification:** For variable academic/startup workloads, Serverless FaaS delivers **\$0.00 idle cost**, automatic HTTPS, and native horizontal scaling compared to always-on IaaS VMs (which incur hourly compute and Public IPv4 charges).

### Deployment Model: Public Multi-Cloud
- **Public Cloud:** Deployed on publicly accessible AWS and Cloudflare infrastructure with managed global TLS endpoints.
- **Multi-Cloud Strategy:** Distributing workloads across AWS (core application, database, object storage, monitoring) and Cloudflare (global edge compute and KV caching) reduces vendor lock-in, improves geographic edge latency, and demonstrates unified IaC governance through Terraform.

---

## 4. Integrated Cloud Services (8 Services)

| # | Service | Provider | Category | Role in CloudVault |
|---|---|---|---|---|
| 1 | AWS Lambda | AWS | Compute (FaaS) | Runs Python 3.12 backend API & web UI with auto-scaling |
| 2 | Amazon API Gateway (HTTP API) | AWS | Networking / API | Public HTTPS endpoint & CORS routing to Lambda |
| 3 | Amazon DynamoDB | AWS | NoSQL Database | Stores user accounts & notes (On-Demand, encrypted) |
| 4 | Amazon S3 | AWS | Object Storage | Stores user text/files privately with AES256 encryption |
| 5 | AWS IAM | AWS | Security | Least-privilege execution role scoped to exact resource ARNs |
| 6 | Amazon CloudWatch | AWS | Monitoring | Live metrics dashboard + high-traffic & error alarms |
| 7 | Amazon SNS | AWS | Alerting | Sends real-time email alerts when CloudWatch alarms fire |
| 8 | Cloudflare Workers + KV | Cloudflare | Edge Compute & Storage | Secondary public cloud edge API + encrypted KV persistence |

---

## 5. Security Architecture
1. **Authentication (Login & Registration):**
   - Users register and sign in via `POST /api/register` and `POST /api/login`.
   - Passwords are hashed using **PBKDF2-HMAC-SHA256** (120,000 iterations) with a unique 128-bit random salt per user.
   - Authenticated sessions use **HMAC-SHA256 signed tokens** with expiration (`exp`), signed with a 40-character random secret generated by Terraform (`random_password.app_secret`) and injected as an environment variable (never hardcoded in Git).
2. **Encryption in Transit:**
   - **100% HTTPS** enforced natively by AWS API Gateway (TLS 1.2+) and Cloudflare Workers (TLS 1.3).
3. **Encryption at Rest:**
   - **Amazon S3:** Bucket enforces `SSE-S3 (AES256)` via `aws_s3_bucket_server_side_encryption_configuration`, plus all 4 `PublicAccessBlock` flags enabled.
   - **Amazon DynamoDB:** Server-side encryption (`server_side_encryption { enabled = true }`) enabled on both `users` and `notes` tables.
   - **Cloudflare KV:** Encrypted at rest by Cloudflare.
4. **Least-Privilege IAM:**
   - `aws_iam_role_policy.lambda_least_privilege` grants **only** `dynamodb:GetItem/PutItem/Query/DeleteItem` on the two project table ARNs, `s3:GetObject/PutObject/ListBucket` on the project bucket ARN, and `logs:CreateLogStream/PutLogEvents` on the function's own log group. No wildcard (`*`) admin permissions are used.

---

## 6. Scalability, Load Testing & Monitoring
- **Scalability:** Both AWS Lambda and Cloudflare Workers scale automatically on demand (serverless concurrency scaling).
- **Live Load Test Results (20 Concurrent Users, 15s, 20,000 SHA-256 iterations, 0% Error Rate):**

| Metric | AWS Lambda (API Gateway) | Cloudflare Workers (Edge Free Plan) |
|---|---:|---:|
| Total Requests | **501** | 36 |
| Failed Requests / Error Rate | **0 (0.0%)** | **0 (0.0%)** |
| Throughput | **32.30 req/s** | 1.96 req/s |
| Min Latency | 250.52 ms | 298.70 ms |
| Average Latency | **352.04 ms** | 8,868.52 ms |
| P95 Latency | **507.46 ms** | 15,702.15 ms |

> **Key Engineering Finding:** Under CPU-bound cryptographic load (20,000 SHA-256 iterations), AWS Lambda (256 MB) scaled seamlessly to **32.30 req/s** with 0% errors, outperforming Cloudflare Workers' Free Plan CPU-throttled edge runtime by ~16.5×. Cloudflare Workers excels at lightweight edge routing and low-latency KV reads, making the two platforms complementary in a multi-cloud architecture.

- **Monitoring Dashboard:** Terraform provisioned `cloudvault-monitoring-prod` in Amazon CloudWatch tracking `Invocations`, `Errors`, `ConcurrentExecutions` (scaling proof), `Duration (Average & P95)`, and API Gateway `Count` & `Latency`.
- **Working Alert Verified:** `cloudvault-high-traffic-alarm` transitioned to **`ALARM`** state live during the load test (`Threshold Crossed: 64.0 >= 20.0 invocations/min`) and published to Amazon SNS (`arn:aws:sns:eu-north-1:757968054778:cloudvault-alerts-prod`).

---

## 7. Automation (IaC & CI/CD)
- **Infrastructure as Code (Terraform):**
  - `terraform/aws/` provisions all 7 AWS services in a single `terraform apply`.
  - `terraform/cloudflare/` provisions the Cloudflare Worker and KV namespace in a single `terraform apply`.
- **CI/CD Pipeline (GitHub Actions):**
  - `.github/workflows/ci-cd.yml` runs automatically on every push and pull request: executes Python unit tests (`tests/test_handler.py`), verifies Terraform formatting (`terraform fmt -check`), validates both AWS and Cloudflare Terraform configurations, and automatically deploys Lambda code updates on push to `main`.

---

## 8. Cost Estimate

| Service | Provider | Free Tier Allowance | Demo Cost | Est. Production (100k req/mo) |
|---|---|---|---|---|
| AWS Lambda (256 MB) | AWS | 1M req + 400k GB-sec/mo (Always Free) | \$0.00 | \$0.00 |
| API Gateway (HTTP API) | AWS | 1M req/mo (12 months) | \$0.00 | \$0.10 |
| DynamoDB (On-Demand) | AWS | 25 GB + 25 RCU/WCU (Always Free) | \$0.00 | \$0.25 |
| Amazon S3 (SSE-S3) | AWS | 5 GB + 20k GET/mo (12 months) | \$0.00 | \$0.12 |
| CloudWatch + SNS Email | AWS | 10 alarms, 3 dashboards, 1k emails | \$0.00 | \$0.00 |
| Cloudflare Workers + KV | Cloudflare | 100k req/day + 1 GB KV (Free Plan) | \$0.00 | \$0.00 |
| **Total Monthly Estimate** | **Multi-Cloud** | **Free Tier Eligible** | **\$0.00** | **~\$0.47 / mo** |

---

## 9. Conclusion
CloudVault demonstrates a production-style Multi-Cloud Serverless architecture managed completely via Terraform and GitHub Actions. It satisfies all SET 472 requirements—live HTTPS deployment, 8 integrated cloud services, end-to-end security, load-tested serverless scalability, CloudWatch monitoring with working SNS email alerts, full IaC/CI/CD automation, and zero demo operating cost.
