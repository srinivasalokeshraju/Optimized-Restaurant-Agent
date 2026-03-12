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
uv run pytest tests/test_e2e.py::TestOptimizedAgentStructure -v
uv run pytest tests/test_e2e.py::TestFlowConfigToolIds -v

# Deploy everything
uv run python optimized-agent/deploy.py

# Health check (validate all API connections)
uv run python optimized-agent/health_check.py

# Deploy individual components
uv run python optimized-agent/retell/conversation_flow.py
uv run python optimized-agent/retell/agent.py
uv run python optimized-agent/n8n/deployer.py <workflow.json>

# Regenerate flow diagram
uv run python optimized-agent/retell/diagram_generator.py
```

## Architecture

- **Retell-Centric**: Retell owns all conversation logic (state machine with 6 nodes). n8n is a thin CRUD backend.
- **5 n8n webhooks**: `get-menu`, `save-reservation`, `save-order`, `save-feedback`, `send-confirmation`
- **All webhooks** use Header Auth (`X-API-Key` header)
- **Phone number** extracted from Retell call metadata (`from_number`); fallback: ask caller
- **Payment**: All orders are pay-on-pickup. Never collect payment info.

## Project Structure

- `optimized-agent/` — Main package
  - `config/settings.py` — Central env var config
  - `retell/_flow_config.py` — Shared flow config (nodes, prompts, model, tool_ids) used by conversation_flow.py
  - `retell/conversation_flow.py` — HTTP conversation flow deployer (5 custom HTTP tools)
  - `retell/agent.py` — Agent config (voice, backchannel, ambient sound)
  - `retell/diagram_generator.py` — Mermaid diagram generator (supports all 11 Retell node types)
  - `n8n/deployer.py` — n8n REST API helper (create, activate, deploy workflows)
  - `n8n/workflows/` — n8n workflow JSON files
  - `deploy.py` — One-command deployment orchestrator
  - `health_check.py` — Validates Retell, n8n, and webhook connectivity
- `tests/` — pytest test suite (API tests skip when services not configured)
- `diagrams/` — Auto-generated Mermaid UML diagrams (regenerated on flow upload)
- `docs/plans/` — Design document and implementation plan

## Conventions

- Use `uv` for all Python operations (never pip/venv)
- All env vars loaded via `python-dotenv` in `optimized-agent/config/settings.py`
- Tests skip gracefully when external services are unavailable
- n8n workflow JSONs are the source of truth for backend logic
- Mermaid diagrams auto-regenerate when conversation flow is created/updated
- Retell SDK model: `gpt-4.1` (not `gpt-4o`)
- Retell tool headers field: `headers` (dict, not `header`)
- Retell tools require `tool_id` field
- `end_call` tool defined at node level (on `node_greeting` and `node_anything_else`), not flow level
- Nodes MUST have `tool_ids` to reference flow-level tools (e.g., `["tool_get_menu", "tool_save_order"]`)
- Node prompts MUST use "You MUST call [tool]" language to ensure tool invocation

## Key Files

- `optimized-agent/config/settings.py` — Central env var config
- `optimized-agent/retell/_flow_config.py` — Shared flow config (nodes, prompts, model, tool_ids)
- `optimized-agent/retell/conversation_flow.py` — HTTP conversation flow deployer (6 nodes, 5 tools)
- `optimized-agent/retell/agent.py` — Agent config (voice, backchannel, ambient sound)
- `optimized-agent/retell/diagram_generator.py` — Mermaid diagram generator
- `optimized-agent/n8n/deployer.py` — n8n REST API helper
- `optimized-agent/deploy.py` — One-command deployment orchestrator
- `optimized-agent/health_check.py` — Service connectivity validator
- `.env.example` — All required environment variables
