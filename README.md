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
| Ticketing Integration | Zendesk API | Fetches ticket/user/comments, posts public replies, and updates ticket status |
| Document Context | PageIndex SDK | Uploads docs and retrieves document tree context |
| Database | PostgreSQL + SQLAlchemy async | Persists users, orders, tickets, documents |
| Migrations | Alembic | Schema versioning and migration management |
| Cache | Redis | Runtime cache and application support services |
| Runtime | Uvicorn | ASGI server for local/dev deployment |
| External Tunnel | ngrok | Exposes local webhook endpoint to Zendesk |

## System Design and Architecture

### System Architecture

![CMS Agent System Architecture](Screenshot%20from%202026-04-11%2020-18-05.png)

### Flow Summary

1. Zendesk trigger sends a webhook with ticket_id, requester email, and requester name.
2. FastAPI webhook endpoint accepts request and schedules background processing.
3. Workflow fetches latest stored document_id from database, then retrieves document tree from PageIndex.
4. Workflow fetches ticket, requester data, and latest ticket comments from Zendesk.
5. Agent builds a grounded prompt using latest comment context, policy reasoning, and available order data.
6. Zendesk public comment is posted back to the same ticket, and ticket status is updated when needed.

## Database ER Diagram

```mermaid
erDiagram
    USERS {
        UUID id PK
        STRING name
        STRING email "UNIQUE"
        DATETIME created_at
        DATETIME updated_at
    }

    ORDERS {
        UUID id PK
    UUID user_id FK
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
      UUID user_id FK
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

      USERS ||--o{ ORDERS : places
      USERS ||--o{ TICKETS : creates
```

Notes:

- ORDERS.user_id and TICKETS.user_id are explicit foreign keys to USERS.id.
- Ticket-to-document linkage remains runtime/contextual in workflow logic.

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
  "ticket_id": "{{ticket.id}}",
  "user_email": "{{ticket.requester.email}}",
  "user_name": "{{ticket.requester.name}}"
}
```

### 2) Create trigger to call webhook

In Zendesk Admin Center:

1. Go to Objects and rules > Business rules > Triggers > Add trigger.
2. Example conditions:
   - Ticket is Updated
   - Comment is Present (public)
3. Action: Notify active webhook, select the webhook created above, and send JSON body with ticket_id, user_email, and user_name.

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
