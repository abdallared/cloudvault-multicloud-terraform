# CloudVault — Multi-Cloud with Terraform (SET 472)

Serverless Multi-Cloud web application provisioned end-to-end with **Terraform** across **AWS (Free Tier)** and **Cloudflare**, with **GitHub Actions CI/CD**, **Locust load testing**, **CloudWatch + SNS email alerts**, and **end-to-end security**.

## Project Structure

```text
multicloud-terraform/
├── aws-app/
│   └── handler.py                 # AWS Lambda Python 3.12 backend + built-in HTTPS Web UI
├── cloudflare-app/
│   └── worker.js                  # Cloudflare Edge Worker + Workers KV
├── terraform/
│   ├── aws/                       # API GW, Lambda, DynamoDB, S3 (AES256), IAM, CloudWatch, SNS
│   └── cloudflare/                # Cloudflare Worker + Workers KV
├── .github/workflows/ci-cd.yml    # Automated tests, Terraform validation & Lambda deployment
├── loadtest/locustfile.py         # Locust load test (proves serverless scaling + triggers alert)
├── tests/test_handler.py          # Python unit tests
├── dashboard.html                 # Interactive Multi-Cloud dashboard (GitHub Pages ready)
├── REPORT.md                      # Complete SET 472 project report
└── DEFENSE_SCRIPT_AR.md           # Team defense script (Arabic)
```

## Quick Deployment Guide

### 1. Deploy Cloud 1 — AWS (Terraform)
```powershell
aws configure   # Enter your AWS IAM user keys & region (eu-north-1)
cd terraform/aws
terraform init
terraform apply -var="alert_email=abdreda4444@gmail.com"
```
> **Important:** Open your email inbox (`abdreda4444@gmail.com`) and click **Confirm subscription** on the AWS SNS email so alerts are delivered!

### 2. Deploy Cloud 2 — Cloudflare (Terraform)
```powershell
$env:CLOUDFLARE_API_TOKEN = "<YOUR_CLOUDFLARE_API_TOKEN>"
$env:TF_VAR_cloudflare_account_id = "<YOUR_CLOUDFLARE_ACCOUNT_ID>"
cd terraform/cloudflare
terraform init
terraform apply -var="workers_subdomain=<YOUR_WORKERS_SUBDOMAIN>"
```

### 3. Run Locust Load Test (Proves Scaling & Fires CloudWatch SNS Alert)
```powershell
pip install -r requirements-dev.txt
locust -f loadtest/locustfile.py --host https://<YOUR_AWS_API_URL> -u 25 -r 5 -t 60s --headless
```

### 4. Cleanup After Demo (`$0` Cost Guarantee)
```powershell
cd terraform/aws && terraform destroy -auto-approve
cd ../cloudflare && terraform destroy -auto-approve
```
