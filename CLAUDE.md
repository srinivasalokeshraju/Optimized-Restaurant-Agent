# CLAUDE.md - Restaurant AI Agent

## Project Overview

Voice-only restaurant AI agent using Retell AI (conversation flow + voice) and n8n (backend webhook APIs). Google Sheets + Calendar as MVP data store, designed for future POS migration.

## Tech Stack

- **Python 3.12+** with **uv** as package manager
- **Retell AI SDK** (`retell-sdk>=5.16.0`) for conversation flow and agent setup
- **n8n** (self-hosted) for 5 webhook workflows
- **Google Sheets/Calendar** via n8n nodes
- **Twilio** via n8n for SMS confirmations
- **pytest** for testing

## Commands

```bash
# Install dependencies
uv sync

# Run all tests
uv run pytest -v

# Run only offline tests (no API keys needed)
uv run pytest tests/test_e2e.py::TestWorkflowJSON -v

# Deploy everything
uv run python setup/deploy_all.py

# Deploy individual components
uv run python setup/retell_conversation_flow.py
uv run python setup/retell_agent.py
uv run python setup/n8n_deploy.py n8n-workflows/<workflow>.json

# Regenerate flow diagram
uv run python setup/generate_flow_diagram.py
```

## Architecture

- **Retell-Centric**: Retell owns all conversation logic (state machine with 6 nodes). n8n is a thin CRUD backend.
- **5 n8n webhooks**: `get-menu`, `save-reservation`, `save-order`, `save-feedback`, `send-confirmation`
- **All webhooks** use Header Auth (`X-API-Key` header)
- **Phone number** extracted from Retell call metadata (`from_number`); fallback: ask caller
- **Payment**: All orders are pay-on-pickup. Never collect payment info.

## Project Structure

- `setup/` — Python scripts for Retell + n8n setup and deployment
- `n8n-workflows/` — n8n workflow JSON files (importable via API or UI)
- `tests/` — pytest test suite (API tests skip when services not configured)
- `diagrams/` — Auto-generated Mermaid UML diagrams (regenerated on flow upload)
- `docs/plans/` — Design document and implementation plan

## Conventions

- Use `uv` for all Python operations (never pip/venv)
- All env vars loaded via `python-dotenv` in `setup/config.py`
- Tests skip gracefully when external services are unavailable
- n8n workflow JSONs are the source of truth for backend logic
- Mermaid diagrams auto-regenerate when conversation flow is created/updated
- Retell SDK model: `gpt-4.1` (not `gpt-4o`)
- Retell tool headers field: `headers` (dict, not `header`)
- `end_call` tool defined at node level (on `node_anything_else`), not flow level

## Key Files

- `setup/config.py` — Central env var config
- `setup/retell_conversation_flow.py` — Conversation flow definition (6 nodes, 5 tools)
- `setup/retell_agent.py` — Agent config (voice, backchannel, ambient sound)
- `setup/generate_flow_diagram.py` — Mermaid diagram generator (supports all 11 Retell node types)
- `setup/deploy_all.py` — One-command deployment
- `setup/n8n_deploy.py` — n8n REST API helper
- `.env.example` — All required environment variables
