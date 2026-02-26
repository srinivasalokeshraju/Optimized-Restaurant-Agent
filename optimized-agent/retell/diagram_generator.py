"""
Auto-generates Mermaid UML diagrams from a Retell conversation flow.
Called after every flow create/update to keep diagrams in sync.

Output:
  diagrams/conversation-flow.mmd  - Raw Mermaid source
  diagrams/conversation-flow.md   - Markdown with embedded Mermaid (GitHub-renderable)
"""
import os
from datetime import datetime, timezone

DIAGRAM_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "diagrams")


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

> Auto-generated by `optimized-agent/retell/diagram_generator.py` — do not edit manually.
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
