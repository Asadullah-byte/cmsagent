<!-- markdownlint-disable MD033 -->

<h1 align="center">CMS Agent</h1>

<p align="center">
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python"></a>
  <a href="https://fastapi.tiangolo.com/"><img src="https://img.shields.io/badge/FastAPI-API-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI"></a>
  <a href="https://www.postgresql.org/"><img src="https://img.shields.io/badge/PostgreSQL-Database-336791?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL"></a>
  <a href="https://redis.io/"><img src="https://img.shields.io/badge/Redis-Cache-DC382D?style=for-the-badge&logo=redis&logoColor=white" alt="Redis"></a>
</p>

<p align="center">
  <a href="https://google.github.io/adk-docs/"><img src="https://img.shields.io/badge/Google%20ADK-Agent%20Framework-4285F4?style=for-the-badge&logo=google&logoColor=white" alt="Google ADK"></a>
  <a href="https://ai.google.dev/"><img src="https://img.shields.io/badge/Gemini-LLM-8E75B2?style=for-the-badge&logo=google-gemini&logoColor=white" alt="Gemini"></a>
  <a href="https://www.zendesk.com/"><img src="https://img.shields.io/badge/Zendesk-Support-03363D?style=for-the-badge&logo=zendesk&logoColor=white" alt="Zendesk"></a>
  <a href="https://www.pageindex.ai/"><img src="https://img.shields.io/badge/PageIndex-Document%20Tree-2B7CD3?style=for-the-badge&logoColor=white" alt="PageIndex"></a>
  <a href="https://ngrok.com/"><img src="https://img.shields.io/badge/ngrok-Tunneling-1F1F7A?style=for-the-badge&logo=ngrok&logoColor=white" alt="ngrok"></a>
</p>

## What This Project Solves

CMS Agent is an AI-assisted customer-care backend for support operations. It connects Zendesk tickets, document context from PageIndex, and a Google ADK + Gemini agent to generate fast, context-aware replies and post them back to customers.

It targets customer support teams where response quality, speed, and consistency directly impact retention and support costs.

Why this matters for customer-care businesses:

- Poor experiences cause churn quickly: PwC reports 32% of customers stop doing business with a brand they love after one bad experience, and 59% after several bad experiences.
- Customer support is a major operating expense: U.S. Bureau of Labor Statistics reports 2,814,000 customer service representative jobs (2024) with median pay of $42,830/year. That implies roughly $120.5B/year in payroll at median pay alone (2,814,000 x $42,830).
- AI enablement is becoming strategic: IBM Institute for Business Value reports 85% of executives expect generative AI to interact directly with customers within two years.

Sources:

- [PwC, Experience is Everything](https://www.pwc.com/us/en/services/consulting/library/consumer-intelligence-series/future-of-customer-experience.html)
- [BLS OOH, Customer Service Representatives](https://www.bls.gov/ooh/office-and-administrative-support/customer-service-representatives.htm)
- [IBM IBV, Customer Service and GenAI](https://www.ibm.com/thought-leadership/institute-business-value/en-us/report/customer-service)

## Stack Overview

| Layer | Technology | Role in this project |
| --- | --- | --- |
| API | FastAPI | REST endpoints for agent run, document upload/tree, webhook intake |
| Agent | Google ADK + Gemini (gemini-2.5-flash) | Generates support responses with context |
| Ticketing Integration | Zendesk API | Fetches ticket/user info and posts public replies |
| Document Context | PageIndex SDK | Uploads docs and retrieves document tree context |
| Database | PostgreSQL + SQLAlchemy async | Persists users, orders, tickets, documents |
| Migrations | Alembic | Schema versioning and migration management |
| Cache | Redis | Runtime cache and application support services |
| Runtime | Uvicorn | ASGI server for local/dev deployment |
| External Tunnel | ngrok | Exposes local webhook endpoint to Zendesk |

## System Design and Architecture

### System Architecture (Mermaid)

```mermaid
flowchart LR
  %% === Actors and channels ===
  U["User"]
  M["Support Mailbox<br/>support@xyz.zendesk.com"]

  subgraph ZD[Zendesk Layer]
    Z["<img src='public/zendesk.png' width='90' /><br/>Zendesk"]
    W["<img src='public/webhook.jpg' width='56' /><br/>Webhook Trigger"]
  end

  subgraph EXP[Exposure and Ingress]
    N["<img src='public/ngrok.png' width='90' /><br/>ngrok HTTPS Endpoint"]
    T["Tunnel"]
    F["<img src='public/fastapi.png' width='90' /><br/>FastAPI API Server"]
  end

  subgraph CORE[Application Runtime]
    BG["Background Task Worker"]
    A["<img src='public/googleADK.png' width='60' /><br/>Google ADK Agent"]
    FB["Fallback Reply Logic"]
  end

  subgraph EXT[AI and Retrieval]
    G["Gemini API<br/>LLM Inference"]
    P["<img src='public/pi-logo.png' width='100' /><br/>PageIndex"]
  end

  subgraph DATA[Persistence]
    D["<img src='public/postgreSQl.png' width='60' /><br/>PostgreSQL"]
  end

  %% === Main path ===
  U -->|sends request by email| M
  M -->|creates/updates ticket| Z
  Z -->|fires trigger| W
  W -->|POST /api/v1/webhook| N
  N -->|public HTTPS| T
  T -->|forward to localhost:8000| F
  F -->|enqueue async processing| BG
  BG -->|run ticket workflow| A

  %% === Context retrieval ===
  A -->|fetch latest doc_id| D
  D -->|return doc_id| A
  A -->|get document tree| P
  P -->|return tree| A

  %% === Generation and delivery ===
  A -->|compose prompt with doc context| G
  G -->|generated response| A
  A -->|on transient failure| FB
  FB -->|safe public reply| Z
  A -->|add public comment| Z
  Z -->|thread reply email| U

  %% === Visual styles ===
  classDef actor fill:#f7f7f7,stroke:#666,stroke-width:1px,color:#111;
  classDef zendesk fill:#e8f7f4,stroke:#0b5d58,stroke-width:1px,color:#0b2f2d;
  classDef ingress fill:#eef3ff,stroke:#2f4ea8,stroke-width:1px,color:#1b2d66;
  classDef core fill:#fff4e8,stroke:#9c5a00,stroke-width:1px,color:#5a3400;
  classDef external fill:#eef9ff,stroke:#1f6f8b,stroke-width:1px,color:#124a5d;
  classDef data fill:#edf8ef,stroke:#2d7a34,stroke-width:1px,color:#1f5223;

  class U,M actor;
  class Z,W zendesk;
  class N,T,F ingress;
  class BG,A,FB core;
  class G,P external;
  class D data;
```

### Gaps Covered from the Rough Draft

- Added the explicit support mailbox entry point before Zendesk ticket creation.
- Added ngrok tunnel forwarding detail (public HTTPS to localhost:8000).
- Added asynchronous background task stage between webhook intake and agent execution.
- Added fallback reply path for transient model failures to avoid dropped tickets.
- Added explicit round-trip arrows for both document_id lookup (database) and document tree retrieval (PageIndex).
- Added return-to-user email path from Zendesk thread after public comment posting.

### Flow Summary

1. Zendesk trigger sends a webhook with ticket_id.
2. FastAPI webhook endpoint accepts request and schedules background processing.
3. Workflow fetches latest stored document_id from database, then retrieves document tree from PageIndex.
4. Workflow fetches ticket + requester data from Zendesk.
5. Agent builds a grounded prompt and generates reply via Gemini.
6. Zendesk public comment is posted back to the same ticket.

## Database ER Diagram

```mermaid
erDiagram
    USERS {
        UUID id PK
        STRING name
        STRING email "UNIQUE"
        STRING password
        DATETIME created_at
        DATETIME updated_at
        DATETIME last_signin_at
    }

    ORDERS {
        UUID id PK
        STRING item_name
        INT quantity
        FLOAT price
        DATETIME placed_at
        ENUM payment_type
        DATETIME created_at
        DATETIME updated_at
    }

    TICKETS {
        UUID id PK
        INT ticket_id "UNIQUE"
        DATETIME created_at
        DATETIME updated_at
    }

    DOCUMENTS {
        UUID id PK
        STRING filename
        STRING document_id "UNIQUE"
        DATETIME created_at
        DATETIME updated_at
    }
```

Note: Current schema has no explicit foreign keys between these tables. Ticket-to-document linkage is runtime/contextual in workflow logic.

## Local Setup

### 1) Prerequisites

- Python 3.12+
- PostgreSQL
- Redis
- ngrok account and auth token

### 2) Create and activate virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
```

### 3) Install dependencies

```bash
pip install -e .
```

### 4) Configure environment variables

Create .env in project root:

```env
PROJECT_NAME=CMS Agent
PREFIX=/api
API_VERSION=v1

DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/cms_agent
REDIS_URL=redis://localhost:6379/0

SUPABASE_URL=your_supabase_url
SUPABASE_KEY=your_supabase_key

ALLOWED_IP=127.0.0.1
HASH_STR=your_hash_seed
SESSION_SECRET_KEY=your_session_secret
SESSION_ALGORITHM=HS256

GOOGLE_GENAI_USE_VERTEXAI=false
GOOGLE_API_KEY=your_google_api_key

ZENDESK_SUBDOMAIN=your_subdomain
ZENDESK_EMAIL=agent@yourcompany.com
ZENDESK_API_TOKEN=your_zendesk_api_token
ZENDESK_TIMEOUT_SECONDS=15

PAGEINDEX_API_KEY=your_pageindex_api_key
```

### 5) Run migrations

```bash
alembic upgrade head
```

### 6) Start API server

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Health check:

```bash
curl http://localhost:8000/health
```

## Zendesk Webhook and Trigger Setup

### 1) Create webhook in Zendesk

In Zendesk Admin Center:

1. Go to Apps and integrations > Webhooks > Create webhook.
2. Method: POST.
3. Endpoint URL: your public URL + /api/v1/webhook.
4. Content type: application/json.
5. Body example:

```json
{
  "ticket_id": "{{ticket.id}}"
}
```

### 2) Create trigger to call webhook

In Zendesk Admin Center:

1. Go to Objects and rules > Business rules > Triggers > Add trigger.
2. Example conditions:
   - Ticket is Updated
   - Comment is Present (public)
3. Action:
   - Notify active webhook
   - Select webhook created above
   - Send JSON body with ticket_id

Recommended trigger guardrails:

- Avoid firing on agent-only internal events unless needed.
- Add conditions to prevent loops (for example, ignore updates where updater is your API integration user).

## ngrok Setup on Ubuntu Linux

### 1) Install ngrok

```bash
curl -s https://ngrok-agent.s3.amazonaws.com/ngrok.asc \
  | sudo tee /etc/apt/trusted.gpg.d/ngrok.asc >/dev/null

echo "deb https://ngrok-agent.s3.amazonaws.com buster main" \
  | sudo tee /etc/apt/sources.list.d/ngrok.list

sudo apt update
sudo apt install ngrok -y
```

### 2) Authenticate ngrok

```bash
ngrok config add-authtoken <YOUR_NGROK_AUTHTOKEN>
```

### 3) Tunnel localhost:8000 to HTTPS

```bash
ngrok http 8000
```

Copy the generated HTTPS forwarding URL (for example, [https://your-subdomain.ngrok-free.app](https://your-subdomain.ngrok-free.app)) and set Zendesk webhook URL to:

```text
https://your-subdomain.ngrok-free.app/api/v1/webhook
```

## Useful API Endpoints

- GET /health
- GET /docs
- POST /api/v1/agents/run
- POST /api/v1/documents
- GET /api/v1/documents/{document_id}/tree
- POST /api/v1/webhook

## Suggested Smoke Test

1. Upload a document with POST /api/v1/documents.
2. Confirm document_id is stored in database.
3. Create/update a Zendesk ticket to fire trigger.
4. Confirm webhook is received and ticket workflow runs.
5. Verify public comment is posted back to Zendesk ticket.
