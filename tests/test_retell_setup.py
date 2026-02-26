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
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "diagram_generator",
        os.path.join(os.path.dirname(__file__), "..", "optimized-agent", "retell", "diagram_generator.py"),
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    generate_mermaid = mod.generate_mermaid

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
        pytest.skip("Diagrams not generated yet (run optimized-agent/retell/conversation_flow.py first)")

    assert os.path.exists(mmd_path)
    assert os.path.exists(md_path)

    with open(mmd_path) as f:
        content = f.read()
    assert "flowchart TD" in content
    assert "node_greeting" in content


def test_agent_exists_with_conversation_flow(retell_client):
    """Verify agent is created and linked to conversation flow."""
    agent_id = os.getenv("RETELL_AGENT_ID")
    if not agent_id:
        pytest.skip("RETELL_AGENT_ID not configured")
    agent = retell_client.agent.retrieve(agent_id)
    assert agent.agent_name is not None
    assert agent.voice_id is not None
