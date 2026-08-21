# E-Commerce Microservices (Python / FastAPI)

Idi 4 independent microservices tho build chesina e-commerce backend. Prati service
tana own PostgreSQL database ni own chestundi ("database-per-service" pattern) mariyu
HTTP (REST) ద్వారా okati okatiki call chesukుంటాయి — idi real production systems
(Amazon, Flipkart type) lo use చేసే pattern.

Docker ఉద్దేశపూర్వకంగా వదిలేసాము — students ki manual గా, ఒక్కో service ఎలా independent గా
run avutundo అర్థం అయ్యేలా.

## Architecture

```
                        ┌──────────────────┐
                        │   Client / UI     │
                        └─────────┬─────────┘
                                  │
        ┌─────────────────────────┼─────────────────────────┐
        │                         │                         │
        ▼                         ▼                         ▼
┌───────────────┐        ┌────────────────┐        ┌────────────────┐
│ auth-service   │◄───────│ product-service │        │ order-service   │
│   :8001        │  verify│    :8002        │◄───────│    :8003        │
│                │  token │                 │  stock │                 │
│ auth_db        │        │ product_db      │  check │ order_db        │
└────────────────┘        └─────────────────┘        └────────┬────────┘
                                                                │ charge
                                                                ▼
                                                       ┌─────────────────┐
                                                       │ payment-service  │
                                                       │    :8004         │
                                                       │                  │
                                                       │ payment_db       │
                                                       │ (Stripe test)    │
                                                       └──────────────────┘
```

| Service | Port | Database | Responsibility |
|---|---|---|---|
| `auth-service` | 8001 | `auth_db` | Register/login, JWT issue & verify |
| `product-service` | 8002 | `product_db` | Catalog CRUD, stock check/reduce |
| `order-service` | 8003 | `order_db` | Cart→checkout orchestration (calls other 3) |
| `payment-service` | 8004 | `payment_db` | Stripe test-mode charge, payment records |

`order-service` ye orchestrator — ఒక్క `/orders` call, వెనుక auth verify, stock check,
Stripe charge, stock reduce — anni coordinate chestundi. Idi "orchestration" pattern
ki manchi teaching example.

## Prerequisites

- Python 3.10+
- PostgreSQL running locally (or a free instance from [Neon](https://neon.tech) / [Supabase](https://supabase.com) — students ki install avasaram లేకుండా)
- Free Stripe TEST account: https://dashboard.stripe.com/register (real card avasaram ledu, real money touch avvadu)

## 1. Databases create cheయండి

```bash
psql -U postgres -f setup_databases.sql
```

(Manual గా kuda cheయవచ్చు: `CREATE DATABASE auth_db;` ila prathi service ki.)

## 2. API Keys / Secrets

Prathi service folder లో `.env.example` undi — దాన్ని copy చేసి `.env` గా rename చేయండి, values fill చేయండి.

```bash
# prathi service lo (auth-service, product-service, order-service, payment-service)
cp .env.example .env
```

**Stripe key ఎక్కడ దొరుకుతుంది (FREE):**
1. https://dashboard.stripe.com/register → signup (card avasaram ledu)
2. Dashboard → "Test mode" toggle ON (top-right)
3. Developers → API keys → "Secret key" (`sk_test_...`) copy చేసి `payment-service/.env` లో `STRIPE_SECRET_KEY` కి పెట్టండి

`JWT_SECRET_KEY` (auth-service/.env) ఏదైనా random string పెట్టుకోవచ్చు, key avasaram ledu.

## 3. Prathi service ni separate terminal లో run cheయండి

```bash
# Terminal 1
cd auth-service
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001

# Terminal 2
cd product-service
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8002

# Terminal 3
cd order-service
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8003

# Terminal 4
cd payment-service
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8004
```

4 services run అవుతుంటే: http://localhost:8001/docs , 8002, 8003, 8004 — ప్రతి service కి
Swagger UI auto-generate అవుతుంది (FastAPI ఇచ్చే feature), అక్కడనుంచే test చేయొచ్చు.

## 4. End-to-end test flow (curl)

```bash
# 1) Register
curl -X POST http://localhost:8001/register -H "Content-Type: application/json" \
  -d '{"full_name":"Ravi Teja","email":"ravi@example.com","password":"pass123"}'

# 2) Login -> JWT token vastundi
curl -X POST http://localhost:8001/login -H "Content-Type: application/json" \
  -d '{"email":"ravi@example.com","password":"pass123"}'
# Response: {"access_token": "eyJ...", "token_type": "bearer"}

# 3) Product create cheయాలంటే is_admin=true ఉండాలి (DB లో manual గా update చేయండి
#    for demo: UPDATE users SET is_admin=true WHERE email='ravi@example.com';)
curl -X POST http://localhost:8002/products -H "Content-Type: application/json" \
  -H "Authorization: Bearer <TOKEN>" \
  -d '{"name":"Wireless Mouse","price":499,"stock":50,"category":"electronics"}'

# 4) Products chudandi (login avasaram ledu, public)
curl http://localhost:8002/products

# 5) Order place cheయండి (Stripe test token "tok_visa" = success)
curl -X POST http://localhost:8003/orders -H "Content-Type: application/json" \
  -H "Authorization: Bearer <TOKEN>" \
  -d '{"items":[{"product_id":1,"quantity":2}],"card_token":"tok_visa"}'
```

Stripe test cards & tokens full list: https://docs.stripe.com/testing

## Project structure

```
ecommerce-microservices/
├── setup_databases.sql
├── auth-service/
│   ├── app/{main,models,schemas,security,database}.py
│   ├── requirements.txt
│   └── .env.example
├── product-service/
│   ├── app/{main,models,schemas,auth_client,database}.py
│   ├── requirements.txt
│   └── .env.example
├── order-service/          # orchestrator
│   ├── app/{main,models,schemas,auth_client,clients,database}.py
│   ├── requirements.txt
│   └── .env.example
└── payment-service/
    ├── app/{main,models,schemas,database}.py
    ├── requirements.txt
    └── .env.example
```

## Students ki explain cheయాల్సిన key concepts

1. **Database per service** — prathi service తన DB మాత్రమే touch చేస్తుంది, direct గా వేరే
   service DB ని ఎప్పుడూ query చేయదు. కమ్యూనికేషన్ మొత్తం HTTP APIs ద్వారానే.
2. **Service-to-service auth** — product-service, order-service తమంతట తాముగా JWT decode
   చేయవు; auth-service కి call చేసి "ఈ token valid ఆ?" అని అడుగుతాయి (`auth_client.py` చూడండి).
   Production లో ఇది ఇంకా fast గా (shared public key తో local verify) చేయొచ్చు — advanced topic.
3. **Orchestration** — order-service ఒక్క checkout request వెనుక 3 services ని
   sequence లో call చేస్తుంది. ఇదే "Saga pattern" కి entry point — ఏదైనా step fail అయితే
   ఎలా rollback/compensate చేయాలో discuss చేయొచ్చు (e.g. payment success అయ్యి stock
   reduce fail అయితే refund చేయాలి).
4. **Independent deployability** — ప్రతి service విడిగా restart/scale/deploy చేయొచ్చు,
   ఒక service down అయినా మిగతావి పని చేస్తూనే ఉంటాయి (loose coupling).

## Next steps (students assignment ideas)

- API Gateway add చేయండి (ఒక్క port వెనుక అన్ని 4 services route చేయడానికి)
- Product-service లో image upload (S3 / local storage) add చేయండి
- Order-service లో "cancel order" + refund (Stripe refund API) add చేయండి
- Notification-service (5th microservice) add చేయండి — order placed అయ్యాక email పంపడానికి
- Rate limiting, logging, health-check aggregation add చేయండి
>>>>>>> a19af2b (ecommerce-application)
