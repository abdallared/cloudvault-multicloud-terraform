# الموسوعة الكاملة لمشروع التخرج ومنهج الحوسبة السحابية (SET 472)
## CloudVault: Multi-Cloud Serverless Architecture with Terraform (AWS + Cloudflare)

> **المقرر:** Cloud Computing (`SET 472`) — تحت إشراف **د. شيري علي (Dr. Cherry Aly)**  
> **الفريق:** عبد الله رضا (`192200212`) · فتحي أحمد (`192200211`) · محمد محسن (`192200233`) · أحمد رجب (`192200247`)  
> **الروابط الحية للمشروع:**
> - **Control Plane Dashboard (GitHub Pages):** https://abdallared.github.io/cloudvault-multicloud-terraform/dashboard.html
> - **Cloud 1 — AWS Live Workspace (HTTPS):** https://8oxvnsi5ia.execute-api.eu-north-1.amazonaws.com
> - **Cloud 2 — Cloudflare Edge Node (HTTPS):** https://cloudvault-edge.abdreda4444.workers.dev
> - **GitHub Repository & CI/CD:** https://github.com/abdallared/cloudvault-multicloud-terraform

---

## الفهرس السريع
1. [الجزء الأول: تأسيس منهج الكلاود بالكامل (كل المصطلحات من الصفر)](#1-الجزء-الأول-تأسيس-منهج-الكلاود-بالكامل)
2. [الجزء الثاني: يعني إيه IaC ويعني إيه Terraform بالتفصيل الممل؟](#2-الجزء-الثاني-يعني-إيه-iac-ويعني-إيه-terraform-بالتفصيل)
3. [الجزء الثالث: تشريح كل خدمة وتقنية استخدمناها في المشروع](#3-الجزء-الثالث-تشريح-كل-خدمة-وتقنية-في-المشروع)
4. [الجزء الرابع: ليه استخدمنا ده مكان ده؟ (المقارنات الهندسية)](#4-الجزء-الرابع-ليه-استخدمنا-ده-مكان-ده-architectural-trade-offs)
5. [الجزء الخامس: الـ Flows والـ Diagrams الكاملة للمشروع (Mermaid)](#5-الجزء-الخامس-الـ-flows-والـ-diagrams-الكاملة-للمشروع)
6. [الجزء السادس: شرح ملفات الكود سطرًا بسطر](#6-الجزء-السادس-شرح-ملفات-الكود-والربط-بينها)
7. [الجزء السابع: تحليل الأرقام الحقيقية (Load Test + Cost Estimate)](#7-الجزء-السابع-تحليل-الأرقام-الحقيقية-load-test--cost)
8. [الجزء الثامن: بنك الأسئلة والأجوبة الشامل للمناقشة (36 سؤال وإجابة)](#8-الجزء-الثامن-بنك-الأسئلة-والأجوبة-الشامل-36-سؤال)
9. [الجزء التاسع: تقسيم الشغل والسكريبت النهائي للأربعة أعضاء](#9-الجزء-التاسع-تقسيم-الشغل-والسكريبت-النهائي-للفريق)

---

## 1. الجزء الأول: تأسيس منهج الكلاود بالكامل

### 1.1 يعني إيه Cloud Computing أصلًا؟
الحوسبة السحابية هي توفير موارد الكمبيوتر (سيرفرات، قواعد بيانات، تخزين، شبكات، مراقبة) **عند الطلب عبر الإنترنت (On-Demand)** بنظام **الدفع على قد الاستخدام (Pay-as-you-go)** بدل ما تشتري سيرفرات حقيقية وتحطها في شركة (On-Premises).

**الخصائص الخمسة الأساسية للكلاود (NIST Characteristics):**
- **On-Demand Self-Service:** تقدر تنشئ سيرفر أو قاعدة بيانات في ثواني بنفسك من غير تدخل بشري من الشركة المزودة.
- **Broad Network Access:** الخدمة متاحة عبر الإنترنت من أي جهاز ومن أي مكان بـ HTTPS.
- **Resource Pooling (Multi-Tenancy):** المزود (زي AWS) عنده عتاد ضخم بيوزعه منطقيًا على ملايين العملاء مع عزل كامل للأمان.
- **Rapid Elasticity (المرونة السريعة):** الموارد بتزيد تلقائيًا وقت الضغط (Scale Out) وتقل وقت الهدوء (Scale In).
- **Measured Service:** كل طلب، وكل ميجابايت، وكل مللي ثانية محسوبة بدقة بالعداد (Metering) عشان تدفع على قد استهلاكك فقط.

---

### 1.2 نماذج الخدمة السحابية (Cloud Service Models): IaaS vs PaaS vs FaaS vs SaaS
الفرق الجوهري بينهم هو: **مين بيدير إيه؟ (Shared Responsibility Model)** — كل ما تطلع لفوق، المزود بيشيل عنك إدارة أكتر وأنت بتركز في الكود والبيزنس فقط.

```mermaid
flowchart LR
    subgraph OnPrem["1. On-Premises (أنت تدير كل شيء)"]
        O1["التطبيق والبيانات"] --> O2["Runtime & OS"] --> O3["Virtualization"] --> O4["Servers, Storage, Network"]
    end

    subgraph IaaS["2. IaaS (مثل AWS EC2)"]
        I1["أنت: التطبيق + البيانات + OS"] --> I2["المزود: السيرفرات والشبكة والـ Hypervisor"]
    end

    subgraph PaaS["3. PaaS (مثل Render / Elastic Beanstalk)"]
        P1["أنت: الكود والبيانات فقط"] --> P2["المزود: OS + Runtime + السيرفرات"]
    end

    subgraph FaaS["4. FaaS / Serverless (مشروعنا: Lambda & Workers)"]
        F1["أنت: الدالة Function والبيانات فقط"] --> F2["المزود: كل شيء + Auto-Scaling للصفر"]
    end

    subgraph SaaS["5. SaaS (مثل Gmail / GitHub)"]
        S1["أنت: مستخدم نهائي فقط"] --> S2["المزود: يدير البرنامج بالكامل"]
    end
```

| النموذج | الاختصار الكامل | معناه ببساطة | أمثلة مشهورة | علاقته بمشروعنا |
|---|---|---|---|---|
| **IaaS** | Infrastructure as a Service | بتأجر "ماكينة افتراضية فاضية" (VM) وعليك تسطيب الـ Linux و Docker والتحديثات الأمنية، وبتدفع بالساعة حتى لو مفيش زوار. | AWS EC2, Azure VMs, Google Compute Engine | **تجنبناه** لأنه بيكلف حوالي \$12.20 شهريًا حتى وهو فاضي ومحتاج إدارة يدوية. |
| **PaaS** | Platform as a Service | منصة جاهزة بترفع عليها مشروعك وهي بتشغله من غير ما تشغل بالك بالـ Linux، بس غالبًا السيرفر بيفضل شغال أو ينام بعد خمول. | AWS Elastic Beanstalk, Heroku, PythonAnywhere, Render | نستخدم خدمات تخزين مُدارة قريبة منه (**Managed Services** مثل DynamoDB و S3). |
| **FaaS / Serverless** | Function as a Service | "بدون إدارة سيرفرات": بترفع دالة كود (`lambda_handler` أو `fetch`) بتشتغل **فقط في اللحظة اللي ييجي فيها Request** وتطفي فورًا بعده! | **AWS Lambda**, **Cloudflare Workers**, Azure Functions | **العمود الفقري لمشروعنا** — تكلفة \$0 في السكون، و Auto-Scaling فوري. |
| **SaaS** | Software as a Service | برنامج جاهز بتستعمله من المتصفح بدون كتابة كود. | Gmail, GitHub, Office 365 | نستخدم **GitHub** لإدارة الكود والـ CI/CD. |

---

### 1.3 نماذج النشر السحابي (Cloud Deployment Models)

| النموذج | الشرح | مثال | هل هو في مشروعنا؟ |
|---|---|---|---|
| **Public Cloud** | بنية سحابية مملوكة لشركة عامة (AWS, Cloudflare, Azure, GCP) ومتاحة للجمهور عبر الإنترنت مع عزل منطقي لكل حساب. | AWS, Cloudflare | **نعم** — السحابتين في مشروعنا Public Clouds. |
| **Private Cloud** | سحابة مخصصة لمؤسسة واحدة فقط (بنك أو جهة حكومية) لمتطلبات رقابية صارمة. | VMware, OpenStack | لا. |
| **Hybrid Cloud** | دمج بين **Private Cloud / On-Premises** وبين **Public Cloud** متوصلين بشبكة خاصة. | داتا البنك محليًا والواجهة على AWS | لا (مهم جدًا تفرّق بينه وبين Multi-Cloud!). |
| **Multi-Cloud** | استخدام **أكتر من مزود Public Cloud مستقلين** في نفس النظام للاستفادة من نقاط قوة كل مزود وتجنب الاحتكار (**Vendor Lock-in**). | **AWS + Cloudflare** | **نعم — ده عنوان وهوية مشروعنا الأساسي!** |

> **تنبيه امتحان ومناقشة:** الدكاترة دايمًا بتسأل: *"إيه الفرق بين Hybrid Cloud و Multi-Cloud؟"*  
> - **Hybrid:** خاص (Private/On-Prem) + عام (Public).  
> - **Multi-Cloud:** سحابتين عامتين أو أكتر (Public + Public) زي **AWS + Cloudflare** في مشروعنا.

---

## 2. الجزء الثاني: يعني إيه IaC ويعني إيه Terraform بالتفصيل؟

### 2.1 يعني إيه Infrastructure as Code (IaC)؟
زمان مهندس الكلاود كان بيدخل على موقع AWS Console بالماوس ويضغط 50 زرار عشان يعمل Database و Bucket و Lambda و Permissions (**ClickOps**). الطريقة دي كارثية في المشاريع الحقيقية لأنها:
1. بطيئة وعرضة للخطأ البشري (ممكن تنسى تقفل Public Access على S3 فتسرب بيانات!).
2. مستحيل تعيد بناء نفس البيئة بالظبط مرة تانية في دقيقة.
3. مفيش ليها تاريخ تعديلات (Git History / Code Review).

**الـ IaC (البنية التحتية ككود):** إنك تكتب كل السيرفرات وقواعد البيانات والصلاحيات والتنبيهات في ملفات كود نصية (`.tf`)، وتخزنها على Git، وبأمر واحد تخلق البنية كلها أو تمسحها كلها في ثواني!

### 2.2 الفرق بين Declarative و Imperative في الـ IaC
- **Imperative (أمري — مثل Bash Scripts):** بتقول للكمبيوتر *"اعمل خطوة 1، بعدين خطوة 2، بعدين خطوة 3"*. لو شغلت السكريبت مرتين هيعمل Error ويقولك *"الـ Table موجود بالفعل!"*.
- **Declarative (تصريحي — مثل Terraform):** بتوصف **الحالة النهائية المطلوبة (Desired State)** بس! تقول لـ Terraform: *"أنا عايز جدول DynamoDB اسمه كذا و Bucket مشفر بـ AES256"*. وهو لوحده بيفهم إيه اللي موجود وإيه اللي ناقص ويرتب خطوات الإنشاء بالترتيب الصح!

### 2.3 يعني إيه Idempotency؟ (مصطلح ذهبي قدام الدكتورة!)
**Idempotency** معناها إنك لو شغلت أمر `terraform apply` **مرة أو 100 مرة** ورا بعض من غير ما تغير الكود، النتيجة واحدة ومش هيكرر الموارد ولا يعمل أخطاء — في المرة التانية هيقولك: `No changes. Your infrastructure matches the configuration.` (وشوفنا ده فعليًا لما عدلنا كود الـ UI بس: عمل `0 added, 1 changed, 0 destroyed` في 6 ثواني!).

### 2.4 يعني إيه Terraform وإزاي بيشتغل من جوه؟
**Terraform** هي أشهر أداة Open-Source من شركة **HashiCorp** لبناء البنية التحتية ككود بلغة اسمها **HCL (HashiCorp Configuration Language)**.  
**الميزة القاتلة لـ Terraform في مشروعنا:** إنها **Cloud-Agnostic (محايدة سحابيًا)**! يعني عكس **AWS CloudFormation** اللي بيشتغل على AWS بس، Terraform بيقدر يدير **AWS** و **Cloudflare** و Azure و GCP بنفس اللغة ونفس الأوامر! عشان كده هو الأداة المثالية لمشروع **Multi-Cloud**.

#### مكونات Terraform الأساسية في كودنا:
1. **Providers (`provider "aws"`, `provider "cloudflare"`):** الـ Plugins اللي بتترجم كود HCL لنداءات API حقيقية لـ AWS ولـ Cloudflare.
2. **Resources (`resource "aws_s3_bucket" "files"`):** أي عنصر سحابي حقيقي Terraform هينشئه أو يعدله أو يحذفه.
3. **Data Sources (`data "archive_file" "lambda_zip"`):** حاجة Terraform بيقرأها أو يجهزها محليًا (هنا بيضغط ملف `handler.py` في ملف `lambda_function.zip` تلقائيًا ويحسب الـ SHA-256 hash بتاعه عشان يعرف إمتى الكود اتغير!).
4. **Variables (`variables.tf`):** المدخلات المرنة (زي `aws_region = "eu-north-1"` و `alert_email` و `cloudflare_account_id`) عشان منكتبش قيم ثابتة جوه الكود.
5. **Outputs (`outputs.tf`):** المخرجات اللي Terraform بيطبعها بعد البناء (زي رابط الـ HTTPS النهائي `api_url` واسم الـ S3 bucket ورابط CloudWatch Dashboard).
6. **State File (`terraform.tfstate`):** "ذاكرة Terraform" — ملف JSON بيسجل فيه الـ IDs الحقيقية لكل مورد اتبنى في الكلاود. *(ممنوع منعا باتا يترفع على Git لأنه ممكن يحتوي على أسرار زي `APP_SECRET`، وعشان كده حاطينه في `.gitignore`)*.

#### دورة حياة أوامر Terraform الخمسة:
- `terraform init` ← يحمّل الـ Providers (`hashicorp/aws`, `cloudflare/cloudflare`).
- `terraform fmt -check` ← يتأكد إن تنسيق الكود قياسي ونظيف (بنفحصه في GitHub Actions).
- `terraform validate` ← يفحص صحة الكود والـ syntax والروابط بين الموارد قبل الاتصال بالكلاود.
- `terraform plan` ← يعمل "معاينة جافة (Dry Run)" ويقولك بالظبط إيه اللي هيتضاف (`+`) أو يتعدل (`~`) أو يتحذف (`-`) قبل ما ينفذ.
- `terraform apply` ← ينفذ الخطة فعليًا على الكلاود ويبني الـ 21 مورد في 37 ثانية!
- `terraform destroy` ← يمسح كل الموارد الـ 21 بترتيب عكسي آمن في ثواني عشان ترجع التكلفة \$0.00 مضمونة 100%.

---

## 3. الجزء الثالث: تشريح كل خدمة وتقنية في المشروع

إحنا بنينا **8 خدمات سحابية متكاملة** عبر سحابتين (**AWS** في منطقة `eu-north-1` ستوكهولم + **Cloudflare Global Edge**):

| # | الخدمة | السحابة | التصنيف | وظيفتها الدقيقة في مشروع CloudVault |
|---|---|---|---|---|
| 1 | **Amazon API Gateway (HTTP API v2)** | AWS | Networking / API | البوابة الأمامية العامة؛ بتستقبل طلبات المستخدمين عبر **HTTPS (TLS 1.2+)** وتفحص الـ CORS وتوجه الطلب لـ AWS Lambda بنظام `AWS_PROXY`. |
| 2 | **AWS Lambda** | AWS | Serverless Compute (FaaS) | العقل البرمجي؛ بيشغل `handler.py` على **Python 3.12** بذاكرة `256 MB`، وبيعمل Auto-Scaling تلقائي لعدد الـ MicroVMs المتزامنة وقت الضغط. |
| 3 | **Amazon DynamoDB** | AWS | NoSQL Database | قاعدة بيانات فائقة السرعة؛ فيها جدولين مشفرين (`cloudvault-users-prod` للمستخدمين، و `cloudvault-notes-prod` للملاحظات) بنظام `PAY_PER_REQUEST`. |
| 4 | **Amazon S3** | AWS | Object Storage | خزنة الملفات (`cloudvault-files-23c31700`)؛ مقفول عنها الوصول العام تمامًا (`PublicAccessBlock`) ومشفرة تلقائيًا بـ **`SSE-S3 (AES-256)`**. |
| 5 | **AWS IAM** | AWS | Security & Access | صلاحيات **Least-Privilege**؛ بتدي Lambda دور (`Role`) مسموحله فقط بعمليات محددة على الـ ARNs بتاعت جدولين المشروع والـ Bucket بتاعنا فقط. |
| 6 | **Amazon CloudWatch** | AWS | Observability & Monitoring | بيجمع الـ Logs والـ Metrics الحية، ويعرض **CloudWatch Dashboard**، ويشغل **2 Metric Alarms** (واحد لضغط الزيارات `>= 20 req/min` وواحد للأخطاء `>= 1`). |
| 7 | **Amazon SNS** | AWS | Pub/Sub Alerting | خدمة التنبيهات؛ أول ما الـ CloudWatch Alarm يضرب (`ALARM`)، بيبعت إيميل فوري حقيقي لصندوق البريد `abdreda4444@gmail.com`. |
| 8 | **Cloudflare Workers + Workers KV** | Cloudflare | Edge Compute & Edge KV | السحابة الثانية على حافة الشبكة العالمية (أقرب مطار/داتاسنتر للمستخدم زي `FRA` أو `MXP`)؛ بتشغل `worker.js` بـ **TLS 1.3** وتخزن إحصائيات الـ Benchmark في **Workers KV** المشفرة. |

---

### مصطلحات الأمان والتشفير الدقيقة في مشروعنا (Security Deep Dive)
الدكتورة في البند رقم 3 بتفتش على 4 ركائز أمان، وكل واحدة متطبقة عندنا بمعيار صناعي قياسي:

1. **Authentication (تسجيل الدخول — PBKDF2 + HMAC Token):**
   - **ليه مش بنخزن الباسورد كنص عادي (Plaintext) أو حتى SHA-256 عادي؟** لأن SHA-256 سريع جدًا، فلو قاعدة البيانات اتسربت يقدر المخترق يجرب مليارات الكلمات في الثانية (Brute-Force / Rainbow Tables).
   - **الحل اللي نفذناه في `handler.py`:** استخدمنا **`PBKDF2-HMAC-SHA256`** بـ **120,000 تكرار** مع **`Salt` عشوائي 16 بايت** فريد لكل مستخدم، ومقارنة زمنية ثابتة **`hmac.compare_digest`** لمنع هجمات التوقيت (**Timing Attacks**).
   - **إزاي الجلسة (Session) شغالة بدون سيرفر؟** لأن Lambda هي **Stateless** (كل طلب ممكن يروح لـ MicroVM مختلف)، بنصدر للمستخدم **Signed Bearer Token** موقع بـ `HMAC-SHA256` ومفتاح سري عشوائي طوله 40 حرف بيولده Terraform (`random_password.app_secret`) ومحمّل في Environment Variable (بدون أي باسورد أو مفتاح مكتوب في الكود!). التوكن جواه اسم المستخدم ووقت الانتهاء (`exp`).
2. **Encryption in Transit (التشفير أثناء النقل):**
   - كل الروابط (AWS API Gateway + Cloudflare Workers + GitHub Pages) شغالة **HTTPS فقط** ببروتوكول **TLS 1.2+** على AWS و **TLS 1.3** على Cloudflare، فمستحيل حد في الشبكة يتنصت على الباسورد أو الملاحظات (Man-in-the-Middle protection).
3. **Encryption at Rest (التشفير أثناء التخزين على الهاردات):**
   - في **Amazon S3:** مفعلين `aws_s3_bucket_server_side_encryption_configuration` بخوارزمية **`AES256` (`SSE-S3`)** + قافلين الـ 4 إعدادات بتوع `aws_s3_bucket_public_access_block`.
   - في **Amazon DynamoDB:** مفعلين `server_side_encryption { enabled = true }` على جدول المستخدمين وجدول الملاحظات.
   - في **Cloudflare Workers KV:** البيانات مشفرة تلقائيًا بـ `AES-256-GCM` على أقراص Cloudflare.
4. **Least-Privilege IAM (أقل صلاحية ممكنة):**
   - الـ Lambda مستحيل تمسح جدول، ومستحيل تقرأ أي Bucket تاني في حساب AWS، ومستحيل تتحكم في EC2 أو IAM! الـ Policy بتاعتها مكتوبة على **الـ ARN الدقيق** للجدولين والـ Bucket فقط:
     - DynamoDB: `GetItem`, `PutItem`, `Query`, `DeleteItem` فقط.
     - S3: `GetObject`, `PutObject`, `ListBucket` فقط.
     - CloudWatch Logs: `CreateLogStream`, `PutLogEvents` على الـ Log Group بتاعها فقط.

---

## 4. الجزء الرابع: ليه استخدمنا ده مكان ده؟ (Architectural Trade-offs)

الجدول ده هو **كنز المناقشة** — أي سؤال يبدأ بـ *"ليه اخترتوا X ومخترتوش Y؟"* إجابته النموذجية هنا:

| القرار في مشروعنا | البديل التقليدي | ليه اختيارنا أحسن هندسيًا وماليًا؟ |
|---|---|---|
| **Multi-Cloud (AWS + Cloudflare)** | سحابة واحدة (AWS فقط) | 1) تجنب احتكار المزود (**Vendor Lock-in**). 2) الجمع بين قوة خدمات AWS الخلفية (DynamoDB/S3/CloudWatch) وسرعة حافة الشبكة العالمية في Cloudflare (**300+ مدينة حول العالم**). 3) إثبات قوة Terraform في إدارة مزودين مختلفين. |
| **AWS Lambda (Serverless FaaS)** | AWS EC2 (`t3.micro` VM) | الـ EC2 بيكلف **\$12.20/شهر** (حساب الساعات + \$3.65 للـ Public IPv4) ومحتاج تسطيب Docker وتحديثات Ubuntu وإعداد Auto Scaling Group معقد. أما **Lambda** فتكلفتها **\$0.00** في الـ Free Tier (مليون طلب مجاني شهريًا)، وبتعمل Auto-Scaling فوري بدون إدارة OS! |
| **API Gateway (HTTP API v2)** | API Gateway REST v1 أو ALB | الـ ALB بيكلف لوحده حوالي **\$16+/شهر** ثابت! والـ HTTP API v2 أرخص بـ **71%** من REST API v1 وأسرع في الـ Latency وبيدعم **HTTPS** و **CORS** جاهزين من أول لحظة ومشمول في الـ Free Tier. |
| **Amazon DynamoDB (NoSQL)** | Amazon RDS (MySQL/Postgres) | الـ RDS بيدفعك بالساعة ومحتاج VPC و Subnets، ولو حطيت Lambda جوه VPC هتحتاج NAT Gateway بـ \$32/شهر! أما **DynamoDB** فهي Serverless بالكامل، زمن استجابتها أقل من 10ms، وفيها **25 GB مجانية مدى الحياة (Always Free)**. |
| **Amazon S3 للملفات** | تخزين الملفات جوه DynamoDB أو EBS | عنصر الـ DynamoDB أقصى حجم ليه **400 KB** فقط وغالي للملفات، والـ EBS مربوط بـ EC2 واحدة. أما **S3** فمصمم للملفات باعتمادية **99.999999999% (11 Nines)** وتشفير `AES-256` مدمج وتكلفة شبه صفرية. |
| **Terraform (IaC)** | AWS CloudFormation أو ClickOps | الـ ClickOps يدوي وغير قابل للتكرار؛ والـ CloudFormation مقصور على AWS فقط. أما **Terraform** فهو المعيار العالمي للـ **Multi-Cloud** ويدير AWS و Cloudflare بنفس الكود. |
| **Python Stdlib + `boto3` في Lambda** | حزم خارجية ضخمة (Flask + C extensions) | `boto3` مدمج جاهز جوه بيئة Lambda Python 3.12؛ ده خلى حجم حزمة الرفع **أقل من 15 KB**، زمن الـ Cold Start سريع جدًا، وصفر مشاكل توافق بين Windows و Linux! |
| **Cloudflare Workers (V8 Isolates)** | حاويات تقليدية على سحابة ثانية | Workers بتشتغل بـ **V8 Isolates** بدل Containers تقليدية، فزمن الـ Cold Start تقريبًا **0ms** وبتشتغل بـ TLS 1.3 من أقرب داتاسنتر للمستخدم مجانًا بدون كارت بنكي. |

---

## 5. الجزء الخامس: الـ Flows والـ Diagrams الكاملة للمشروع

### 5.1 المعمارية الكاملة للنظام (Complete Multi-Cloud Topology)

```mermaid
flowchart TB
    subgraph DevOps["طبقة الأتمتة و CI/CD"]
        DEV["المطور (Git Push)"] --> GH["GitHub Repository"]
        GH --> GHA["GitHub Actions Pipeline\n(Unit Tests + TF Fmt + TF Validate)"]
        GH --> Pages["GitHub Pages\n(Control Plane Dashboard)"]
        TF["Terraform CLI (IaC)"]
    end

    subgraph AWS["السحابة الأولى: Amazon Web Services (eu-north-1)"]
        APIGW["API Gateway HTTP API v2\n(Public HTTPS TLS 1.2+)"]
        LAMBDA["AWS Lambda (Python 3.12)\nServerless Auto-Scaling"]
        IAM["IAM Least-Privilege Role\n(Scoped to exact ARNs)"]
        DDB_U["DynamoDB: Users Table\n(PBKDF2 Hashes + SSE)"]
        DDB_N["DynamoDB: Notes Table\n(Encrypted Notes + SSE)"]
        S3["Amazon S3 Private Bucket\n(SSE-S3 AES-256 Files)"]
        CW["CloudWatch Logs, Dashboard\n& Metric Alarms (>=20 req/min)"]
        SNS["Amazon SNS Topic\n(Real-time Email Alert)"]

        APIGW --> LAMBDA
        LAMBDA -.-> IAM
        LAMBDA --> DDB_U
        LAMBDA --> DDB_N
        LAMBDA --> S3
        LAMBDA --> CW
        CW --> SNS
    end

    subgraph CF["السحابة الثانية: Cloudflare Global Edge"]
        CFW["Cloudflare Worker\n(HTTPS TLS 1.3 + Web Crypto)"]
        CFKV["Cloudflare Workers KV\n(Encrypted Edge Storage)"]
        CFW --> CFKV
    end

    subgraph Clients["المستخدمون واختبار الضغط"]
        USER["متصفح المستخدم"]
        LOAD["Load Tester (20 Concurrent Users)\nLocust & Python ThreadPool"]
    end

    TF -->|terraform/aws| AWS
    TF -->|terraform/cloudflare| CF
    SNS -->|Alert Email| EMAIL["Gmail Inbox\nabdreda4444@gmail.com"]
    USER -->|HTTPS| Pages
    USER -->|HTTPS| APIGW
    USER -->|HTTPS| CFW
    LOAD -->|501 HTTPS Reqs| APIGW
    LOAD -->|HTTPS Reqs| CFW
```

---

### 5.2 مسار الـ CI/CD والـ Terraform Provisioning Flow

```mermaid
sequenceDiagram
    actor Dev as Developer
    participant Git as GitHub Repo
    participant CI as GitHub Actions (Ubuntu)
    participant Pages as GitHub Pages
    participant TF as Terraform IaC
    participant AWS as AWS Cloud (21 Resources)
    participant CF as Cloudflare Edge

    Dev->>Git: git push origin main
    par Automated Verification & Dashboard Deploy
        Git->>CI: Trigger Multi-Cloud CI/CD Pipeline
        CI->>CI: Run 7 Python Unit Tests (unittest)
        CI->>CI: terraform fmt -check (AWS & Cloudflare)
        CI->>CI: terraform init -backend=false & validate
        CI->>CI: Package lambda_function.zip artifact
    and Static Control Plane Hosting
        Git->>Pages: Deploy updated dashboard.html over HTTPS
    end
    Dev->>TF: terraform apply
    TF->>AWS: Provision API GW, Lambda, 2x DynamoDB, S3, IAM, CW, SNS
    AWS-->>TF: Return HTTPS api_url & CloudWatch Dashboard URL
    TF->>CF: Provision Worker Script + Workers KV Binding
    CF-->>TF: Return HTTPS workers.dev URL
```

---

### 5.3 مسار الأمان، تسجيل الدخول، وتخزين البيانات المشفرة (Auth & Data Flow)

```mermaid
sequenceDiagram
    actor U as User Browser
    participant GW as API Gateway (HTTPS)
    participant L as AWS Lambda (handler.py)
    participant DU as DynamoDB (Users)
    participant DN as DynamoDB (Notes)
    participant S3 as Amazon S3 (Private AES-256)

    Note over U,DU: 1) إنشاء حساب جديد (Registration)
    U->>GW: POST /api/register {username, password}
    GW->>L: Forward HTTPS Payload v2.0
    L->>L: Generate 16-byte random Salt + 120,000x PBKDF2-SHA256
    L->>DU: PutItem (Condition: attribute_not_exists(username))
    L->>L: Sign HMAC-SHA256 Token with APP_SECRET + exp
    L-->>U: 201 Created {token}

    Note over U,DN: 2) حفظ ملاحظة محمية (Authenticated DynamoDB Write)
    U->>GW: POST /api/notes (Header: Authorization: Bearer token)
    GW->>L: Forward Request
    L->>L: Verify HMAC Signature & Expiration (compare_digest)
    L->>DN: PutItem {username, note_id, title, content} (Encrypted SSE)
    L-->>U: 201 Created

    Note over U,S3: 3) رفع وفحص ملف مشفر (Encrypted S3 File Vault)
    U->>GW: POST /api/files {filename, content} + Bearer token
    GW->>L: Verify Token & Sanitize Filename
    L->>S3: PutObject (Key: username/filename, ServerSideEncryption: AES256)
    S3-->>L: Stored Encrypted at Rest
    L-->>U: 201 Created
```

---

### 5.4 مسار التوسع التلقائي، اختبار الضغط، وإطلاق جرس الإنذار (Scalability & Alert Flow)

```mermaid
sequenceDiagram
    participant LT as Load Tester (20 Users)
    participant GW as AWS API Gateway
    participant L as AWS Lambda Auto-Scaler
    participant CW as CloudWatch Metrics & Alarm
    participant SNS as Amazon SNS Topic
    actor Mail as Team Email Inbox

    LT->>GW: Send 501 concurrent HTTPS requests (/health & /api/benchmark)
    GW->>L: Burst concurrent invocations
    L->>L: Automatically spin up multiple concurrent Python 3.12 microVMs
    L-->>LT: 501 / 501 responses (200 OK, 0% errors, 32.30 req/s)
    L->>CW: Emit Invocations (64/min), Duration, ConcurrentExecutions, Errors (0)
    CW->>CW: Evaluate cloudvault-high-traffic-alarm (64.0 >= Threshold 20.0)
    CW->>SNS: Transition state OK -> ALARM & publish notification
    SNS->>Mail: Deliver live Alert Email to abdreda4444@gmail.com
```

---

### 5.5 دورة حالات جرس الإنذار في CloudWatch (Alarm State Machine)

```mermaid
stateDiagram-v2
    [*] --> OK: الموارد هادئة (أقل من 20 طلب في الدقيقة)
    OK --> ALARM: اختبار الضغط تخطى الحد (64 >= 20 طلب/دقيقة)
    ALARM --> OK: انتهاء الضغط وعودة المعدل للطبيعي
    OK --> INSUFFICIENT_DATA: لا توجد بيانات كافية
    INSUFFICIENT_DATA --> OK: treat_missing_data is notBreaching
```

---

## 6. الجزء السادس: شرح ملفات الكود والربط بينها

```text
multicloud-terraform/
├── aws-app/
│   └── handler.py                 # تطبيق AWS Lambda الكامل (Auth + Notes + S3 + Benchmark + Web UI)
├── cloudflare-app/
│   └── worker.js                  # تطبيق Cloudflare Edge Worker + KV + واجهة Telemetry
├── terraform/
│   ├── aws/
│   │   ├── main.tf                # بناء الـ 21 مورد على AWS (DynamoDB, S3, IAM, Lambda, API GW, CW, SNS)
│   │   ├── variables.tf           # متغيرات المنطقة، الإيميل، ورابط Cloudflare
│   │   └── outputs.tf             # طباعة الروابط الحية بعد البناء
│   └── cloudflare/
│       ├── main.tf                # بناء Cloudflare Worker + KV Namespace
│       ├── variables.tf           # Account ID واسم الـ Subdomain
│       └── outputs.tf             # رابط workers.dev النهائي
├── .github/workflows/
│   └── ci-cd.yml                  # خط الأتمتة (Unit Tests + TF Fmt + TF Validate + Artifact Zip)
├── loadtest/
│   ├── locustfile.py              # سيناريو اختبار الضغط بـ Locust
│   └── run_loadtest.py            # أداة اختبار الضغط المتزامن بـ Python (20+ مستخدم متزامن + CSV)
├── results/
│   ├── aws_loadtest.csv           # النتائج الخام المسجلة لـ 501 طلب على AWS
│   └── cloudflare_loadtest.csv    # النتائج الخام المسجلة على Cloudflare
├── tests/
│   └── test_handler.py            # 7 اختبارات آلية (Unit Tests) للأمان والـ Endpoints
├── DESIGN.md                      # توثيق نظام التصميم الموحد
├── dashboard.html                 # لوحة التحكم والمراقبة المنشورة على GitHub Pages
├── REPORT.md                      # التقرير الهندسي الرسمي باللغة الإنجليزية
└── DEFENSE_SCRIPT_AR.md           # سكريبت العرض التقديمي المختصر
```

---

## 7. الجزء السابع: تحليل الأرقام الحقيقية (Load Test & Cost)

### 7.1 نتائج اختبار الضغط الحقيقي (20 مستخدم متزامن لمدة 15 ثانية)
كل طلب Benchmark بينفذ **20,000 عملية تشفير SHA-256 متتالية** لقياس قدرة المعالج الفعلية تحت الضغط:

| المقياس (Metric) | AWS Lambda (`256 MB`, `eu-north-1`) | Cloudflare Workers (`Free Edge`) | التفسير الهندسي الدقيق (تقوله للدكتورة بثقة!) |
|---|---:|---:|---|
| **إجمالي الطلبات الناجحة** | **501 طلب** | 36 طلب | AWS عالجت **13.9 ضعف** عدد الطلبات في نفس الوقت لأن كل MicroVM ليها معالج مستقل. |
| **نسبة الأخطاء (Error Rate)** | **0.0%** | **0.0%** | **اعتمادية 100%** على السحابتين — ولا طلب واحد فشل! |
| **الـ Throughput** | **32.30 req/s** | 1.96 req/s | AWS Lambda توسعت أفقيًا تلقائيًا بدون طوابير انتظار. |
| **أقل زمن استجابة (Min)** | **250.52 ms** | 298.70 ms | في الطلب الفردي الخفيف السحابتين سريعتين جدًا ومتقاربتين. |
| **متوسط الاستجابة (Avg)** | **352.04 ms** | 8,868.52 ms | باقة Cloudflare المجانية بتفرض سقف `10 ms CPU time` لكل طلب، فلما بنضغطها بـ 20,000 حلقة SHA-256 بتعمل Throttling لحماية الـ Edge. |
| **زمن P95 (Tail Latency)** | **507.46 ms** | 15,702.15 ms | **الاستنتاج المعماري:** AWS مثالية للشغل الحسابي الثقيل وقواعد البيانات، بينما Cloudflare Workers مثالية للـ Edge Routing والـ Caching السريع (KV) قرب المستخدم! |

> **يعني إيه P95 Latency؟** يعني **95% من المستخدمين** خلصت طلباتهم في زمن **أقل من أو يساوي 507.46ms** (وفقط أبطأ 5% خدوا وقت أعلى). المهندسين بيستخدموا P95 بدل المتوسط بس، لأن المتوسط ممكن يخبي البطء المفاجئ (Spikes).

### 7.2 تحليل التكلفة المالية (Cost Estimate)
- **تكلفة التشغيل الحالية والديمو:** **\$0.00 شهريًا** (كل الـ 8 خدمات داخل حدود الـ Free Tier المجاني تمامًا).
- **تقدير الإنتاج الحقيقي (عند 100,000 طلب شهريًا):** حوالي **\$0.47 شهريًا** فقط! (مقارنة بـ **\$12.20 شهريًا** لو كنا استخدمنا سيرفر EC2 `t3.micro` واحد شغال 24 ساعة بـ Public IPv4، يعني وفرنا **أكتر من 96% من التكلفة** مع أداء وتوسع وأمان أعلى!).

---

## 8. الجزء الثامن: بنك الأسئلة والأجوبة الشامل (36 سؤال وإجابة نموذجية)

### أولًا: أسئلة مفاهيم الكلاود والمعمارية
1. **س: إيه هو الـ Service Model والـ Deployment Model لمشروعكم؟**
   - **ج:** الـ Service Model هو **Serverless / FaaS** (AWS Lambda + Cloudflare Workers) مع **Managed Storage/DBaaS** (DynamoDB + S3 + Workers KV). والـ Deployment Model هو **Public Multi-Cloud** (نشر عام عبر سحابتين مستقلتين: AWS و Cloudflare).
2. **س: ليه اخترتوا Multi-Cloud؟ مش سحابة واحدة كانت كفاية؟**
   - **ج:** عشان 3 أسباب هندسية: (1) منع الـ **Vendor Lock-in**، (2) توظيف كل سحابة في نقطة قوتها (AWS للحوسبة الثقيلة والتخزين المشفر والمراقبة، و Cloudflare للحوسبة الطرفية Edge القريبة جغرافيًا من المستخدم)، (3) إثبات إن Terraform بيقدر يوحد إدارة سحابتين مختلفتين بنفس سير العمل.
3. **س: إيه الفرق بين Hybrid Cloud و Multi-Cloud؟**
   - **ج:** الـ Hybrid بيربط بيئة خاصة (On-Premises / Private) بسحابة عامة (Public). أما الـ Multi-Cloud فبيستخدم أكتر من سحابة عامة (Public + Public) زي AWS و Cloudflare عندنا.
4. **س: ليه استخدمتوا Serverless (Lambda) بدل EC2؟**
   - **ج:** لأن EC2 بيكلف بالساعة حتى لو مفيش زوار (حوالي \$12.20/شهر مع سعر الـ IPv4) ومحتاج إدارة نظام تشغيل وإعداد Auto Scaling Group معقد. أما Lambda فتكلفتها \$0 في السكون، وبتعمل Auto-Scaling تلقائي بالطلب، ومؤمنة خلف API Gateway بـ HTTPS جاهز.
5. **س: إمتى يكون EC2 أحسن من Lambda؟ (سؤال ذكاء من الدكتورة!)**
   - **ج:** لو عندنا تطبيق شغال بضغط ثابت ومستمر 24/7 بدون توقف، أو عمليات بتاخد وقت أطول من **15 دقيقة** (لأن أقصى Timeout لـ AWS Lambda هو 15 دقيقة)، أو تطبيقات محتاجة GPU مخصص.

### ثانيًا: أسئلة Terraform و IaC
6. **س: يعني إيه Infrastructure as Code وإيه فائدتها؟**
   - **ج:** كتابة البنية السحابية كلها في ملفات كود بدل الإعداد اليدوي بالماوس؛ فائدتها السرعة، منع الخطأ البشري، توحيد البيئات، ومراجعة التغييرات عبر Git.
7. **س: ليه استخدمتوا Terraform مش AWS CloudFormation؟**
   - **ج:** لأن CloudFormation بيشتغل على AWS بس، بينما مشروعنا **Multi-Cloud** فاحتجنا أداة Cloud-Agnostic تدير AWS و Cloudflare مع بعض بنفس اللغة (HCL).
8. **س: يعني إيه Terraform هو Declarative و Idempotent؟**
   - **ج:** **Declarative** يعني بنوصف الحالة النهائية المطلوبة مش خطوات التنفيذ. **Idempotent** يعني لو شغلنا `terraform apply` عشر مرات بدون تغيير الكود مش هيكرر الموارد ولا يعمل أخطاء، هيطابق الحالة الحالية مع المطلوبة فقط.
9. **س: إيه وظيفة ملف `terraform.tfstate`؟ وليه مش مرفوع على GitHub؟**
   - **ج:** هو الملف اللي Terraform بيحفظ فيه خريطة الموارد الحقيقية اللي اتبنت والـ IDs بتاعتها. ومش بنرفعه على GitHub أبدًا (محطوط في `.gitignore`) لأنه بيحتوي على بيانات حساسة زي `APP_SECRET`، وفي الفرق الكبيرة بيتخزن مشفر في Remote Backend زي S3.
10. **س: إزاي Terraform بيعرف إن كود Python في `handler.py` اتغير فيرفع نسخة جديدة لـ Lambda؟**
    - **ج:** عن طريق `data "archive_file" "lambda_zip"` وخاصية `source_code_hash = data.archive_file.lambda_zip.output_base64sha256`؛ أول ما نعدل حرف في `handler.py` الـ Hash بيتغير فـ Terraform يحدث كود Lambda تلقائيًا في 6 ثواني بدون المساس بباقي الـ 20 مورد!
11. **س: ليه استخدمتوا `random_id` في اسم الـ S3 Bucket؟**
    - **ج:** لأن أسماء S3 Buckets لازم تكون **فريدة عالميًا (Globally Unique)** على مستوى كل حسابات AWS في العالم، فـ `random_id` بيولد لاحقة عشوائية (`23c31700`) تضمن عدم تعارض الاسم أبدًا.

### ثالثًا: أسئلة الأمان و IAM (Security Criterion — 1.5 درجة)
12. **س: إزاي طبقتوا الـ Authentication (تسجيل الدخول) في المشروع؟**
    - **ج:** المستخدم بيسجل بـ `/api/register`؛ بنولد `Salt` عشوائي 16 بايت ونشفر الباسورد بـ `PBKDF2-HMAC-SHA256` بعدد 120,000 دورة ونحفظ الـ Hash في DynamoDB. وعند الدخول بـ `/api/login` نصدر توكن موقع بـ `HMAC-SHA256` ليه وقت صلاحية (`exp`) بيتبعت في هيدر `Authorization: Bearer`.
13. **س: إزاي منعتوا إن مستخدمين يسجلوا بنفس الـ Username؟**
    - **ج:** استخدمنا خاصية **`ConditionExpression="attribute_not_exists(username)"`** في DynamoDB `put_item`، فلو الاسم موجود بترجع `409 Conflict` ذريًا (Atomically) بدون Race Condition.
14. **س: فين الـ Encryption in Transit وفين الـ Encryption at Rest؟**
    - **ج:** **In Transit:** كل الاتصالات مشفرة بـ HTTPS (TLS 1.2+ على AWS API Gateway و TLS 1.3 على Cloudflare). **At Rest:** ملفات S3 مشفرة بـ `SSE-S3 (AES-256)`، وجداول DynamoDB مشفرة بـ Server-Side Encryption، و Cloudflare KV مشفرة بـ `AES-256`.
15. **س: إزاي ضمنتوا إن مفيش حد يفتح ملفات الـ S3 من بره التطبيق مباشرة؟**
    - **ج:** فعلنا الـ 4 قيود في `aws_s3_bucket_public_access_block` (`block_public_acls`, `block_public_policy`, `ignore_public_acls`, `restrict_public_buckets = true`)، فمفيش أي وصول للـ Bucket غير عن طريق Lambda بعد التحقق من توكن المستخدم، وكل مستخدم معزول جوه مساره `username/filename` مع `os.path.basename` لمنع ثغرة Path Traversal!
16. **س: اشرحلي الـ Least-Privilege IAM Policy اللي كتبتوها.**
    - **ج:** أنشأنا IAM Role مخصص لـ Lambda فيه Inline Policy بتمنح فقط العمليات الضرورية (`GetItem/PutItem/Query/DeleteItem` على DynamoDB، و `GetObject/PutObject/ListBucket` على S3، وكتابة اللوجز في CloudWatch) ومحددة بالـ **ARN الدقيق** لكل مورد، بدون أي `Action: "*"` أو `Resource: "*"`.
17. **س: هل فيه أي Access Keys أو باسوردات في الكود أو في Git؟**
    - **ج:** صفر! عملنا فحص كامل لتاريخ Git؛ مفاتيح السحابة في متغيرات البيئة فقط، ومفتاح توقيع التوكن `APP_SECRET` بيتولد تلقائيًا بـ `random_password` في Terraform، و `.gitignore` بيمنع رفع أي ملفات مفاتيح أو `.tfstate` أو `.tfvars`.

### رابعًا: أسئلة الخدمات السحابية (DynamoDB, S3, API Gateway, Cloudflare)
18. **س: ليه جدول الملاحظات `notes` فيه مفتاحين (`hash_key` و `range_key`) بينما جدول المستخدمين `users` فيه مفتاح واحد؟**
    - **ج:** جدول `users` بيحتاج `username` بس كمفتاح أساسي (Partition Key). أما في `notes` فالمستخدم الواحد عنده ملاحظات كتير، فخلينا `username` هو الـ Partition Key و `note_id` هو الـ Sort/Range Key عشان نقدر نجيب كل ملاحظات مستخدم معين باستعلام `Query` فائق السرعة وبأقل تكلفة بدل `Scan`!
19. **س: إيه الفرق بين `Query` و `Scan` في DynamoDB؟**
    - **ج:** `Query` بيروح مباشرة للـ Partition بتاع المستخدم بالمفتاح الأساسي فبيكون سريع جدًا ورخيص، أما `Scan` فبيقرأ الجدول كله سطر سطر وده بطيء ومكلف — وإحنا استخدمنا `Query`.
20. **س: يعني إيه `PAY_PER_REQUEST` في DynamoDB؟**
    - **ج:** يعني On-Demand Capacity Mode — مش بنحجز قدرة قراءة/كتابة ثابتة بالساعة، بل DynamoDB بتتوسع تلقائيًا وبتحاسبنا على الطلب الفعلي فقط (ومجانية ضمن الـ Free Tier).
21. **س: إيه دور CORS اللي ضفتوها في API Gateway و Lambda و Cloudflare؟**
    - **ج:** لأن الداشبورد مرفوع على نطاق `abdallared.github.io` والـ APIs على نطاقات `amazonaws.com` و `workers.dev`، المتصفح بيمنع الطلبات العابرة للنطاقات إلا لو السيرفر رد بهيدرات **CORS (`Access-Control-Allow-Origin`)** وتعامل مع طلبات الفحص المسبق `OPTIONS`.
22. **س: إزاي رابط Cloudflare الواحد بيعرض صفحة ويب جميلة في المتصفح ويرجع JSON صافي في الكود؟**
    - **ج:** عن طريق **HTTP Content Negotiation**: الـ Worker بيفحص هيدر `Accept`؛ لو المتصفح باعت `Accept: text/html` بيرندر واجهة الـ Edge Telemetry، ولو أداة اختبار أو API باعتة `Accept: application/json` (أو `?format=json`) بيرجع JSON صافي!

### خامسًا: أسئلة التوسع، اختبار الضغط، والمراقبة والتنبيهات
23. **س: إزاي أثبتوا الـ Scalability عمليًا؟**
    - **ج:** شغلنا اختبار ضغط متزامن بـ **20 مستخدم متزامن** نفذوا **501 طلب HTTPS** في 15.5 ثانية على مسارات `/health` و `/api/benchmark`؛ AWS Lambda رفعت عدد الـ `ConcurrentExecutions` تلقائيًا وحققت **32.30 طلب/ثانية** بنسبة أخطاء **0%**.
24. **س: ليه استخدمتوا عملية SHA-256 في `/api/benchmark`؟**
    - **ج:** لأنها عملية **CPU-Bound** صرفة بتختبر قدرة المعالج والتوسع تحت حمل حسابي حقيقي، مش مجرد إرجاع نص ثابت.
25. **س: ليه AWS جابت 32.30 req/s بينما Cloudflare جابت 1.96 req/s في نفس الاختبار؟**
    - **ج:** لأن الباقة المجانية في Cloudflare Workers مصممة للمهام الطرفية الخفيفة وبتحط سقف `10ms` لوقت الـ CPU لكل طلب، فلما بنشغل 20,000 دورة SHA-256 بتعمل Throttling، بينما AWS Lambda بذاكرة 256MB مخصصة للحوسبة الخلفية الثقيلة ففتحت MicroVMs متوازية بدون تقييد.
26. **س: إيه اللي موجود جوه CloudWatch Dashboard بتاعكم؟**
    - **ج:** 4 لوحات قياس (Widgets) اتبنت بـ Terraform: (1) عدد الاستدعاءات والأخطاء `Invocations & Errors`، (2) إثبات التوسع التلقائي `ConcurrentExecutions`، (3) زمن التنفيذ المتوسط والـ P95 `Duration`، (4) طلبات وزمن استجابة `API Gateway`.
27. **س: اشرحلي إزاي الـ Working Alert بيشتغل بالظبط؟**
    - **ج:** عملنا `aws_cloudwatch_metric_alarm` بيراقب `Invocations` لدالة Lambda كل 60 ثانية؛ أول ما المجموع يوصل لـ **20 طلب أو أكتر في الدقيقة** (وفي اختبارنا وصل **64**)، الـ Alarm بيتحول لحالة `ALARM` ويبعت رسالة لـ **Amazon SNS Topic** اللي بيبعت إيميل فوري مؤكد (`Confirmed`) لبريدنا.

### سادسًا: أسئلة الـ CI/CD والأتمتة والتكلفة
28. **س: إيه اللي بيحصل تلقائيًا لما أي واحد في الفريق يعمل `git push`؟**
    - **ج:** بيشتغل خطين على GitHub Actions: (1) **Multi-Cloud CI/CD Pipeline** اللي بيشغل 7 اختبارات `unittest` لـ Python، ويتحقق من تنسيق الكود بـ `terraform fmt -check`، ويتحقق من سلامة البنية بـ `terraform validate` لـ AWS و Cloudflare، ويجهز حزمة `lambda_function.zip` وينشرها؛ (2) **GitHub Pages** بينشر أي تحديث في `dashboard.html`.
29. **س: لو حبينا نمسح المشروع كله بعد المناقشة عشان منتحاسبش على أي فلوس، نعمل إيه؟**
    - **ج:** أمر واحد فقط: `terraform destroy` — بيمسح الـ 21 مورد بالكامل بالترتيب الصحيح (حتى الـ S3 Bucket لأنه مضبوط على `force_destroy = true`).
30. **س: ليه التكلفة وقت الديمو \$0.00؟ ولو المشروع كبر لـ 100 ألف زيارة في الشهر هيكلف كام؟**
    - **ج:** \$0.00 لأن كل خدماتنا Serverless داخل حدود الـ Free Tier (مليون طلب Lambda و API Gateway، و 25GB DynamoDB، و 5GB S3، و 100 ألف طلب يوميًا على Cloudflare). وعند 100 ألف طلب شهريًا بعد انتهاء سنة الـ Free Tier الأولى هيكلف حوالي **\$0.47 فقط في الشهر**!

---

## 9. الجزء التاسع: تقسيم الشغل والسكريبت النهائي للفريق (10 دقائق)

> **قاعدة د. شيري في الفورم (Section D):** العرض كله أقصاه **10 دقائق**، وكل عضو لازم يشرح الجزء بتاعه بنفسه ويجاوب على سؤاله الفردي. التقسيمة دي متوازنة بالثانية بحيث كل واحد فيكم فاهم جزؤه بنسبة 100%:

---

### العضو الأول: عبد الله رضا (`192200212`) — قائد الفريق ومهندس المعمارية و Terraform IaC
- **الملفات المسؤول عنها:** `terraform/aws/main.tf` · `terraform/aws/variables.tf` · `terraform/aws/outputs.tf` · `terraform/cloudflare/main.tf` · `REPORT.md`
- **الوقت:** الدقيقة `0:00` إلى `2:30` (دقيقتين ونص)
- **تعمل إيه على الشاشة:** افتح `dashboard.html` على رسمة الـ **Architecture Schematic** ثم افتح `terraform/aws/main.tf`.
- **السكريبت اللي تقوله:**
  > *"صباح الخير يا دكتورة، مشروعنا هو **CloudVault: Multi-Cloud Serverless Infrastructure with Terraform**. هدفنا كان بناء تطبيق سحابي آمن بالكامل عبر سحابتين عامتين مستقلتين: **AWS** كسحابة أساسية للحوسبة وقواعد البيانات والتخزين المشفر والمراقبة، و **Cloudflare Global Edge** كسحابة طرفية ثانية، مع إدارة البنية التحتية بالكامل ككود باستخدام **Terraform**. اخترنا نموذج **Serverless FaaS** بدل الـ VMs التقليدية عشان نحقق Auto-Scaling تلقائي وتكلفة تشغيل **\$0.00** في الـ Free Tier (وحوالي \$0.47 فقط لكل 100 ألف طلب شهريًا بدل \$12.20 على EC2). بملف Terraform واحد قدرنا نبني 21 مورد سحابي و 8 خدمات متكاملة بأمر `terraform apply` في 37 ثانية بشكل Declarative و Idempotent."*
- **أهم سؤال متوقع ليك:** *"ليه Terraform مش CloudFormation؟ وإزاي بتحمي ملف الـ State؟"* (راجع سؤال 7 و 9 فوق).

---

### العضو الثاني: فتحي أحمد (`192200211`) — مهندس الـ Serverless Backend والأمان والـ IAM
- **الملفات المسؤول عنها:** `aws-app/handler.py` (الـ Auth والـ Security) · جزء `aws_iam_role` و `aws_s3_bucket_server_side_encryption` في `terraform/aws/main.tf`
- **الوقت:** الدقيقة `2:30` إلى `5:00` (دقيقتين ونص)
- **تعمل إيه على الشاشة:** افتح موقع **AWS Workspace** الحي (`https://8oxvnsi5ia.execute-api.eu-north-1.amazonaws.com`) ← سجل مستخدم جديد أو ادخل ← ورّي الدكتورة قفل الـ **HTTPS** والـ IAM Policy.
- **السكريبت اللي تقوله:**
  > *"أنا فتحي، اشتغلت على الـ Serverless Backend وتأمين النظام بالكامل على 4 مستويات: أولًا **Authentication**: بنينا نظام تسجيل ودخول بيشفر الباسورد بـ **PBKDF2-HMAC-SHA256** بـ 120 ألف دورة مع Salt عشوائي لكل مستخدم، وبيصدر توكن جلسة موقع بـ **HMAC-SHA256** باستخدام مفتاح سري بيولده Terraform في متغيرات البيئة بدون أي أسرار في الكود. ثانيًا **Encryption in Transit**: كل الروابط محمية بـ HTTPS TLS 1.2 و 1.3. ثالثًا **Encryption at Rest**: فعلنا تشفير `SSE-S3 AES-256` مع إغلاق كامل للـ Public Access على S3، وتشفير Server-Side على DynamoDB. رابعًا **Least-Privilege IAM**: الـ Lambda بتشتغل بـ IAM Role مقيد بالـ ARNs الدقيقة لجدولين المشروع والـ Bucket بتاعنا فقط بدون أي صلاحيات زيادة."*
- **أهم سؤال متوقع ليك:** *"ليه استخدمت PBKDF2 مش SHA-256 عادي؟ وإيه الصلاحيات اللي واخدها الـ IAM Role بالظبط؟"* (راجع سؤال 12 و 15 و 16 فوق).

---

### العضو الثالث: محمد محسن (`192200233`) — مهندس تكامل البيانات (DynamoDB/S3/Cloudflare KV) والـ CI/CD
- **الملفات المسؤول عنها:** عمليات DynamoDB و S3 في `handler.py` · `cloudflare-app/worker.js` · `.github/workflows/ci-cd.yml` · `tests/test_handler.py` · `dashboard.html`
- **الوقت:** الدقيقة `5:00` إلى `7:30` (دقيقتين ونص)
- **تعمل إيه على الشاشة:** جوه تطبيق AWS احفظ **Note** جديدة وارفع **ملف نصي** واضغط **Inspect** عشان توريها نافذة التشفير `AES-256` ← افتح صفحة **Cloudflare Edge** (`https://cloudvault-edge.abdreda4444.workers.dev`) واضغط Benchmark ← افتح تبويب **GitHub Actions** الأخضر.
- **السكريبت اللي تقوله:**
  > *"أنا محمد، اشتغلت على تكامل خدمات التخزين عبر السحابتين وأتمتة الـ CI/CD. على AWS ربطنا التطبيق بجدولين في **Amazon DynamoDB** باستخدام Partition Key `username` و Sort Key `note_id` لاستعلامات `Query` سريعة، وبخزنة ملفات خاصة في **Amazon S3** لكل مستخدم في مساره المعزول. وعلى السحابة الثانية بنينا **Cloudflare Edge Worker** مربوط بـ **Workers KV** لتشغيل الـ Benchmark على حافة الشبكة العالمية وحفظ الإحصائيات مع دعم Content Negotiation. وللأتمتة بنينا **GitHub Actions CI/CD Pipeline** بيشتغل مع كل `git push`، ينفذ 7 اختبارات `unittest`، ويتحقق من `terraform fmt` و `terraform validate` للسحابتين، ويجهز حزمة النشر وينشر الداشبورد على GitHub Pages."*
- **أهم سؤال متوقع ليك:** *"ليه خزنتوا الملاحظات في DynamoDB والملفات في S3؟ وإيه اللي بيعمله الـ GitHub Actions بالظبط؟"* (راجع سؤال 18 و 19 و 28 فوق).

---

### العضو الرابع: أحمد رجب (`192200247`) — مهندس الـ Scalability واختبار الضغط والمراقبة والتنبيهات
- **الملفات المسؤول عنها:** `loadtest/locustfile.py` · `loadtest/run_loadtest.py` · `results/*.csv` · جزء `aws_cloudwatch_dashboard` و `aws_cloudwatch_metric_alarm` و `aws_sns_topic` في `terraform/aws/main.tf`
- **الوقت:** الدقيقة `7:30` إلى `9:30` (دقيقتين)
- **تعمل إيه على الشاشة:** ورّي جدول المقارنة والـ Live Console في `dashboard.html` ← افتح **AWS CloudWatch Dashboard (`cloudvault-monitoring-prod`)** ← افتح **CloudWatch Alarms** وإيميل **AWS SNS Alert** في Gmail.
- **السكريبت اللي تقوله:**
  > *"أنا أحمد، اشتغلت على إثبات الـ Scalability باختبارات الضغط وبناء نظام المراقبة والتنبيهات. اختبرنا السحابتين بـ **20 مستخدم متزامن** بينفذوا 20 ألف عملية SHA-256 في الطلب؛ AWS Lambda عملت Auto-Scaling فوري للـ MicroVMs المتزامنة وعالجت **501 طلب** بمعدل **32.30 طلب/ثانية** ومتوسط استجابة **352ms** و P95 **507ms** بنسبة أخطاء **0%**، متفوقة في الأحمال الحسابية الثقيلة على باقة Cloudflare الطرفية المجانية المقيدة بـ 10ms CPU. وبنينا بـ Terraform لوحة **CloudWatch Dashboard** بتراقب الـ Invocations والـ ConcurrentExecutions والـ P95 Latency، مع **CloudWatch Alarm** متوصل بـ **Amazon SNS**؛ أول ما الطلبات تخطت 20 طلب في الدقيقة (وصلت 64 في الاختبار)، الإنذار اتحول لحالة `ALARM` وبعت إيميل تنبيه فوري لبريد الفريق."*
- **أهم سؤال متوقع ليك:** *"يعني إيه P95 Latency؟ وإزاي الإنذار عرف يبعتلكم إيميل وقت الضغط؟"* (راجع سؤال 23 و 25 و 26 و 27 فوق).

---

### قائمة فحص سريعة صباح المناقشة (5 دقائق قبل الدخول للدكتورة)
1. افتح الـ **5 تابات** دول جاهزين في المتصفح:
   - التاب 1: **Control Plane Dashboard** (`https://abdallared.github.io/cloudvault-multicloud-terraform/dashboard.html`)
   - التاب 2: **AWS CloudVault Workspace** (`https://8oxvnsi5ia.execute-api.eu-north-1.amazonaws.com`)
   - التاب 3: **Cloudflare Edge Node** (`https://cloudvault-edge.abdreda4444.workers.dev`)
   - التاب 4: **GitHub Repo & Green Actions** (`https://github.com/abdallared/cloudvault-multicloud-terraform/actions`)
   - التاب 5: **AWS CloudWatch Dashboard** + **Gmail SNS Alert Email**
2. اضغط زرار `Probe /health` في الداشبورد مرة قبل الدخول بـ 3 دقائق عشان الـ Lambda تبقى **Warm** وترد في أقل من 200ms قدام الدكتورة!
