"""
One-command deployment script for the restaurant AI agent.

Usage:
    uv run python optimized-agent/deploy.py

Steps:
    1. Create Retell conversation flow (+ auto-generate diagrams)
    2. Create Retell agent linked to the flow
    3. Deploy all n8n workflows
    4. Print summary with IDs to add to .env
"""
import os
import sys
import glob
from dotenv import load_dotenv

load_dotenv()

# Add the optimized-agent directory to path so we can import subpackages
_pkg_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _pkg_dir)

from retell.conversation_flow import create_conversation_flow
from retell.agent import create_agent
from n8n.deployer import deploy_workflow_file
from config.settings import *


def _check_env(var: str, label: str) -> str:
    val = os.getenv(var, "")
    if not val or val.startswith("your_"):
        print(f"ERROR: {label} ({var}) is not configured in .env")
        sys.exit(1)
    return val


def deploy_retell():
    """Create conversation flow and agent in Retell."""
    _check_env("RETELL_API_KEY", "Retell API Key")
    _check_env("WEBHOOK_BASE_URL", "Webhook Base URL")
    _check_env("WEBHOOK_API_KEY", "Webhook API Key")

    print("=" * 50)
    print("Step 1: Creating Retell conversation flow...")
    print("=" * 50)

    flow = create_conversation_flow()
    flow_id = flow.conversation_flow_id

    print(f"\nStep 2: Creating Retell agent...")
    print("=" * 50)

    # Temporarily set the flow ID for agent creation
    os.environ["RETELL_CONVERSATION_FLOW_ID"] = flow_id

    agent = create_agent()

    return flow_id, agent.agent_id if agent else None


def deploy_n8n():
    """Deploy all n8n workflows."""
    _check_env("N8N_KEY", "n8n API Key")
    _check_env("N8N_BASE_URL", "n8n Base URL")

    print("\n" + "=" * 50)
    print("Step 3: Deploying n8n workflows...")
    print("=" * 50)

    workflow_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "n8n", "workflows")
    workflow_files = sorted(glob.glob(os.path.join(workflow_dir, "*.json")))

    if not workflow_files:
        print("WARNING: No workflow files found in n8n/workflows/")
        return []

    deployed = []
    for filepath in workflow_files:
        filename = os.path.basename(filepath)
        print(f"\n  Deploying {filename}...")
        try:
            result = deploy_workflow_file(filepath)
            deployed.append((filename, result["id"]))
        except Exception as e:
            print(f"  FAILED: {e}")
            deployed.append((filename, f"FAILED: {e}"))

    return deployed


def main():
    print("\nRestaurant AI Agent - Full Deployment")
    print("=" * 50)

    retell_flow_id = None
    retell_agent_id = None
    n8n_results = []

    # Deploy Retell
    retell_key = os.getenv("RETELL_API_KEY", "")
    if retell_key and not retell_key.startswith("your_"):
        retell_flow_id, retell_agent_id = deploy_retell()
    else:
        print("\nSkipping Retell setup (RETELL_API_KEY not configured)")

    # Deploy n8n
    n8n_key = os.getenv("N8N_KEY", "")
    if n8n_key and not n8n_key.startswith("your_"):
        n8n_results = deploy_n8n()
    else:
        print("\nSkipping n8n setup (N8N_KEY not configured)")

    # Summary
    print("\n" + "=" * 50)
    print("DEPLOYMENT SUMMARY")
    print("=" * 50)

    if retell_flow_id:
        print(f"\nRetell Conversation Flow ID: {retell_flow_id}")
    if retell_agent_id:
        print(f"Retell Agent ID:             {retell_agent_id}")

    if n8n_results:
        print(f"\nn8n Workflows:")
        for filename, wf_id in n8n_results:
            print(f"  {filename}: {wf_id}")

    print("\nUpdate your .env with these IDs:")
    if retell_flow_id:
        print(f"  RETELL_CONVERSATION_FLOW_ID={retell_flow_id}")
    if retell_agent_id:
        print(f"  RETELL_AGENT_ID={retell_agent_id}")

    print("\nDone!")


if __name__ == "__main__":
    main()
