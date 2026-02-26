# Restaurant AI Agent Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a voice-powered restaurant AI agent using Retell AI (conversation flow) and n8n (backend webhooks) with Google Sheets/Calendar storage.

**Architecture:** Retell-centric. Retell conversation flow with nodes/edges handles all voice UX. Five n8n webhook workflows handle CRUD + notifications. Google Sheets stores data. Designed for future POS swap.

**Tech Stack:** Python 3.12+ (managed by **uv**), Retell Python SDK, n8n REST API, Google Sheets API (via n8n), Twilio (via n8n), pytest for testing.

**Design Doc:** `docs/plans/2026-02-26-restaurant-ai-agent-design.md`

---

## Architecture Diagram

```mermaid
graph TD
    CALLER["Caller (Phone)"] -->|Voice Call| RETELL["Retell AI Agent"]

    subgraph RETELL_FLOW["Retell Conversation Flow"]
        GREETING["node_greeting<br/>(conversation)"]
        RESERVATION["node_reservation<br/>(conversation)"]
        ORDER["node_order<br/>(conversation)"]
        INFO["node_info<br/>(conversation)"]
        FEEDBACK["node_feedback<br/>(conversation)"]
        ANYTHING["node_anything_else<br/>(conversation)"]

        GREETING -->|"wants reservation"| RESERVATION
        GREETING -->|"wants to order"| ORDER
        GREETING -->|"asks about hours/location"| INFO
        GREETING -->|"wants to give feedback"| FEEDBACK

        RESERVATION -->|"reservation saved"| ANYTHING
        ORDER -->|"order saved"| ANYTHING
        INFO -->|"question answered"| ANYTHING
        FEEDBACK -->|"feedback saved"| ANYTHING

        ANYTHING -->|"more help needed"| GREETING
        ANYTHING -->|"done → end_call"| END_CALL["End Call"]
    end

    RETELL -->|"Tool Calls (HTTP)"| N8N

    subgraph N8N["n8n Backend (Self-Hosted)"]
        WH1["GET /webhook/get-menu"]
        WH2["POST /webhook/save-reservation"]
        WH3["POST /webhook/save-order"]
        WH4["POST /webhook/save-feedback"]
        WH5["POST /webhook/send-confirmation"]
    end

    N8N --> SHEETS["Google Sheets<br/>(Menu, Reservations, Orders, Feedback)"]
    N8N --> CALENDAR["Google Calendar<br/>(Reservation Events)"]
    N8N --> TWILIO["Twilio SMS<br/>(Confirmations)"]
```

## Conversation Flow Detail

```mermaid
stateDiagram-v2
    [*] --> Greeting

    Greeting --> Reservation: "book a table / reservation"
    Greeting --> Order: "order / menu / food"
    Greeting --> Info: "hours / location / parking"
    Greeting --> Feedback: "feedback / complaint"

    state Reservation {
        [*] --> CollectName
        CollectName --> CollectPartySize
        CollectPartySize --> CollectDate
        CollectDate --> CollectTime
        CollectTime --> CollectSpecialRequests
        CollectSpecialRequests --> ConfirmDetails
        ConfirmDetails --> SaveReservation: "confirmed"
        ConfirmDetails --> CollectDate: "change needed"
        SaveReservation --> SendConfirmation
        SendConfirmation --> [*]
    }

    state Order {
        [*] --> FetchMenu: "get_menu tool"
        FetchMenu --> ReadMenu
        ReadMenu --> CollectItems
        CollectItems --> CollectItems: "add more items"
        CollectItems --> ConfirmOrder: "done ordering"
        ConfirmOrder --> CollectPickupName
        CollectPickupName --> SaveOrder: "save_order tool"
        SaveOrder --> [*]
    }

    state Info {
        [*] --> AnswerQuestion: "from global prompt"
        AnswerQuestion --> [*]
    }

    state Feedback {
        [*] --> ListenFeedback
        ListenFeedback --> SaveFeedback: "save_feedback tool"
        SaveFeedback --> [*]
    }

    Reservation --> AnythingElse
    Order --> AnythingElse
    Info --> AnythingElse
    Feedback --> AnythingElse

    AnythingElse --> Greeting: "yes, more help"
    AnythingElse --> [*]: "no, goodbye → end_call"
```

## Retell Conversation Flow Node Types Reference

All 11 node types available in Retell's conversation flow editor:

| Node Type | `type` value | Purpose | Used in Our Flow? |
|---|---|---|---|
| **Conversation** | `conversation` | Standard conversational node with prompt instructions and edges to other nodes | Yes - all 6 nodes |
| **End** | `end` | Terminates the conversation flow | No - we use the `end_call` tool instead |
| **Function** | `function` | Executes a function/tool call as a discrete step (not inline) | No - tools are called inline from conversation nodes |
| **Transfer Call** | `transfer_call` | Transfers the call to another phone number | No - future: transfer to human staff |
| **Press Digit** | `press_digit` | Sends DTMF tones (keypad presses) | No |
| **Branch** | `branch` | Programmatic branching based on conditions (not LLM-driven) | No - we use LLM-driven edges |
| **SMS** | `sms` | Sends an SMS message mid-conversation | No - we use n8n/Twilio for SMS |
| **Extract Dynamic Variables** | `extract_dynamic_variables` | Extracts and stores variables from the conversation | No - the LLM extracts inline |
| **Agent Swap** | `agent_swap` | Swaps to a different Retell agent mid-call | No - single agent |
| **MCP** | `mcp` | Calls an MCP (Model Context Protocol) server | No - we use custom HTTP tools |
| **Component** | `component` | Reusable sub-flow that can be embedded in multiple flows | No - could refactor later |

### Node Structure (conversation type - what we use)

```json
{
  "id": "node_greeting",
  "type": "conversation",
  "instruction": {
    "type": "prompt",
    "text": "Your prompt instructions here..."
  },
  "edges": [
    {
      "id": "edge_to_reservation",
      "destination_node_id": "node_reservation",
      "transition_condition": {
        "type": "prompt",
        "prompt": "Condition describing when to transition"
      }
    }
  ]
}
```

---

## Dependency Graph

```mermaid
graph LR
    T1["Task 1<br/>Scaffolding (uv)"] --> T2["Task 2<br/>Retell Flow"]
    T1 --> T4["Task 4<br/>get-menu"]
    T1 --> T5["Task 5<br/>save-reservation"]
    T1 --> T6["Task 6<br/>save-order"]
    T1 --> T7["Task 7<br/>save-feedback"]
    T1 --> T8["Task 8<br/>send-confirmation"]
    T2 --> T3["Task 3<br/>Retell Agent"]
    T3 --> T9["Task 9<br/>E2E Tests"]
    T4 --> T9
    T5 --> T9
    T6 --> T9
    T7 --> T9
    T8 --> T9
    T9 --> T10["Task 10<br/>Deploy Script"]

    style T1 fill:#e1f5fe
    style T2 fill:#f3e5f5
    style T3 fill:#f3e5f5
    style T4 fill:#e8f5e9
    style T5 fill:#e8f5e9
    style T6 fill:#e8f5e9
    style T7 fill:#e8f5e9
    style T8 fill:#e8f5e9
    style T9 fill:#fff3e0
    style T10 fill:#fce4ec
```

**Parallel tracks after Task 1:**
- Track A (purple): Tasks 2-3 (Retell setup)
- Track B (green): Tasks 4-8 (n8n workflows) - all independent of each other

---

## Task 1: Project Scaffolding

**Files:**
- Create: `pyproject.toml`
- Create: `setup/config.py`
- Create: `setup/__init__.py`
- Create: `tests/__init__.py`
- Create: `tests/conftest.py`
- Modify: `.env.example` (fix placeholder values)

**Step 1: Create directory structure**

```bash
mkdir -p setup tests n8n-workflows diagrams
```

**Step 2: Initialize project with uv**

Run: `uv init --name restaurant-agent --python 3.12`

This creates `pyproject.toml` and `.python-version`.

**Step 3: Add dependencies with uv**

```bash
uv add retell-sdk python-dotenv requests
uv add --group dev pytest pytest-asyncio
```

**Step 4: Verify uv setup**

Run: `uv run python --version`
Expected: `Python 3.12.x`

**Step 5: Create setup/config.py**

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

**Step 6: Update .env.example with all required variables**

```bash
# Retell AI
RETELL_API_KEY=your_retell_api_key_here
RETELL_AGENT_ID=
RETELL_CONVERSATION_FLOW_ID=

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

**Step 7: Create tests/conftest.py**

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

**Step 8: Create .env from .env.example**

Run: `cp .env.example .env`
Then: user edits `.env` with their actual credentials.

**Step 9: Verify test runner works**

Run: `uv run pytest --co`
Expected: "no tests ran" (collection only, no errors)

**Step 10: Commit**

```bash
git add pyproject.toml .python-version uv.lock setup/ tests/ .env.example n8n-workflows/.gitkeep diagrams/.gitkeep
git commit -m "feat: project scaffolding with uv, config, and test fixtures"
```

---

## Task 2: Retell Conversation Flow Setup + Auto-Diagram Generation

**Files:**
- Create: `setup/retell_conversation_flow.py`
- Create: `setup/generate_flow_diagram.py`
- Create: `tests/test_retell_setup.py`
- Auto-generated: `diagrams/conversation-flow.mmd` (Mermaid source)
- Auto-generated: `diagrams/conversation-flow.md` (rendered preview)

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
    assert len(flows) >= 1
    flow = flows[0]
    assert flow.start_node_id is not None
    assert flow.nodes is not None


def test_diagram_generation():
    """Verify diagram generator produces valid Mermaid from a mock flow."""
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "setup"))
    from generate_flow_diagram import generate_mermaid

    mock_flow = {
        "conversation_flow_id": "cf_test",
        "version": 1,
        "start_node_id": "node_a",
        "nodes": [
            {
                "id": "node_a",
                "type": "conversation",
                "instruction": {"type": "prompt", "text": "Greet the caller"},
                "edges": [
                    {
                        "id": "edge_1",
                        "destination_node_id": "node_b",
                        "transition_condition": {"type": "prompt", "prompt": "wants help"},
                    }
                ],
            },
            {
                "id": "node_b",
                "type": "conversation",
                "instruction": {"type": "prompt", "text": "Help the caller"},
                "edges": [],
            },
        ],
        "tools": [{"name": "test_tool", "type": "custom"}],
    }

    mermaid = generate_mermaid(mock_flow)
    assert "flowchart TD" in mermaid
    assert "node_a" in mermaid
    assert "node_b" in mermaid
    assert "wants help" in mermaid
    assert "test_tool" in mermaid


def test_diagram_files_exist_after_setup():
    """Verify diagram files are generated in diagrams/ folder."""
    diagrams_dir = os.path.join(os.path.dirname(__file__), "..", "diagrams")
    mmd_path = os.path.join(diagrams_dir, "conversation-flow.mmd")
    md_path = os.path.join(diagrams_dir, "conversation-flow.md")

    if not os.path.exists(mmd_path):
        pytest.skip("Diagrams not generated yet (run setup/retell_conversation_flow.py first)")

    assert os.path.exists(mmd_path)
    assert os.path.exists(md_path)

    with open(mmd_path) as f:
        content = f.read()
    assert "flowchart TD" in content
    assert "node_greeting" in content
```

**Step 2: Create the diagram generator**

This module parses any Retell conversation flow object and generates Mermaid UML diagrams. It's called automatically after every flow upload/update.

```python
# setup/generate_flow_diagram.py
"""
Auto-generates Mermaid UML diagrams from a Retell conversation flow.
Called after every flow create/update to keep diagrams in sync.

Output:
  diagrams/conversation-flow.mmd  - Raw Mermaid source
  diagrams/conversation-flow.md   - Markdown with embedded Mermaid (GitHub-renderable)
"""
import os
import json
from datetime import datetime, timezone

DIAGRAM_DIR = os.path.join(os.path.dirname(__file__), "..", "diagrams")


def _sanitize_label(text: str, max_len: int = 40) -> str:
    """Truncate and escape text for Mermaid labels."""
    text = text.replace('"', "'").replace("\n", " ").strip()
    if len(text) > max_len:
        text = text[: max_len - 3] + "..."
    return text


def _node_shape(node_type: str, node_id: str, label: str) -> str:
    """Return Mermaid node definition with shape based on type."""
    shapes = {
        "conversation": f'{node_id}["{label}"]',
        "end": f'{node_id}(("{label}"))',
        "function": f'{node_id}{{{{"{label}"}}}}',
        "transfer_call": f'{node_id}>"{label}"]',
        "press_digit": f'{node_id}[/"{label}"\\]',
        "branch": f'{node_id}{{"{label}"}}',
        "sms": f'{node_id}[\\"{label}"/]',
        "extract_dynamic_variables": f'{node_id}(["{label}"])',
        "agent_swap": f'{node_id}[["{label}"]]',
        "mcp": f'{node_id}[("{label}")]',
        "component": f'{node_id}("{label}")',
    }
    return shapes.get(node_type, f'{node_id}["{label}"]')


def _node_style(node_type: str) -> str:
    """Return Mermaid style class for node type."""
    styles = {
        "conversation": "fill:#e3f2fd,stroke:#1565c0,color:#0d47a1",
        "end": "fill:#ffebee,stroke:#c62828,color:#b71c1c",
        "function": "fill:#fff3e0,stroke:#e65100,color:#bf360c",
        "transfer_call": "fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c",
        "branch": "fill:#e8f5e9,stroke:#2e7d32,color:#1b5e20",
        "sms": "fill:#fce4ec,stroke:#880e4f,color:#880e4f",
    }
    return styles.get(node_type, "fill:#f5f5f5,stroke:#616161,color:#212121")


def generate_mermaid(flow) -> str:
    """
    Generate a Mermaid flowchart from a Retell conversation flow object.

    Args:
        flow: Retell ConversationFlowResponse object (has .nodes, .tools,
              .start_node_id, .global_prompt, etc.)
              OR a dict with the same structure.

    Returns:
        Mermaid diagram source as a string.
    """
    # Normalize: support both SDK object and dict
    if hasattr(flow, "nodes"):
        nodes = flow.nodes or []
        tools = flow.tools or []
        start_id = flow.start_node_id
        flow_id = getattr(flow, "conversation_flow_id", "unknown")
    else:
        nodes = flow.get("nodes", [])
        tools = flow.get("tools", [])
        start_id = flow.get("start_node_id", "")
        flow_id = flow.get("conversation_flow_id", "unknown")

    lines = [
        "%%{init: {'theme': 'base', 'themeVariables': {'primaryColor': '#e3f2fd'}}}%%",
        "flowchart TD",
        "",
        f"    START(( )) -->|start| {start_id}",
        "",
    ]

    # Track node types for styling
    node_types = {}

    # Generate nodes
    for node in nodes:
        if isinstance(node, dict):
            nid = node.get("id", "unknown")
            ntype = node.get("type", "conversation")
            instruction = node.get("instruction", {})
            prompt_text = instruction.get("text", nid) if isinstance(instruction, dict) else str(instruction)
            edges = node.get("edges", [])
        else:
            nid = getattr(node, "id", "unknown")
            ntype = getattr(node, "type", "conversation")
            instruction = getattr(node, "instruction", None)
            prompt_text = getattr(instruction, "text", nid) if instruction else nid
            edges = getattr(node, "edges", []) or []

        # Create short label from first line of prompt
        first_line = prompt_text.split("\n")[0] if prompt_text else nid
        label = _sanitize_label(first_line)
        node_types[nid] = ntype

        lines.append(f"    {_node_shape(ntype, nid, label)}")

        # Generate edges
        for edge in edges:
            if isinstance(edge, dict):
                dest = edge.get("destination_node_id", "?")
                condition = edge.get("transition_condition", {})
                edge_label = condition.get("prompt", "") if isinstance(condition, dict) else ""
            else:
                dest = getattr(edge, "destination_node_id", "?")
                condition = getattr(edge, "transition_condition", None)
                edge_label = getattr(condition, "prompt", "") if condition else ""

            edge_label = _sanitize_label(edge_label, 35)
            if edge_label:
                lines.append(f'    {nid} -->|"{edge_label}"| {dest}')
            else:
                lines.append(f"    {nid} --> {dest}")

        lines.append("")

    # Add styling
    lines.append("    %% Node styles by type")
    for nid, ntype in node_types.items():
        style = _node_style(ntype)
        lines.append(f"    style {nid} {style}")

    lines.append("    style START fill:#4caf50,stroke:#2e7d32,color:#fff")

    # Add tools legend as a subgraph
    if tools:
        lines.append("")
        lines.append("    subgraph TOOLS[Available Tools]")
        lines.append("        direction LR")
        for tool in tools:
            if isinstance(tool, dict):
                tname = tool.get("name", "?")
                ttype = tool.get("type", "?")
            else:
                tname = getattr(tool, "name", "?")
                ttype = getattr(tool, "type", "?")
            lines.append(f'        tool_{tname}["{tname}<br/>({ttype})"]')
        lines.append("    end")
        lines.append("    style TOOLS fill:#f5f5f5,stroke:#bdbdbd")

    return "\n".join(lines)


def generate_markdown(flow, mermaid_source: str) -> str:
    """Generate a Markdown document wrapping the Mermaid diagram with metadata."""
    if hasattr(flow, "conversation_flow_id"):
        flow_id = flow.conversation_flow_id
        version = getattr(flow, "version", "?")
        node_count = len(flow.nodes) if flow.nodes else 0
        tool_count = len(flow.tools) if flow.tools else 0
    else:
        flow_id = flow.get("conversation_flow_id", "unknown")
        version = flow.get("version", "?")
        node_count = len(flow.get("nodes", []))
        tool_count = len(flow.get("tools", []))

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    return f"""# Conversation Flow Diagram

> Auto-generated by `setup/generate_flow_diagram.py` — do not edit manually.
> Re-generated on every flow upload/update.

**Flow ID:** `{flow_id}`
**Version:** {version}
**Nodes:** {node_count}
**Tools:** {tool_count}
**Last Updated:** {now}

## Flow Diagram

```mermaid
{mermaid_source}
```

## Node Type Legend

| Shape | Type | Description |
|---|---|---|
| Rectangle | `conversation` | Standard conversational node |
| Double circle | `end` | End the conversation |
| Hexagon | `function` | Execute a function call |
| Flag | `transfer_call` | Transfer to another number |
| Trapezoid | `press_digit` | Send DTMF tones |
| Diamond | `branch` | Programmatic branching |
| Inv. trapezoid | `sms` | Send SMS mid-call |
| Stadium | `extract_dynamic_variables` | Extract variables |
| Double bracket | `agent_swap` | Swap to different agent |
| Cylindrical | `mcp` | MCP server call |
| Rounded | `component` | Reusable sub-flow |
"""


def save_diagrams(flow) -> tuple[str, str]:
    """
    Generate and save both .mmd and .md diagram files.
    Returns (mmd_path, md_path).
    """
    os.makedirs(DIAGRAM_DIR, exist_ok=True)

    mermaid_source = generate_mermaid(flow)

    mmd_path = os.path.join(DIAGRAM_DIR, "conversation-flow.mmd")
    with open(mmd_path, "w") as f:
        f.write(mermaid_source)

    md_content = generate_markdown(flow, mermaid_source)
    md_path = os.path.join(DIAGRAM_DIR, "conversation-flow.md")
    with open(md_path, "w") as f:
        f.write(md_content)

    print(f"  Diagrams saved:")
    print(f"    Mermaid source: {mmd_path}")
    print(f"    Markdown preview: {md_path}")

    return mmd_path, md_path


if __name__ == "__main__":
    # Standalone usage: read flow from Retell API and generate diagrams
    from retell import Retell
    from dotenv import load_dotenv

    load_dotenv()

    client = Retell(api_key=os.getenv("RETELL_API_KEY"))
    flow_id = os.getenv("RETELL_CONVERSATION_FLOW_ID")
    if not flow_id:
        print("ERROR: Set RETELL_CONVERSATION_FLOW_ID in .env")
        exit(1)

    flow = client.conversation_flow.retrieve(flow_id)
    save_diagrams(flow)
    print("Done! View diagrams/conversation-flow.md in GitHub or any Mermaid viewer.")
```

**Step 3: Run test to verify it fails**

Run: `uv run pytest tests/test_retell_setup.py -v`
Expected: FAIL (no conversation flow exists yet)

**Step 4: Create the conversation flow setup script**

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

    # Auto-generate UML diagram
    from generate_flow_diagram import save_diagrams
    save_diagrams(flow)

    return flow


if __name__ == "__main__":
    flow = create_conversation_flow()
    print(f"\nAdd this to your .env:")
    print(f"RETELL_CONVERSATION_FLOW_ID={flow.conversation_flow_id}")
```

**Step 5: Run the setup script**

Run: `uv run python setup/retell_conversation_flow.py`
Expected: Prints conversation flow ID AND generates diagrams:
```
Conversation Flow created!
  ID: cf_xxxxx
  Version: 1
  Start node: node_greeting
  Nodes: 6
  Diagrams saved:
    Mermaid source: diagrams/conversation-flow.mmd
    Markdown preview: diagrams/conversation-flow.md

Add this to your .env:
RETELL_CONVERSATION_FLOW_ID=cf_xxxxx
```

**Step 6: Verify diagrams were generated**

Run: `cat diagrams/conversation-flow.mmd | head -20`
Expected: Valid Mermaid flowchart source starting with `%%{init:` and `flowchart TD`

Run: `cat diagrams/conversation-flow.md | head -15`
Expected: Markdown with flow metadata and embedded Mermaid block

**Step 7: You can also regenerate diagrams standalone at any time**

Run: `uv run python setup/generate_flow_diagram.py`
This fetches the current flow from Retell API and regenerates both diagram files.

**Step 8: Run test to verify it passes**

Run: `uv run pytest tests/test_retell_setup.py -v`
Expected: PASS

**Step 9: Commit**

```bash
git add setup/retell_conversation_flow.py setup/generate_flow_diagram.py tests/test_retell_setup.py diagrams/
git commit -m "feat: Retell conversation flow setup with auto-generated UML diagrams"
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

Run: `uv run pytest tests/test_retell_setup.py::test_agent_exists_with_conversation_flow -v`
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

Run: `uv run python setup/retell_agent.py`
Expected: Prints agent ID. Copy to `.env`.

**Step 5: Run test to verify it passes**

Run: `uv run pytest tests/test_retell_setup.py -v`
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

**n8n Workflow Diagram:**

```mermaid
graph LR
    A["Webhook<br/>GET /get-menu"] --> B["Google Sheets<br/>Read 'Menu' tab"]
    B --> C["Filter<br/>Available = Y"]
    C --> D["Code<br/>Group by Category"]
    D --> E["Respond to Webhook<br/>{categories: [...]}"]
```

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

Run: `uv run pytest tests/test_webhooks.py::TestGetMenu -v`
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
        print("Usage: uv run python setup/n8n_deploy.py <workflow.json>")
        sys.exit(1)
    deploy_workflow_file(sys.argv[1])
```

**Step 4: Create the get-menu workflow JSON**

Create `n8n-workflows/get-menu.json` with nodes:
- Webhook GET `/get-menu` (header auth)
- Google Sheets read "Menu" tab
- Filter node: Available = "Y"
- Code node: group items by Category into `{categories: [{name, items: [{name, price, description}]}]}`
- Respond to Webhook: return the JSON

**Step 5: Deploy the workflow**

Run: `uv run python setup/n8n_deploy.py n8n-workflows/get-menu.json`
Expected: "Deployed and activated: Restaurant - Get Menu (ID: xxx)"

**Step 6: Populate Google Sheets Menu tab with sample data**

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

Run: `uv run pytest tests/test_webhooks.py::TestGetMenu -v`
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

**n8n Workflow Diagram:**

```mermaid
graph LR
    A["Webhook<br/>POST /save-reservation"] --> B["Google Sheets<br/>Read 'Reservations'<br/>filter by date/time"]
    B --> C{"Conflict<br/>found?"}
    C -->|Yes| D["Respond<br/>{success: false}"]
    C -->|No| E["Code<br/>Generate R-XXXXX"]
    E --> F["Google Sheets<br/>Append row"]
    F --> G["Google Calendar<br/>Create event"]
    G --> H["Respond<br/>{success: true,<br/>reservation_id}"]
```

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

Run: `uv run pytest tests/test_webhooks.py::TestSaveReservation -v`
Expected: FAIL

**Step 3: Create `n8n-workflows/save-reservation.json`**

Nodes: Webhook POST, Sheets read (conflict check), IF node, Code (generate ID), Sheets append, Calendar create event, Respond to Webhook.

**Step 4: Deploy and test**

Run: `uv run python setup/n8n_deploy.py n8n-workflows/save-reservation.json`
Run: `uv run pytest tests/test_webhooks.py::TestSaveReservation -v`
Expected: PASS

**Step 5: Commit**

```bash
git add n8n-workflows/save-reservation.json tests/test_webhooks.py
git commit -m "feat: n8n save-reservation webhook with conflict detection and Calendar"
```

---

## Task 6: n8n Workflow - save-order

**Files:**
- Create: `n8n-workflows/save-order.json`
- Modify: `tests/test_webhooks.py`

**n8n Workflow Diagram:**

```mermaid
graph LR
    A["Webhook<br/>POST /save-order"] --> B["Code<br/>Generate ORD-XXXXX<br/>+ calculate total"]
    B --> C["Google Sheets<br/>Append to 'Orders'"]
    C --> D["Respond<br/>{success: true,<br/>order_id, total,<br/>estimated_pickup}"]
```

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

**Step 2: Run test, create workflow, deploy, test, commit**

Run: `uv run pytest tests/test_webhooks.py::TestSaveOrder -v` (FAIL)
Create `n8n-workflows/save-order.json`
Run: `uv run python setup/n8n_deploy.py n8n-workflows/save-order.json`
Run: `uv run pytest tests/test_webhooks.py::TestSaveOrder -v` (PASS)

```bash
git add n8n-workflows/save-order.json tests/test_webhooks.py
git commit -m "feat: n8n save-order webhook with order ID generation"
```

---

## Task 7: n8n Workflow - save-feedback

**Files:**
- Create: `n8n-workflows/save-feedback.json`
- Modify: `tests/test_webhooks.py`

**n8n Workflow Diagram:**

```mermaid
graph LR
    A["Webhook<br/>POST /save-feedback"] --> B["Code<br/>Generate FB-XXXXX"]
    B --> C["Google Sheets<br/>Append to 'Feedback'"]
    C --> D["Respond<br/>{success: true}"]
```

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

**Step 2: Run test, create workflow, deploy, test, commit**

Run: `uv run pytest tests/test_webhooks.py::TestSaveFeedback -v` (FAIL)
Create `n8n-workflows/save-feedback.json`
Run: `uv run python setup/n8n_deploy.py n8n-workflows/save-feedback.json`
Run: `uv run pytest tests/test_webhooks.py::TestSaveFeedback -v` (PASS)

```bash
git add n8n-workflows/save-feedback.json tests/test_webhooks.py
git commit -m "feat: n8n save-feedback webhook"
```

---

## Task 8: n8n Workflow - send-confirmation

**Files:**
- Create: `n8n-workflows/send-confirmation.json`
- Modify: `tests/test_webhooks.py`

**n8n Workflow Diagram:**

```mermaid
graph LR
    A["Webhook<br/>POST /send-confirmation"] --> B{"Type?"}
    B -->|reservation| C["Twilio SMS<br/>'Your reservation<br/>is confirmed...'"]
    B -->|order| D["Twilio SMS<br/>'Your order #ORD-XXX<br/>is confirmed...'"]
    C --> E["Respond<br/>{success: true}"]
    D --> E
```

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

**Step 2: Run test, create workflow, deploy, test, commit**

**Note:** Twilio requires credentials in n8n (Account SID, Auth Token, From Number). Configure in n8n Settings > Credentials first.

Run: `uv run pytest tests/test_webhooks.py::TestSendConfirmation -v` (FAIL)
Create `n8n-workflows/send-confirmation.json`
Run: `uv run python setup/n8n_deploy.py n8n-workflows/send-confirmation.json`
Run: `uv run pytest tests/test_webhooks.py::TestSendConfirmation -v` (PASS)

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
End-to-end tests: verify Retell agent + all n8n webhooks work together.
"""
import pytest
import requests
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
    """Smoke test: all 5 webhook endpoints respond (not 404/502)."""
    endpoints = {
        "GET": ["/get-menu"],
        "POST": ["/save-reservation", "/save-order", "/save-feedback", "/send-confirmation"],
    }

    for method, paths in endpoints.items():
        for path in paths:
            url = f"{webhook_base_url}{path}"
            if method == "GET":
                resp = requests.get(url, headers=webhook_headers, timeout=10)
            else:
                resp = requests.post(url, json={}, headers=webhook_headers, timeout=10)
            assert resp.status_code in [200, 400, 422], f"{method} {path} returned {resp.status_code}"
```

**Step 2: Run e2e tests**

Run: `uv run pytest tests/test_e2e.py -v`
Expected: PASS

**Step 3: Commit**

```bash
git add tests/test_e2e.py
git commit -m "feat: end-to-end integration tests for all webhooks and Retell agent"
```

---

## Task 10: Deployment Script and Final Cleanup

**Files:**
- Create: `setup/deploy_all.py`
- Modify: `.env.example` (final version)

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

Run: `uv run pytest tests/ -v`
Expected: All tests PASS

**Step 3: Commit**

```bash
git add setup/deploy_all.py .env.example
git commit -m "feat: one-command deployment script and final config"
```

---

## Prerequisites Checklist

Before starting Task 1, ensure you have:

- [ ] **uv** installed (`curl -LsSf https://astral.sh/uv/install.sh | sh`)
- [ ] Python 3.12+ (uv will manage this)
- [ ] Retell AI account with API key (dashboard.retellai.com)
- [ ] n8n self-hosted instance running with API access enabled
- [ ] n8n API key (Settings > API > Create API Key)
- [ ] Google Cloud project with Sheets API + Calendar API enabled
- [ ] Google Sheets OAuth credentials configured in n8n
- [ ] Google Spreadsheet created with 4 tabs: Menu, Reservations, Orders, Feedback
- [ ] Twilio account with phone number (for SMS confirmations)
- [ ] Twilio credentials configured in n8n
- [ ] `.env` file populated with all required values
