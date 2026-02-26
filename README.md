# Restaurant AI Agent

Voice-only restaurant AI agent that handles phone calls for reservations, menu ordering (pickup), and general inquiries. Built with **Retell AI** for conversation flow and voice, **n8n** for backend APIs, and **Google Sheets + Calendar** as the data store.

## Architecture

```
Caller (Phone)
    │
    ▼
Retell AI Agent (Conversation Flow + LLM)
    │ Tool Calls (HTTP POST/GET)
    ▼
n8n Backend (Self-Hosted, 5 Webhook Workflows)
    │
    ├── Google Sheets (Menu, Reservations, Orders, Feedback)
    ├── Google Calendar (Reservation events)
    └── Twilio (SMS confirmations)
```

## Prerequisites

- **Python 3.12+**
- **[uv](https://docs.astral.sh/uv/)** - Python package manager
- **[Retell AI](https://www.retellai.com/)** account with API key
- **[n8n](https://n8n.io/)** self-hosted instance with API key
- **Google Cloud** project with Sheets + Calendar APIs enabled (for n8n)
- **Twilio** account (for SMS confirmations, optional)

## Quick Start

### 1. Clone and install

```bash
git clone <repo-url>
cd optimized-resturant-agent
uv sync
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env` with your credentials:

| Variable | Description | Where to get it |
|---|---|---|
| `RETELL_API_KEY` | Retell AI API key | [Retell Dashboard](https://www.retellai.com/) → Settings → API Keys |
| `N8N_KEY` | n8n REST API key | n8n Settings → API → Create API Key |
| `N8N_BASE_URL` | n8n instance URL | e.g. `https://your-n8n.example.com` |
| `WEBHOOK_BASE_URL` | n8n webhook base URL | e.g. `https://your-n8n.example.com/webhook` |
| `WEBHOOK_API_KEY` | Auth key for webhook headers | Create any secure random string |
| `RESTAURANT_NAME` | Your restaurant name | e.g. `The Golden Fork` |
| `RESTAURANT_PHONE` | Restaurant phone number | e.g. `+15551234567` |

### 3. Set up Google Sheets

Create a Google Spreadsheet with 4 tabs:

**Menu tab:** `Category | Item Name | Description | Price | Available`

**Reservations tab:** `ID | Name | Phone | Party Size | Date | Time | Special Requests | Status | Created At`

**Orders tab:** `Order ID | Name | Phone | Items | Total | Status | Created At`

**Feedback tab:** `ID | Phone | Feedback Text | Created At`

Populate the Menu tab with your items (set Available = `Y` for active items).

### 4. Configure n8n credentials

In your n8n instance, set up:
- **Google Sheets OAuth2** credentials (for all read/write workflows)
- **Google Calendar OAuth2** credentials (for reservation events)
- **Twilio** credentials (for SMS confirmations)
- **Header Auth** credential with your `WEBHOOK_API_KEY` value

Set the `TWILIO_PHONE_NUMBER` environment variable in n8n.

### 5. Health check

```bash
uv run python optimized-agent/health_check.py
```

### 6. Deploy everything

```bash
uv run python optimized-agent/deploy.py
```

This will:
1. Create the Retell conversation flow (6 nodes, 5 tools)
2. Create the Retell agent linked to the flow
3. Deploy all 5 n8n webhook workflows
4. Auto-generate a Mermaid diagram at `diagrams/conversation-flow.md`
5. Print the IDs to add to your `.env`

Update your `.env` with the output IDs:
```bash
RETELL_CONVERSATION_FLOW_ID=<from output>
RETELL_AGENT_ID=<from output>
```

### 7. Connect a phone number

In the [Retell Dashboard](https://www.retellai.com/):
1. Go to Phone Numbers
2. Buy or import a phone number
3. Link it to your agent (using the `RETELL_AGENT_ID`)
4. Call the number to test

## Step-by-Step Setup (Manual)

If you prefer to deploy components individually:

```bash
# 1. Create conversation flow in Retell
uv run python optimized-agent/retell/conversation_flow.py
# Note the RETELL_CONVERSATION_FLOW_ID, add to .env

# 2. Create agent in Retell (requires flow ID in .env)
uv run python optimized-agent/retell/agent.py
# Note the RETELL_AGENT_ID, add to .env

# 3. Deploy n8n workflows
uv run python optimized-agent/n8n/deployer.py optimized-agent/n8n/workflows/get-menu.json
uv run python optimized-agent/n8n/deployer.py optimized-agent/n8n/workflows/save-reservation.json
uv run python optimized-agent/n8n/deployer.py optimized-agent/n8n/workflows/save-order.json
uv run python optimized-agent/n8n/deployer.py optimized-agent/n8n/workflows/save-feedback.json
uv run python optimized-agent/n8n/deployer.py optimized-agent/n8n/workflows/send-confirmation.json

# 4. Regenerate flow diagram anytime
uv run python optimized-agent/retell/diagram_generator.py
```

## Running Tests

```bash
# Run all tests (offline tests always run; API tests skip if not configured)
uv run pytest -v

# Run only offline tests (no API keys needed)
uv run pytest tests/test_e2e.py::TestWorkflowJSON -v
uv run pytest tests/test_e2e.py::TestOptimizedAgentStructure -v
uv run pytest tests/test_retell_setup.py::test_diagram_generation -v

# Run webhook integration tests (requires running n8n)
uv run pytest tests/test_webhooks.py -v

# Run E2E tests (requires Retell + n8n configured)
uv run pytest tests/test_e2e.py -v
```

## Project Structure

```
├── optimized-agent/                # Main package
│   ├── config/settings.py          # Environment variable loader
│   ├── retell/
│   │   ├── conversation_flow.py    # Creates Retell conversation flow
│   │   ├── agent.py                # Creates Retell agent
│   │   └── diagram_generator.py    # Auto-generates Mermaid UML from flow
│   ├── n8n/
│   │   ├── deployer.py             # n8n workflow deployment helper
│   │   └── workflows/              # n8n workflow JSON files
│   │       ├── get-menu.json       # GET /webhook/get-menu
│   │       ├── save-reservation.json
│   │       ├── save-order.json
│   │       ├── save-feedback.json
│   │       └── send-confirmation.json
│   ├── deploy.py                   # One-command full deployment
│   └── health_check.py             # Service connectivity validator
├── tests/                          # Test suite
│   ├── conftest.py                 # Shared fixtures
│   ├── test_retell_setup.py        # Retell setup tests
│   ├── test_webhooks.py            # n8n webhook integration tests
│   └── test_e2e.py                 # End-to-end + workflow JSON validation
├── diagrams/                       # Auto-generated flow diagrams
├── docs/plans/                     # Design and implementation docs
├── .env.example                    # Environment template
└── pyproject.toml                  # uv project config
```

## Conversation Flows

The agent handles 4 intents:

| Intent | What happens | n8n webhook |
|---|---|---|
| **Reservation** | Collects name, party size, date, time, special requests. Saves to Sheets + Calendar, sends SMS. | `save-reservation`, `send-confirmation` |
| **Order** | Fetches menu, helps choose items, confirms total. Saves to Sheets. Pay on pickup. | `get-menu`, `save-order` |
| **Info** | Answers hours, location, parking from static prompt. No webhook needed. | — |
| **Feedback** | Listens and saves feedback/complaints to Sheets. | `save-feedback` |

## Future: POS Migration

The n8n webhook interfaces are designed to be swappable. To migrate from Google Sheets to a POS system:

1. Replace Google Sheets reads/writes with POS API calls in n8n
2. Retell tools stay the same (same endpoints, same payloads)
3. Only n8n workflow internals change

Recommended POS options: **Square** (easiest API), **Toast** (best n8n integration), **Lightspeed** (native reservations API).
