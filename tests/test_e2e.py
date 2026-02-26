"""End-to-end integration tests.

These tests verify the full setup pipeline works:
- Retell conversation flow creation
- Retell agent creation
- n8n workflow deployment
- Webhook smoke tests

All tests SKIP gracefully when services are not configured.
"""
import os
import json
import pytest
import requests


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def retell_configured():
    """Skip if Retell API key is not set."""
    key = os.getenv("RETELL_API_KEY")
    if not key or key == "your_retell_api_key_here":
        pytest.skip("RETELL_API_KEY not configured")
    return key


@pytest.fixture
def n8n_configured(webhook_base_url):
    """Skip if n8n is not reachable."""
    try:
        requests.get(webhook_base_url, timeout=3)
    except (requests.ConnectionError, requests.Timeout):
        pytest.skip(f"n8n not reachable at {webhook_base_url}")


# ---------------------------------------------------------------------------
# Retell E2E
# ---------------------------------------------------------------------------

class TestRetellE2E:
    def test_conversation_flow_has_required_nodes(self, retell_configured):
        """Conversation flow must have greeting, reservation, order, info, feedback, anything_else nodes."""
        from retell import Retell

        client = Retell(api_key=retell_configured)
        flow_id = os.getenv("RETELL_CONVERSATION_FLOW_ID")
        if not flow_id:
            pytest.skip("RETELL_CONVERSATION_FLOW_ID not set")

        flow = client.conversation_flow.retrieve(flow_id)
        node_ids = {n.id for n in flow.nodes}
        expected = {
            "node_greeting",
            "node_reservation",
            "node_order",
            "node_info",
            "node_feedback",
            "node_anything_else",
        }
        assert expected.issubset(node_ids), f"Missing nodes: {expected - node_ids}"

    def test_conversation_flow_has_required_tools(self, retell_configured):
        """Conversation flow must define get_menu, save_reservation, save_order, save_feedback, send_confirmation."""
        from retell import Retell

        client = Retell(api_key=retell_configured)
        flow_id = os.getenv("RETELL_CONVERSATION_FLOW_ID")
        if not flow_id:
            pytest.skip("RETELL_CONVERSATION_FLOW_ID not set")

        flow = client.conversation_flow.retrieve(flow_id)
        tool_names = {t.name for t in flow.tools}
        expected = {
            "get_menu",
            "save_reservation",
            "save_order",
            "save_feedback",
            "send_confirmation",
        }
        assert expected.issubset(tool_names), f"Missing tools: {expected - tool_names}"

    def test_agent_linked_to_conversation_flow(self, retell_configured):
        """Agent must be linked to the conversation flow."""
        from retell import Retell

        client = Retell(api_key=retell_configured)
        agent_id = os.getenv("RETELL_AGENT_ID")
        if not agent_id:
            pytest.skip("RETELL_AGENT_ID not set")

        agent = client.agent.retrieve(agent_id)
        assert agent.response_engine is not None
        engine = agent.response_engine
        if hasattr(engine, "type"):
            assert engine.type == "conversation-flow"


# ---------------------------------------------------------------------------
# n8n Webhook smoke tests
# ---------------------------------------------------------------------------

class TestWebhookSmoke:
    """Quick smoke tests hitting each n8n webhook once."""

    def test_get_menu_returns_200(self, n8n_configured, webhook_base_url, webhook_headers):
        resp = requests.get(f"{webhook_base_url}/get-menu", headers=webhook_headers, timeout=10)
        assert resp.status_code == 200
        assert "categories" in resp.json()

    def test_save_reservation_returns_id(self, n8n_configured, webhook_base_url, webhook_headers):
        payload = {
            "name": "E2E Test",
            "phone": "+15550000000",
            "party_size": 2,
            "date": "2026-12-31",
            "time": "18:00",
        }
        resp = requests.post(
            f"{webhook_base_url}/save-reservation",
            json=payload,
            headers=webhook_headers,
            timeout=10,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert data["reservation_id"].startswith("R-")

    def test_save_order_returns_total(self, n8n_configured, webhook_base_url, webhook_headers):
        payload = {
            "name": "E2E Test",
            "phone": "+15550000000",
            "items": [{"name": "Test Item", "qty": 1, "price": 9.99}],
            "total": 9.99,
        }
        resp = requests.post(
            f"{webhook_base_url}/save-order",
            json=payload,
            headers=webhook_headers,
            timeout=10,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert data["order_id"].startswith("ORD-")

    def test_save_feedback_succeeds(self, n8n_configured, webhook_base_url, webhook_headers):
        payload = {"phone": "+15550000000", "feedback_text": "E2E test feedback"}
        resp = requests.post(
            f"{webhook_base_url}/save-feedback",
            json=payload,
            headers=webhook_headers,
            timeout=10,
        )
        assert resp.status_code == 200
        assert resp.json()["success"] is True

    def test_send_confirmation_succeeds(self, n8n_configured, webhook_base_url, webhook_headers):
        payload = {
            "type": "reservation",
            "phone": "+15550000000",
            "reservation_id": "R-00000",
            "details": "E2E test confirmation",
        }
        resp = requests.post(
            f"{webhook_base_url}/send-confirmation",
            json=payload,
            headers=webhook_headers,
            timeout=10,
        )
        assert resp.status_code == 200
        assert resp.json()["success"] is True


# ---------------------------------------------------------------------------
# n8n Workflow JSON validation (offline)
# ---------------------------------------------------------------------------

class TestWorkflowJSON:
    """Validate workflow JSONs in optimized-agent/n8n/workflows/."""

    WORKFLOW_DIR = os.path.join(os.path.dirname(__file__), "..", "optimized-agent", "n8n", "workflows")
    EXPECTED_WORKFLOWS = [
        "get-menu.json",
        "save-reservation.json",
        "save-order.json",
        "save-feedback.json",
        "send-confirmation.json",
    ]

    def test_all_workflow_files_exist(self):
        for filename in self.EXPECTED_WORKFLOWS:
            path = os.path.join(self.WORKFLOW_DIR, filename)
            assert os.path.exists(path), f"Missing workflow file: {filename}"

    @pytest.mark.parametrize("filename", EXPECTED_WORKFLOWS)
    def test_workflow_json_valid(self, filename):
        path = os.path.join(self.WORKFLOW_DIR, filename)
        with open(path) as f:
            data = json.load(f)
        assert "name" in data
        assert "nodes" in data
        assert "connections" in data
        assert len(data["nodes"]) >= 2  # at least webhook + one other node

    @pytest.mark.parametrize("filename", EXPECTED_WORKFLOWS)
    def test_workflow_has_webhook_trigger(self, filename):
        path = os.path.join(self.WORKFLOW_DIR, filename)
        with open(path) as f:
            data = json.load(f)
        webhook_nodes = [n for n in data["nodes"] if n["type"] == "n8n-nodes-base.webhook"]
        assert len(webhook_nodes) == 1, f"{filename} should have exactly 1 webhook trigger"

    @pytest.mark.parametrize("filename", EXPECTED_WORKFLOWS)
    def test_workflow_has_response_node(self, filename):
        path = os.path.join(self.WORKFLOW_DIR, filename)
        with open(path) as f:
            data = json.load(f)
        response_nodes = [n for n in data["nodes"] if n["type"] == "n8n-nodes-base.respondToWebhook"]
        assert len(response_nodes) >= 1, f"{filename} should have at least 1 response node"

    @pytest.mark.parametrize("filename", EXPECTED_WORKFLOWS)
    def test_webhook_uses_header_auth(self, filename):
        path = os.path.join(self.WORKFLOW_DIR, filename)
        with open(path) as f:
            data = json.load(f)
        webhook = next(n for n in data["nodes"] if n["type"] == "n8n-nodes-base.webhook")
        assert webhook["parameters"]["authentication"] == "headerAuth"


# ---------------------------------------------------------------------------
# Optimized-agent package structure validation (offline)
# ---------------------------------------------------------------------------

class TestOptimizedAgentStructure:
    """Validate the optimized-agent/ package structure is complete."""

    BASE_DIR = os.path.join(os.path.dirname(__file__), "..", "optimized-agent")

    def test_top_level_init_exists(self):
        assert os.path.isfile(os.path.join(self.BASE_DIR, "__init__.py"))

    def test_config_package_exists(self):
        assert os.path.isfile(os.path.join(self.BASE_DIR, "config", "__init__.py"))
        assert os.path.isfile(os.path.join(self.BASE_DIR, "config", "settings.py"))

    def test_retell_package_exists(self):
        assert os.path.isfile(os.path.join(self.BASE_DIR, "retell", "__init__.py"))
        assert os.path.isfile(os.path.join(self.BASE_DIR, "retell", "conversation_flow.py"))
        assert os.path.isfile(os.path.join(self.BASE_DIR, "retell", "agent.py"))
        assert os.path.isfile(os.path.join(self.BASE_DIR, "retell", "diagram_generator.py"))

    def test_n8n_package_exists(self):
        assert os.path.isfile(os.path.join(self.BASE_DIR, "n8n", "__init__.py"))
        assert os.path.isfile(os.path.join(self.BASE_DIR, "n8n", "deployer.py"))

    def test_deploy_script_exists(self):
        assert os.path.isfile(os.path.join(self.BASE_DIR, "deploy.py"))

    def test_health_check_exists(self):
        assert os.path.isfile(os.path.join(self.BASE_DIR, "health_check.py"))

    def test_deploy_script_syntax(self):
        """deploy.py must be valid Python."""
        import ast
        with open(os.path.join(self.BASE_DIR, "deploy.py")) as f:
            ast.parse(f.read())

    def test_health_check_syntax(self):
        """health_check.py must be valid Python."""
        import ast
        with open(os.path.join(self.BASE_DIR, "health_check.py")) as f:
            ast.parse(f.read())
