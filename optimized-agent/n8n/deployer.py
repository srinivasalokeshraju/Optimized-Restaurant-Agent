"""Helper to create/update n8n workflows via the n8n API."""
import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()

N8N_BASE_URL = os.getenv("N8N_BASE_URL", "").rstrip("/")
N8N_API_KEY = os.getenv("N8N_KEY", "")

WORKFLOW_DIR = os.path.join(os.path.dirname(__file__), "workflows")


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
    resp = requests.post(
        f"{N8N_BASE_URL}/api/v1/workflows/{workflow_id}/activate",
        headers=_headers(),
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


def deploy_all():
    """Deploy all workflow JSON files from the workflows/ directory."""
    for filename in sorted(os.listdir(WORKFLOW_DIR)):
        if filename.endswith(".json"):
            filepath = os.path.join(WORKFLOW_DIR, filename)
            deploy_workflow_file(filepath)


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: uv run python -m optimized_agent.n8n.deployer <workflow.json>")
        print("       Or call deploy_all() to deploy all workflows.")
        sys.exit(1)
    deploy_workflow_file(sys.argv[1])
