# سكريبت المناقشة — مشروع SET 472 (د. شيري علي)
## CloudVault: Multi-Cloud with Terraform (مدة العرض: 8–10 دقائق)

---

### توزيع الأدوار (كل عضو ~2 دقيقة + جاهز لسؤاله في الـ Q&A)

| # | الاسم | الـ ID | الدور اللي هيشرحه قدام الدكتورة |
|---|---|---|---|
| 1 | **Abdallah Reda** | 192200212 | فكرة المشروع + Multi-Cloud Architecture + **Terraform IaC** (AWS + Cloudflare) + Cost Estimate |
| 2 | **Fathy Ahmed** | 192200211 | **Live Demo** للـ App (Login/Register + Notes + S3 Upload) + **Security** (HTTPS, PBKDF2, Encryption at rest, Least-Privilege IAM) |
| 3 | **Mohamed Mohsen** | 192200233 | **Cloud Services Integration** (DynamoDB + S3 + Cloudflare KV) + **CI/CD Pipeline (GitHub Actions)** + Dashboard |
| 4 | **Ahmed Ragab** | 192200247 | **Scalability & Monitoring**: تشغيل **Locust Load Test** لايف + **CloudWatch Dashboard** + إثبات **SNS Email Alert** |

---

### خطة العرض اللايف (ترتيب الشاشات قدام الدكتورة — 9 دقائق)

1. **(دقيقة 0–2) عبد الله رضا — المقدمة والـ Terraform:**
   - افتح `dashboard.html` وورّي الدكتورة **Architecture Diagram** (AWS + Cloudflare).
   - اشرح: **"اخترنا Serverless Multi-Cloud (FaaS + Managed Storage) على Public Cloud — AWS كسحابة أساسية و Cloudflare كـ Edge Cloud — وكلهم مبنيين بـ Terraform بدون إعدادات يدوية، والتكلفة في الـ Free Tier = \$0.00."**
   - افتح `terraform/aws/main.tf` و `terraform/cloudflare/main.tf` وورّيها إن أمر واحد `terraform apply` بيبني الـ 8 خدمات.

2. **(دقيقة 2–4.5) فتحي أحمد — Live Demo + Security:**
   - افتح رابط **AWS API Gateway (HTTPS)** في المتصفح (أكّد على علامة القفل HTTPS).
   - اعمل **Create Account** أو **Sign In** لايف قدام الدكتورة ← أضف **Note** (تتخزن في DynamoDB) ← ارفع ملف نصي `demo.txt` (يتخزن في S3).
   - اشرح الـ Security الأربعة:
     1. **Auth:** PBKDF2-HMAC-SHA256 + random salt + HMAC-SHA256 signed token، والـ secret بيتولّد من Terraform (`random_password`) مش مكتوب في الكود.
     2. **Encryption in transit:** HTTPS (TLS 1.2+ على AWS و TLS 1.3 على Cloudflare).
     3. **Encryption at rest:** S3 بـ `AES256 (SSE-S3)` و Public Access مقفول، و DynamoDB بـ Server-Side Encryption.
     4. **Least-Privilege IAM:** افتح IAM Role في AWS Console أو في `main.tf` وورّيها إن الـ Role مسموحله فقط بالـ 2 tables والـ bucket ده بالـ ARN المحدد (مفيش `*` admin).

3. **(دقيقة 4.5–6.5) محمد محسن — Multi-Cloud + CI/CD:**
   - افتح **Cloudflare Worker URL** (أو اضغط زرار Benchmark على AWS و Cloudflare في الداشبورد) وورّيها الرد الحي من السحابتين + `edge-stats` من **Cloudflare KV**.
   - افتح **GitHub → Actions** وورّيها الـ **CI/CD Pipeline** (`.github/workflows/ci-cd.yml`) شغال أخضر: بيعمل Unit Tests + `terraform fmt` + `terraform validate` + Auto-deploy لـ Lambda.

4. **(دقيقة 6.5–9) أحمد رجب — Scalability + Monitoring + Working Alert:**
   - شغّل أمر **Locust** (أو ورّيها النتايج وشغله 30 ثانية لايف):
     ```powershell
     locust -f loadtest/locustfile.py --host <AWS_API_URL> -u 25 -r 5 -t 45s --headless
     ```
   - افتح **AWS CloudWatch Dashboard (`cloudvault-monitoring-prod`)** وورّيها:
     - `Invocations` طلعت لفوق، `Errors = 0`.
     - `ConcurrentExecutions` زادت تلقائيًا ← **ده إثبات الـ Serverless Auto-Scaling**.
   - افتح **CloudWatch Alarms** + **إيميل Gmail** وورّيها إن `cloudvault-high-traffic-alarm` اتحول لـ **In alarm** وبعت **إيميل حقيقي عبر Amazon SNS**.

---

### أهم أسئلة متوقعة من د. شيري علي وإجاباتها المختصرة

1. **ليه اخترتوا Serverless (Lambda + Workers) بدل EC2؟**
   - لأن Serverless بيدينا Auto-Scaling تلقائي، و HTTPS جاهز، و \$0 تكلفة في الـ idle/Free Tier، ومفيش صيانة للـ OS.
2. **إيه الفرق بين Service Model و Deployment Model هنا؟**
   - **Service Model:** FaaS/Serverless (Lambda & Workers) + Managed PaaS/Storage (DynamoDB, S3, KV).
   - **Deployment Model:** Public Multi-Cloud (AWS + Cloudflare).
3. **إزاي ضمنتوا Least-Privilege في IAM؟**
   - عملنا Inline Policy في Terraform بتسمح فقط بالـ actions المطلوبة (`GetItem/PutItem/Query/DeleteItem` و `GetObject/PutObject/ListBucket`) على الـ ARNs الخاصة بموارد المشروع ده فقط، بدون أي `AdministratorAccess` أو `Resource: "*"`.
4. **فين الـ Encryption at rest وإزاي نتاكد منه؟**
   - في `terraform/aws/main.tf`: مفعّلين `sse_algorithm = "AES256"` على S3 مع `block_public_acls/policy = true`، و `server_side_encryption { enabled = true }` على جداول DynamoDB.
5. **ليه مفيش Access Keys في الـ Git؟**
   - كل الأسرار (`AWS_ACCESS_KEY_ID`, `CLOUDFLARE_API_TOKEN`) بتتحط في Environment Variables أو GitHub Secrets، و `.gitignore` بيمنع رفع `.tfvars` و `.tfstate` و `.env`.
6. **إزاي الـ Alert بيشتغل؟**
   - CloudWatch بيراقب metric `Invocations` لـ Lambda؛ لما يتخطى 20 طلب في الدقيقة (زي وقت Locust)، الـ Alarm بيبعت Notification لـ Amazon SNS Topic اللي بيبعت إيميل تلقائي.
7. **إيه فائدة Multi-Cloud هنا؟**
   - تقليل Vendor Lock-in، تشغيل Edge compute قريب من المستخدم على Cloudflare مع تخزين أساسي قوي ومراقبة متكاملة على AWS، وإدارة الاتنين بنفس أداة الـ IaC (Terraform).
