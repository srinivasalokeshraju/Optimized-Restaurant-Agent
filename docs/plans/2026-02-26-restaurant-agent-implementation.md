# Restaurant AI Agent Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a voice-powered restaurant AI agent using Retell AI (conversation flow) and n8n (backend webhooks) with Google Sheets/Calendar storage.

**Architecture:** Retell-centric. Retell conversation flow with nodes/edges handles all voice UX. Five n8n webhook workflows handle CRUD + notifications. Google Sheets stores data. Designed for future POS swap.

**Tech Stack:** Python 3.11+, Retell Python SDK, n8n REST API, Google Sheets API (via n8n), Twilio (via n8n), pytest for testing.

**Design Doc:** `docs/plans/2026-02-26-restaurant-ai-agent-design.md`

---

## Task 1: Project Scaffolding

**Files:**
- Create: `requirements.txt`
- Create: `setup/config.py`
- Create: `.env` (from `.env.example`)
- Create: `setup/__init__.py`
- Create: `tests/__init__.py`
- Create: `tests/conftest.py`
- Modify: `.env.example` (fix placeholder values)

**Step 1: Create directory structure**

```bash
mkdir -p setup tests n8n-workflows
```

**Step 2: Create requirements.txt**

```txt
retell-sdk>=4.0.0
python-dotenv>=1.0.0
requests>=2.31.0
pytest>=8.0.0
pytest-asyncio>=0.23.0
```

**Step 3: Install dependencies**

Run: `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`

**Step 4: Create setup/config.py**

```python
import os
from dotenv import load_dotenv

load_dotenv()

RETELL_API_KEY = os.getenv("RETELL_API_KEY")
RETELL_AGENT_ID = os.getenv("RETELL_AGENT_ID", "")
N8N_API_KEY = os.getenv("N8N_KEY")
N8N_BASE_URL = os.getenv("N8N_BASE_URL", "")
WEBHOOK_BASE_URL = os.getenv("WEBHOOK_BASE_URL", "")
WEBHOOK_API_KEY = os.getenv("WEBHOOK_API_KEY", "")
PORT = int(os.getenv("PORT", "8080"))

RESTAURANT_NAME = os.getenv("RESTAURANT_NAME", "The Golden Fork")
RESTAURANT_PHONE = os.getenv("RESTAURANT_PHONE", "+15551234567")
```

**Step 5: Update .env.example with all required variables**

```bash
# Retell AI
RETELL_API_KEY=your_retell_api_key_here
RETELL_AGENT_ID=

# n8n
N8N_KEY=your_n8n_api_key_here
N8N_BASE_URL=https://your-n8n-instance.com

# Webhook endpoints (n8n webhook base URL)
WEBHOOK_BASE_URL=https://your-n8n-instance.com/webhook
WEBHOOK_API_KEY=your_webhook_auth_key_here

# Server
PORT=8080

# Restaurant Info
RESTAURANT_NAME=The Golden Fork
RESTAURANT_PHONE=+15551234567
```

**Step 6: Create tests/conftest.py**

```python
import pytest
import os
from dotenv import load_dotenv

load_dotenv()

@pytest.fixture
def webhook_base_url():
    return os.getenv("WEBHOOK_BASE_URL", "http://localhost:5678/webhook")

@pytest.fixture
def webhook_headers():
    return {
        "Content-Type": "application/json",
        "X-API-Key": os.getenv("WEBHOOK_API_KEY", "test-key"),
    }

@pytest.fixture
def retell_api_key():
    return os.getenv("RETELL_API_KEY")
```

**Step 7: Create .env from .env.example (user fills in real values)**

Run: `cp .env.example .env`
Then: user edits `.env` with their actual credentials.

**Step 8: Commit**

```bash
git add requirements.txt setup/ tests/ .env.example n8n-workflows/.gitkeep
git commit -m "feat: project scaffolding with config, deps, and test fixtures"
```

---

## Task 2: Retell Conversation Flow Setup

**Files:**
- Create: `setup/retell_conversation_flow.py`
- Create: `tests/test_retell_setup.py`

**Step 1: Write the test**

```python
# tests/test_retell_setup.py
import pytest
from retell import Retell
import os

@pytest.fixture
def retell_client():
    api_key = os.getenv("RETELL_API_KEY")
    if not api_key or api_key == "your_retell_api_key_here":
        pytest.skip("RETELL_API_KEY not configured")
    return Retell(api_key=api_key)

def test_conversation_flow_creation(retell_client):
    """Verify conversation flow can be created with correct structure."""
    flows = retell_client.conversation_flow.list()
    # After running setup, at least one flow should exist
    assert len(flows) >= 1
    flow = flows[0]
    assert flow.start_node_id is not None
    assert flow.nodes is not None
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_retell_setup.py -v`
Expected: FAIL (no conversation flow exists yet)

**Step 3: Create the conversation flow setup script**

```python
# setup/retell_conversation_flow.py
"""
Creates the restaurant AI agent conversation flow in Retell.
Run once to set up, then note the conversation_flow_id.
"""
import os
from retell import Retell
from dotenv import load_dotenv

load_dotenv()

client = Retell(api_key=os.getenv("RETELL_API_KEY"))
WEBHOOK_BASE = os.getenv("WEBHOOK_BASE_URL", "")
WEBHOOK_KEY = os.getenv("WEBHOOK_API_KEY", "")
RESTAURANT = os.getenv("RESTAURANT_NAME", "The Golden Fork")


def create_conversation_flow():
    flow = client.conversation_flow.create(
        model_choice={"type": "cascading", "model": "gpt-4o"},
        model_temperature=0.7,
        start_speaker="agent",
        global_prompt=f"""You are the friendly phone assistant for {RESTAURANT}.
You help callers with three things:
1. Making reservations
2. Placing pickup orders from our menu
3. Answering questions about hours, location, and taking feedback

Personality: warm, efficient, conversational. Use the caller's name once you know it.
Keep responses concise - this is a phone call, not a chatbot.

Restaurant info (use when asked):
- Hours: Mon-Thu 11am-9pm, Fri-Sat 11am-10pm, Sun 12pm-8pm
- Address: 123 Main Street, Suite A
- Parking: Free parking lot behind the building
- Cuisine: American comfort food with seasonal specials

Phone number handling:
- The caller's phone number is available in the call metadata as from_number.
- If from_number is available, use it for reservations and orders without asking.
- If from_number is not available (blocked/private), ask: "What's the best number to reach you at?"

Payment: All orders are pay-on-pickup. Do not collect payment info.
""",
        tools=[
            {
                "type": "custom",
                "name": "get_menu",
                "description": "Fetch the current restaurant menu with available items and prices. Call this when the customer wants to see what's available or place an order.",
                "tool_id": "tool_get_menu",
                "url": f"{WEBHOOK_BASE}/get-menu",
                "method": "GET",
                "header": {"X-API-Key": WEBHOOK_KEY},
            },
            {
                "type": "custom",
                "name": "save_reservation",
                "description": "Save a new reservation after collecting all details from the caller.",
                "tool_id": "tool_save_reservation",
                "url": f"{WEBHOOK_BASE}/save-reservation",
                "method": "POST",
                "header": {"X-API-Key": WEBHOOK_KEY},
                "parameters": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string", "description": "Guest name"},
                        "phone": {"type": "string", "description": "Phone number in E.164 format"},
                        "party_size": {"type": "integer", "description": "Number of guests"},
                        "date": {"type": "string", "description": "Reservation date (YYYY-MM-DD)"},
                        "time": {"type": "string", "description": "Reservation time (HH:MM, 24hr)"},
                        "special_requests": {"type": "string", "description": "Any special requests (dietary, occasion, seating)"},
                    },
                    "required": ["name", "phone", "party_size", "date", "time"],
                },
            },
            {
                "type": "custom",
                "name": "save_order",
                "description": "Save a new pickup order after confirming items and total with the caller.",
                "tool_id": "tool_save_order",
                "url": f"{WEBHOOK_BASE}/save-order",
                "method": "POST",
                "header": {"X-API-Key": WEBHOOK_KEY},
                "parameters": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string", "description": "Name for the pickup order"},
                        "phone": {"type": "string", "description": "Phone number in E.164 format"},
                        "items": {
                            "type": "array",
                            "description": "List of ordered items",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "name": {"type": "string"},
                                    "qty": {"type": "integer"},
                                    "price": {"type": "number"},
                                },
                            },
                        },
                        "total": {"type": "number", "description": "Order total in dollars"},
                    },
                    "required": ["name", "phone", "items", "total"],
                },
            },
            {
                "type": "custom",
                "name": "save_feedback",
                "description": "Save customer feedback or complaints.",
                "tool_id": "tool_save_feedback",
                "url": f"{WEBHOOK_BASE}/save-feedback",
                "method": "POST",
                "header": {"X-API-Key": WEBHOOK_KEY},
                "parameters": {
                    "type": "object",
                    "properties": {
                        "phone": {"type": "string", "description": "Caller phone number"},
                        "feedback_text": {"type": "string", "description": "The feedback or complaint text"},
                    },
                    "required": ["feedback_text"],
                },
            },
            {
                "type": "custom",
                "name": "send_confirmation",
                "description": "Send SMS confirmation for a reservation or order.",
                "tool_id": "tool_send_confirmation",
                "url": f"{WEBHOOK_BASE}/send-confirmation",
                "method": "POST",
                "header": {"X-API-Key": WEBHOOK_KEY},
                "parameters": {
                    "type": "object",
                    "properties": {
                        "type": {"type": "string", "description": "Either 'reservation' or 'order'"},
                        "phone": {"type": "string", "description": "Phone number to send SMS to"},
                        "reservation_id": {"type": "string", "description": "Reservation ID (for reservation confirmations)"},
                        "order_id": {"type": "string", "description": "Order ID (for order confirmations)"},
                        "details": {"type": "string", "description": "Human-readable summary of the reservation or order"},
                    },
                    "required": ["type", "phone", "details"],
                },
            },
            {
                "type": "end_call",
                "name": "end_call",
                "description": "End the call when the caller is done and has no more requests.",
            },
        ],
        nodes=[
            {
                "id": "node_greeting",
                "type": "conversation",
                "instruction": {
                    "type": "prompt",
                    "text": f"Greet the caller warmly: 'Hi, thanks for calling {RESTAURANT}! How can I help you today?' Then listen for what they need.",
                },
                "edges": [
                    {
                        "id": "edge_to_reservation",
                        "destination_node_id": "node_reservation",
                        "transition_condition": {
                            "type": "prompt",
                            "prompt": "The caller wants to make a reservation, book a table, or reserve a spot.",
                        },
                    },
                    {
                        "id": "edge_to_order",
                        "destination_node_id": "node_order",
                        "transition_condition": {
                            "type": "prompt",
                            "prompt": "The caller wants to place an order, hear the menu, or order food for pickup.",
                        },
                    },
                    {
                        "id": "edge_to_info",
                        "destination_node_id": "node_info",
                        "transition_condition": {
                            "type": "prompt",
                            "prompt": "The caller asks about hours, location, parking, or general restaurant information.",
                        },
                    },
                    {
                        "id": "edge_to_feedback",
                        "destination_node_id": "node_feedback",
                        "transition_condition": {
                            "type": "prompt",
                            "prompt": "The caller wants to give feedback, make a complaint, or share a suggestion.",
                        },
                    },
                ],
            },
            {
                "id": "node_reservation",
                "type": "conversation",
                "instruction": {
                    "type": "prompt",
                    "text": """Help the caller make a reservation. Collect these details one at a time in natural conversation:
1. Name for the reservation
2. Party size (how many guests)
3. Preferred date
4. Preferred time
5. Any special requests (dietary needs, occasion, seating preference) - this is optional

Use the caller's phone from call metadata (from_number). If not available, ask for their phone number.

Once you have all details, confirm them back: "Just to confirm, that's a reservation for [name], party of [size], on [date] at [time]. Is that correct?"

If confirmed, call the save_reservation tool, then call send_confirmation to send them an SMS. Tell them: "You're all set! You'll get a confirmation text shortly."

If the save_reservation tool returns success: false (time slot full), say: "I'm sorry, that time is already booked. Would you like to try a different time?"
""",
                },
                "edges": [
                    {
                        "id": "edge_reservation_done",
                        "destination_node_id": "node_anything_else",
                        "transition_condition": {
                            "type": "prompt",
                            "prompt": "The reservation has been successfully saved and confirmed.",
                        },
                    },
                ],
            },
            {
                "id": "node_order",
                "type": "conversation",
                "instruction": {
                    "type": "prompt",
                    "text": """Help the caller place a pickup order. Follow these steps:

1. Call get_menu to fetch the current menu.
2. Read the menu categories and items naturally: "We have [categories]. Would you like to hear the items in any category?"
3. Help them choose items. For each item, confirm the quantity.
4. Keep a running tally. When they're done ordering, summarize: "So that's [items]. Your total comes to $[total]. Does that sound right?"
5. Collect their name for the pickup order.
6. Use the caller's phone from call metadata (from_number). If not available, ask for it.
7. Call save_order with all the details.
8. Tell them: "Your order is confirmed! Total is $[total]. Please pay when you pick up. It should be ready in about 25 minutes."

Do NOT collect payment information. All orders are pay-on-pickup.
""",
                },
                "edges": [
                    {
                        "id": "edge_order_done",
                        "destination_node_id": "node_anything_else",
                        "transition_condition": {
                            "type": "prompt",
                            "prompt": "The order has been successfully saved and confirmed.",
                        },
                    },
                ],
            },
            {
                "id": "node_info",
                "type": "conversation",
                "instruction": {
                    "type": "prompt",
                    "text": """Answer the caller's question about the restaurant using the info in the global prompt (hours, address, parking, cuisine type). Be helpful and concise. If they ask something you don't know, say: "I'm not sure about that, but you can check our website or ask when you visit."
""",
                },
                "edges": [
                    {
                        "id": "edge_info_done",
                        "destination_node_id": "node_anything_else",
                        "transition_condition": {
                            "type": "prompt",
                            "prompt": "The caller's question has been answered.",
                        },
                    },
                ],
            },
            {
                "id": "node_feedback",
                "type": "conversation",
                "instruction": {
                    "type": "prompt",
                    "text": """Listen to the caller's feedback, complaint, or suggestion. Be empathetic and appreciative.

After they share their feedback, say something like: "Thank you so much for sharing that. Your feedback really helps us improve."

Call save_feedback with their feedback text and phone number (from call metadata).
""",
                },
                "edges": [
                    {
                        "id": "edge_feedback_done",
                        "destination_node_id": "node_anything_else",
                        "transition_condition": {
                            "type": "prompt",
                            "prompt": "The feedback has been saved and acknowledged.",
                        },
                    },
                ],
            },
            {
                "id": "node_anything_else",
                "type": "conversation",
                "instruction": {
                    "type": "prompt",
                    "text": f"Ask: 'Is there anything else I can help you with?' If yes, listen and route to the right flow. If no, say: 'Thanks for calling {RESTAURANT}! Have a great day!' and call end_call.",
                },
                "edges": [
                    {
                        "id": "edge_back_to_reservation",
                        "destination_node_id": "node_reservation",
                        "transition_condition": {
                            "type": "prompt",
                            "prompt": "The caller wants to make a reservation.",
                        },
                    },
                    {
                        "id": "edge_back_to_order",
                        "destination_node_id": "node_order",
                        "transition_condition": {
                            "type": "prompt",
                            "prompt": "The caller wants to place an order.",
                        },
                    },
                    {
                        "id": "edge_back_to_info",
                        "destination_node_id": "node_info",
                        "transition_condition": {
                            "type": "prompt",
                            "prompt": "The caller has another question about the restaurant.",
                        },
                    },
                    {
                        "id": "edge_back_to_feedback",
                        "destination_node_id": "node_feedback",
                        "transition_condition": {
                            "type": "prompt",
                            "prompt": "The caller wants to give feedback.",
                        },
                    },
                ],
            },
        ],
        start_node_id="node_greeting",
    )

    print(f"Conversation Flow created!")
    print(f"  ID: {flow.conversation_flow_id}")
    print(f"  Version: {flow.version}")
    print(f"  Start node: {flow.start_node_id}")
    print(f"  Nodes: {len(flow.nodes)}")
    return flow


if __name__ == "__main__":
    flow = create_conversation_flow()
    print(f"\nAdd this to your .env:")
    print(f"RETELL_CONVERSATION_FLOW_ID={flow.conversation_flow_id}")
```

**Step 4: Run the setup script**

Run: `python setup/retell_conversation_flow.py`
Expected: Prints conversation flow ID. Copy to `.env`.

**Step 5: Run test to verify it passes**

Run: `pytest tests/test_retell_setup.py -v`
Expected: PASS

**Step 6: Commit**

```bash
git add setup/retell_conversation_flow.py tests/test_retell_setup.py
git commit -m "feat: Retell conversation flow setup with 6 nodes and 5 tools"
```

---

## Task 3: Retell Agent Setup

**Files:**
- Create: `setup/retell_agent.py`
- Modify: `tests/test_retell_setup.py`

**Step 1: Add agent test**

```python
# append to tests/test_retell_setup.py
def test_agent_exists_with_conversation_flow(retell_client):
    """Verify agent is created and linked to conversation flow."""
    agent_id = os.getenv("RETELL_AGENT_ID")
    if not agent_id:
        pytest.skip("RETELL_AGENT_ID not configured")
    agent = retell_client.agent.retrieve(agent_id)
    assert agent.agent_name is not None
    assert agent.voice_id is not None
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_retell_setup.py::test_agent_exists_with_conversation_flow -v`
Expected: FAIL (no agent configured yet)

**Step 3: Create the agent setup script**

```python
# setup/retell_agent.py
"""
Creates the Retell AI agent linked to the conversation flow.
Run after retell_conversation_flow.py.
"""
import os
from retell import Retell
from dotenv import load_dotenv

load_dotenv()

client = Retell(api_key=os.getenv("RETELL_API_KEY"))
RESTAURANT = os.getenv("RESTAURANT_NAME", "The Golden Fork")
CONVERSATION_FLOW_ID = os.getenv("RETELL_CONVERSATION_FLOW_ID", "")
WEBHOOK_BASE = os.getenv("WEBHOOK_BASE_URL", "")


def create_agent():
    if not CONVERSATION_FLOW_ID:
        print("ERROR: Set RETELL_CONVERSATION_FLOW_ID in .env first.")
        print("Run setup/retell_conversation_flow.py to get it.")
        return None

    agent = client.agent.create(
        agent_name=f"{RESTAURANT} Phone Agent",
        response_engine={
            "type": "conversation-flow",
            "conversation_flow_id": CONVERSATION_FLOW_ID,
        },
        voice_id="11labs-Adrian",
        language="en-US",
        enable_backchannel=True,
        backchannel_words=["mm-hmm", "got it", "okay"],
        responsiveness=0.8,
        interruption_sensitivity=0.7,
        end_call_after_silence_ms=15000,
        max_call_duration_ms=600000,
        ambient_sound="coffee-shop",
        ambient_sound_volume=0.3,
        webhook_url=f"{WEBHOOK_BASE}/retell-events",
        boosted_keywords=[
            "reservation", "order", "menu", "pickup", "table",
            RESTAURANT,
        ],
    )

    print(f"Agent created!")
    print(f"  ID: {agent.agent_id}")
    print(f"  Name: {agent.agent_name}")
    print(f"  Voice: {agent.voice_id}")
    return agent


if __name__ == "__main__":
    agent = create_agent()
    if agent:
        print(f"\nUpdate your .env:")
        print(f"RETELL_AGENT_ID={agent.agent_id}")
```

**Step 4: Run the agent setup**

Run: `python setup/retell_agent.py`
Expected: Prints agent ID. Copy to `.env`.

**Step 5: Run test to verify it passes**

Run: `pytest tests/test_retell_setup.py -v`
Expected: PASS

**Step 6: Commit**

```bash
git add setup/retell_agent.py tests/test_retell_setup.py
git commit -m "feat: Retell agent setup linked to conversation flow"
```

---

## Task 4: n8n Workflow - get-menu

**Files:**
- Create: `n8n-workflows/get-menu.json`
- Create: `setup/n8n_deploy.py` (reusable n8n API helper)
- Create: `tests/test_webhooks.py`

**Step 1: Write the webhook test**

```python
# tests/test_webhooks.py
import pytest
import requests


class TestGetMenu:
    def test_returns_menu_categories(self, webhook_base_url, webhook_headers):
        """GET /get-menu returns menu with categories and items."""
        url = f"{webhook_base_url}/get-menu"
        resp = requests.get(url, headers=webhook_headers, timeout=10)
        assert resp.status_code == 200
        data = resp.json()
        assert "categories" in data
        assert len(data["categories"]) > 0
        first_cat = data["categories"][0]
        assert "name" in first_cat
        assert "items" in first_cat
        assert len(first_cat["items"]) > 0
        first_item = first_cat["items"][0]
        assert "name" in first_item
        assert "price" in first_item
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_webhooks.py::TestGetMenu -v`
Expected: FAIL (webhook doesn't exist yet)

**Step 3: Create the n8n API helper**

```python
# setup/n8n_deploy.py
"""Helper to create/update n8n workflows via the n8n API."""
import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()

N8N_BASE_URL = os.getenv("N8N_BASE_URL", "").rstrip("/")
N8N_API_KEY = os.getenv("N8N_KEY", "")


def _headers():
    return {
        "Content-Type": "application/json",
        "X-N8N-API-KEY": N8N_API_KEY,
    }


def create_workflow(workflow_json: dict) -> dict:
    """Create a workflow in n8n. Returns the created workflow."""
    resp = requests.post(
        f"{N8N_BASE_URL}/api/v1/workflows",
        headers=_headers(),
        json=workflow_json,
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()


def activate_workflow(workflow_id: str) -> dict:
    """Activate a workflow so its webhooks become live."""
    resp = requests.patch(
        f"{N8N_BASE_URL}/api/v1/workflows/{workflow_id}",
        headers=_headers(),
        json={"active": True},
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()


def deploy_workflow_file(filepath: str) -> dict:
    """Deploy a workflow from a JSON file."""
    with open(filepath) as f:
        workflow_json = json.load(f)
    result = create_workflow(workflow_json)
    wf_id = result["id"]
    activate_workflow(wf_id)
    print(f"Deployed and activated: {result['name']} (ID: {wf_id})")
    return result


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python setup/n8n_deploy.py <workflow.json>")
        sys.exit(1)
    deploy_workflow_file(sys.argv[1])
```

**Step 4: Create the get-menu workflow JSON**

```json
// n8n-workflows/get-menu.json
{
  "name": "Restaurant - Get Menu",
  "nodes": [
    {
      "parameters": {
        "httpMethod": "GET",
        "path": "get-menu",
        "authentication": "headerAuth",
        "responseMode": "responseNode",
        "options": {}
      },
      "name": "Webhook",
      "type": "n8n-nodes-base.webhook",
      "typeVersion": 2,
      "position": [250, 300]
    },
    {
      "parameters": {
        "operation": "read",
        "documentId": { "__rl": true, "mode": "url", "value": "={{ $env.GOOGLE_SHEET_ID }}" },
        "sheetName": { "__rl": true, "mode": "name", "value": "Menu" },
        "options": {}
      },
      "name": "Read Menu Sheet",
      "type": "n8n-nodes-base.googleSheets",
      "typeVersion": 4.5,
      "position": [470, 300],
      "credentials": { "googleSheetsOAuth2Api": { "id": "{{ $env.GOOGLE_SHEETS_CREDENTIAL_ID }}", "name": "Google Sheets" } }
    },
    {
      "parameters": {
        "conditions": {
          "options": { "leftValue": "" },
          "combinator": "and",
          "conditions": [
            {
              "leftValue": "={{ $json.Available }}",
              "rightValue": "Y",
              "operator": { "type": "string", "operation": "equals" }
            }
          ]
        }
      },
      "name": "Filter Available",
      "type": "n8n-nodes-base.filter",
      "typeVersion": 2,
      "position": [690, 300]
    },
    {
      "parameters": {
        "jsCode": "// Group menu items by category\nconst items = $input.all().map(i => i.json);\nconst grouped = {};\nfor (const item of items) {\n  const cat = item.Category || 'Other';\n  if (!grouped[cat]) grouped[cat] = [];\n  grouped[cat].push({\n    name: item['Item Name'],\n    description: item.Description || '',\n    price: parseFloat(item.Price) || 0,\n  });\n}\nconst categories = Object.entries(grouped).map(([name, items]) => ({ name, items }));\nreturn [{ json: { categories } }];"
      },
      "name": "Group by Category",
      "type": "n8n-nodes-base.code",
      "typeVersion": 2,
      "position": [910, 300]
    },
    {
      "parameters": {
        "respondWith": "json",
        "responseBody": "={{ JSON.stringify($json) }}",
        "options": { "responseCode": 200 }
      },
      "name": "Respond",
      "type": "n8n-nodes-base.respondToWebhook",
      "typeVersion": 1.1,
      "position": [1130, 300]
    }
  ],
  "connections": {
    "Webhook": { "main": [[{ "node": "Read Menu Sheet", "type": "main", "index": 0 }]] },
    "Read Menu Sheet": { "main": [[{ "node": "Filter Available", "type": "main", "index": 0 }]] },
    "Filter Available": { "main": [[{ "node": "Group by Category", "type": "main", "index": 0 }]] },
    "Group by Category": { "main": [[{ "node": "Respond", "type": "main", "index": 0 }]] }
  },
  "settings": { "executionOrder": "v1" },
  "tags": [{ "name": "restaurant-agent" }]
}
```

**Note:** The Google Sheets node requires credentials configured in n8n. The user must:
1. Set up Google Sheets OAuth credentials in n8n
2. Create the Google Spreadsheet with a "Menu" tab
3. Populate sample menu data
4. Set the `GOOGLE_SHEET_ID` environment variable in n8n

**Step 5: Deploy the workflow**

Run: `python setup/n8n_deploy.py n8n-workflows/get-menu.json`
Expected: "Deployed and activated: Restaurant - Get Menu (ID: xxx)"

**Step 6: Add sample data to Google Sheets Menu tab**

Manually add rows to the Menu tab:

| Category | Item Name | Description | Price | Available |
|---|---|---|---|---|
| Appetizers | Spring Rolls | Crispy vegetable rolls with sweet chili dip | 8.99 | Y |
| Appetizers | Loaded Nachos | Tortilla chips with cheese, jalapenos, salsa | 12.99 | Y |
| Mains | Classic Burger | 1/3 lb beef patty with lettuce, tomato, fries | 14.99 | Y |
| Mains | Grilled Chicken | Herb-marinated chicken breast with roasted vegetables | 16.99 | Y |
| Mains | Fish Tacos | Three crispy fish tacos with slaw and lime crema | 15.99 | Y |
| Sides | French Fries | Hand-cut crispy fries | 5.99 | Y |
| Sides | Side Salad | Mixed greens with house vinaigrette | 6.99 | Y |
| Drinks | Soft Drink | Coke, Sprite, or Lemonade | 2.99 | Y |
| Drinks | Iced Tea | Fresh brewed, sweet or unsweet | 3.49 | Y |

**Step 7: Run test to verify it passes**

Run: `pytest tests/test_webhooks.py::TestGetMenu -v`
Expected: PASS

**Step 8: Commit**

```bash
git add n8n-workflows/get-menu.json setup/n8n_deploy.py tests/test_webhooks.py
git commit -m "feat: n8n get-menu webhook workflow with Google Sheets"
```

---

## Task 5: n8n Workflow - save-reservation

**Files:**
- Create: `n8n-workflows/save-reservation.json`
- Modify: `tests/test_webhooks.py`

**Step 1: Write the test**

```python
# append to tests/test_webhooks.py
class TestSaveReservation:
    def test_creates_reservation_successfully(self, webhook_base_url, webhook_headers):
        """POST /save-reservation creates a reservation and returns ID."""
        url = f"{webhook_base_url}/save-reservation"
        payload = {
            "name": "Test User",
            "phone": "+15551234567",
            "party_size": 4,
            "date": "2026-03-15",
            "time": "19:00",
            "special_requests": "Window seat",
        }
        resp = requests.post(url, json=payload, headers=webhook_headers, timeout=10)
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert "reservation_id" in data
        assert data["reservation_id"].startswith("R-")
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_webhooks.py::TestSaveReservation -v`
Expected: FAIL

**Step 3: Create the save-reservation workflow JSON**

The workflow JSON should include:
- Webhook POST trigger at `/save-reservation`
- Google Sheets read to check for conflicts (same date + overlapping time window)
- IF node: conflict found → respond with `{success: false}`
- Generate reservation ID: `R-` + 5-digit padded counter
- Google Sheets append row to Reservations tab
- Google Calendar create event
- Respond with `{success: true, reservation_id: "R-XXXXX"}`

Create `n8n-workflows/save-reservation.json` following the same pattern as get-menu but with POST webhook, conflict check logic, Sheets append, and Calendar event creation.

**Step 4: Deploy the workflow**

Run: `python setup/n8n_deploy.py n8n-workflows/save-reservation.json`

**Step 5: Run test to verify it passes**

Run: `pytest tests/test_webhooks.py::TestSaveReservation -v`
Expected: PASS

**Step 6: Commit**

```bash
git add n8n-workflows/save-reservation.json tests/test_webhooks.py
git commit -m "feat: n8n save-reservation webhook with conflict detection and Calendar"
```

---

## Task 6: n8n Workflow - save-order

**Files:**
- Create: `n8n-workflows/save-order.json`
- Modify: `tests/test_webhooks.py`

**Step 1: Write the test**

```python
# append to tests/test_webhooks.py
class TestSaveOrder:
    def test_creates_order_successfully(self, webhook_base_url, webhook_headers):
        """POST /save-order creates an order and returns ID + total."""
        url = f"{webhook_base_url}/save-order"
        payload = {
            "name": "Test User",
            "phone": "+15551234567",
            "items": [
                {"name": "Classic Burger", "qty": 2, "price": 14.99},
                {"name": "French Fries", "qty": 2, "price": 5.99},
            ],
            "total": 41.96,
        }
        resp = requests.post(url, json=payload, headers=webhook_headers, timeout=10)
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert "order_id" in data
        assert data["order_id"].startswith("ORD-")
        assert "total" in data
        assert "estimated_pickup" in data
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_webhooks.py::TestSaveOrder -v`
Expected: FAIL

**Step 3: Create the save-order workflow JSON**

The workflow:
- Webhook POST trigger at `/save-order`
- Code node to generate order ID (`ORD-` + 5-digit padded counter)
- Google Sheets append row to Orders tab (items serialized as JSON string)
- Respond with `{success: true, order_id, total, estimated_pickup: "25 min"}`

Create `n8n-workflows/save-order.json`.

**Step 4: Deploy and test**

Run: `python setup/n8n_deploy.py n8n-workflows/save-order.json`
Run: `pytest tests/test_webhooks.py::TestSaveOrder -v`
Expected: PASS

**Step 5: Commit**

```bash
git add n8n-workflows/save-order.json tests/test_webhooks.py
git commit -m "feat: n8n save-order webhook with order ID generation"
```

---

## Task 7: n8n Workflow - save-feedback

**Files:**
- Create: `n8n-workflows/save-feedback.json`
- Modify: `tests/test_webhooks.py`

**Step 1: Write the test**

```python
# append to tests/test_webhooks.py
class TestSaveFeedback:
    def test_saves_feedback_successfully(self, webhook_base_url, webhook_headers):
        """POST /save-feedback stores feedback and returns success."""
        url = f"{webhook_base_url}/save-feedback"
        payload = {
            "phone": "+15551234567",
            "feedback_text": "Great food, service was a bit slow",
        }
        resp = requests.post(url, json=payload, headers=webhook_headers, timeout=10)
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_webhooks.py::TestSaveFeedback -v`
Expected: FAIL

**Step 3: Create the save-feedback workflow JSON**

The workflow:
- Webhook POST trigger at `/save-feedback`
- Code node to generate feedback ID (`FB-` + 5-digit padded counter)
- Google Sheets append row to Feedback tab
- Respond with `{success: true}`

Create `n8n-workflows/save-feedback.json`.

**Step 4: Deploy and test**

Run: `python setup/n8n_deploy.py n8n-workflows/save-feedback.json`
Run: `pytest tests/test_webhooks.py::TestSaveFeedback -v`
Expected: PASS

**Step 5: Commit**

```bash
git add n8n-workflows/save-feedback.json tests/test_webhooks.py
git commit -m "feat: n8n save-feedback webhook"
```

---

## Task 8: n8n Workflow - send-confirmation

**Files:**
- Create: `n8n-workflows/send-confirmation.json`
- Modify: `tests/test_webhooks.py`

**Step 1: Write the test**

```python
# append to tests/test_webhooks.py
class TestSendConfirmation:
    def test_sends_confirmation_successfully(self, webhook_base_url, webhook_headers):
        """POST /send-confirmation triggers SMS and returns success."""
        url = f"{webhook_base_url}/send-confirmation"
        payload = {
            "type": "reservation",
            "phone": "+15551234567",
            "reservation_id": "R-00001",
            "details": "Reservation for Jane, party of 4, March 15 at 7:00 PM",
        }
        resp = requests.post(url, json=payload, headers=webhook_headers, timeout=10)
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_webhooks.py::TestSendConfirmation -v`
Expected: FAIL

**Step 3: Create the send-confirmation workflow JSON**

The workflow:
- Webhook POST trigger at `/send-confirmation`
- IF node: check type (reservation vs order)
- Twilio node: send SMS with appropriate message template
- Respond with `{success: true}`

**Note:** Twilio requires credentials in n8n (Account SID, Auth Token, From Number). User must configure Twilio credentials in n8n first.

Create `n8n-workflows/send-confirmation.json`.

**Step 4: Deploy and test**

Run: `python setup/n8n_deploy.py n8n-workflows/send-confirmation.json`
Run: `pytest tests/test_webhooks.py::TestSendConfirmation -v`
Expected: PASS

**Step 5: Commit**

```bash
git add n8n-workflows/send-confirmation.json tests/test_webhooks.py
git commit -m "feat: n8n send-confirmation webhook with Twilio SMS"
```

---

## Task 9: End-to-End Integration Test

**Files:**
- Create: `tests/test_e2e.py`

**Step 1: Write end-to-end test**

```python
# tests/test_e2e.py
"""
End-to-end test: creates a Retell web call to verify
the full flow works (agent greets, tools are callable).
"""
import pytest
import os
from retell import Retell


@pytest.fixture
def retell_client():
    api_key = os.getenv("RETELL_API_KEY")
    if not api_key or api_key == "your_retell_api_key_here":
        pytest.skip("RETELL_API_KEY not configured")
    return Retell(api_key=api_key)


def test_web_call_can_be_created(retell_client):
    """Verify a web call can be created for the restaurant agent."""
    agent_id = os.getenv("RETELL_AGENT_ID")
    if not agent_id:
        pytest.skip("RETELL_AGENT_ID not configured")

    call = retell_client.call.create_web_call(agent_id=agent_id)
    assert call.call_id is not None
    assert call.access_token is not None
    print(f"Web call created: {call.call_id}")
    print(f"Test the agent at: https://app.retellai.com/call/{call.call_id}")


def test_all_webhooks_respond(webhook_base_url, webhook_headers):
    """Smoke test: all 5 webhook endpoints respond."""
    import requests

    endpoints = {
        "GET": ["/get-menu"],
        "POST": [
            "/save-reservation",
            "/save-order",
            "/save-feedback",
            "/send-confirmation",
        ],
    }

    for method, paths in endpoints.items():
        for path in paths:
            url = f"{webhook_base_url}{path}"
            if method == "GET":
                resp = requests.get(url, headers=webhook_headers, timeout=10)
            else:
                resp = requests.post(url, json={}, headers=webhook_headers, timeout=10)
            # We just check the endpoint responds (not 404/502)
            assert resp.status_code in [200, 400, 422], f"{method} {path} returned {resp.status_code}"
```

**Step 2: Run e2e tests**

Run: `pytest tests/test_e2e.py -v`
Expected: PASS (all endpoints respond, web call can be created)

**Step 3: Commit**

```bash
git add tests/test_e2e.py
git commit -m "feat: end-to-end integration tests for all webhooks and Retell agent"
```

---

## Task 10: Documentation and Final Cleanup

**Files:**
- Create: `setup/deploy_all.py` (one-command full deployment)
- Modify: `.env.example` (final version with all variables)

**Step 1: Create deploy_all.py**

```python
# setup/deploy_all.py
"""One-command deployment: sets up Retell + all n8n workflows."""
import os
from retell_conversation_flow import create_conversation_flow
from retell_agent import create_agent
from n8n_deploy import deploy_workflow_file

WORKFLOW_DIR = os.path.join(os.path.dirname(__file__), "..", "n8n-workflows")

def deploy_all():
    print("=== Step 1: Creating Retell Conversation Flow ===")
    flow = create_conversation_flow()

    print("\n=== Step 2: Creating Retell Agent ===")
    os.environ["RETELL_CONVERSATION_FLOW_ID"] = flow.conversation_flow_id
    agent = create_agent()

    print("\n=== Step 3: Deploying n8n Workflows ===")
    workflows = ["get-menu", "save-reservation", "save-order", "save-feedback", "send-confirmation"]
    for name in workflows:
        filepath = os.path.join(WORKFLOW_DIR, f"{name}.json")
        if os.path.exists(filepath):
            deploy_workflow_file(filepath)
        else:
            print(f"  SKIP: {filepath} not found")

    print("\n=== Done! ===")
    print(f"Agent ID: {agent.agent_id}")
    print(f"Conversation Flow ID: {flow.conversation_flow_id}")
    print(f"\nTest your agent: https://app.retellai.com/agents/{agent.agent_id}")

if __name__ == "__main__":
    deploy_all()
```

**Step 2: Run full test suite**

Run: `pytest tests/ -v`
Expected: All tests PASS

**Step 3: Commit**

```bash
git add setup/deploy_all.py .env.example
git commit -m "feat: one-command deployment script and final .env.example"
```

---

## Prerequisites Checklist (for the implementing engineer)

Before starting Task 1, ensure you have:

- [ ] Python 3.11+ installed
- [ ] Retell AI account with API key (dashboard.retellai.com)
- [ ] n8n self-hosted instance running with API access enabled
- [ ] n8n API key (Settings > API > Create API Key)
- [ ] Google Cloud project with Sheets API + Calendar API enabled
- [ ] Google Sheets OAuth credentials configured in n8n
- [ ] Google Spreadsheet created with 4 tabs: Menu, Reservations, Orders, Feedback
- [ ] Twilio account with phone number (for SMS confirmations)
- [ ] Twilio credentials configured in n8n
- [ ] `.env` file populated with all required values

## Dependency Graph

```
Task 1 (scaffolding)
  ├── Task 2 (Retell conversation flow) → Task 3 (Retell agent)
  └── Task 4 (get-menu) ─┐
      Task 5 (save-reservation) ─┤
      Task 6 (save-order) ─┤
      Task 7 (save-feedback) ─┤
      Task 8 (send-confirmation) ─┘── Task 9 (e2e tests) → Task 10 (cleanup)
```

Tasks 2-3 (Retell) and Tasks 4-8 (n8n) can be done in parallel after Task 1.
