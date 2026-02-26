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
