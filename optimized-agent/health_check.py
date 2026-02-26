"""
Health check for restaurant AI agent services.

Usage:
    uv run python optimized-agent/health_check.py
"""
import os
import sys
import requests
from dotenv import load_dotenv

load_dotenv()

# The local retell/ package shadows the retell-sdk. Remove our package dir
# from sys.path temporarily when importing the SDK.
_pkg_dir = os.path.dirname(os.path.abspath(__file__))


def _import_retell_sdk():
    """Import the retell SDK, avoiding the local retell/ package."""
    original_path = sys.path[:]
    try:
        # Remove paths that would resolve to our local retell/ directory
        sys.path = [p for p in sys.path if os.path.abspath(p) != _pkg_dir]
        # Clear cached module if present
        if "retell" in sys.modules:
            del sys.modules["retell"]
        import retell
        return retell
    finally:
        sys.path = original_path


def check_retell():
    """Check Retell API connectivity."""
    api_key = os.getenv("RETELL_API_KEY", "")
    if not api_key or api_key.startswith("your_"):
        return False, "RETELL_API_KEY not configured"
    try:
        retell_sdk = _import_retell_sdk()
        client = retell_sdk.Retell(api_key=api_key)
        agents = client.agent.list()
        return True, f"Connected - {len(agents)} agents found"
    except Exception as e:
        return False, f"Connection failed: {e}"


def check_n8n():
    """Check n8n API connectivity."""
    base_url = os.getenv("N8N_BASE_URL", "").rstrip("/")
    api_key = os.getenv("N8N_KEY", "")
    if not base_url or not api_key or api_key.startswith("your_"):
        return False, "N8N_BASE_URL or N8N_KEY not configured"
    try:
        resp = requests.get(
            f"{base_url}/api/v1/workflows",
            headers={"X-N8N-API-KEY": api_key},
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        count = len(data.get("data", []))
        return True, f"Connected - {count} workflows found"
    except Exception as e:
        return False, f"Connection failed: {e}"


def check_webhooks():
    """Check webhook base URL is reachable."""
    webhook_url = os.getenv("WEBHOOK_BASE_URL", "")
    webhook_key = os.getenv("WEBHOOK_API_KEY", "")
    if not webhook_url:
        return False, "WEBHOOK_BASE_URL not configured"
    try:
        resp = requests.get(
            f"{webhook_url}/get-menu",
            headers={"X-API-Key": webhook_key},
            timeout=10,
        )
        if resp.status_code == 200:
            return True, f"Webhooks reachable - get-menu returned {resp.status_code}"
        else:
            return True, f"Webhooks reachable but get-menu returned {resp.status_code}"
    except Exception as e:
        return False, f"Webhooks unreachable: {e}"


def main():
    print("\nRestaurant AI Agent - Health Check")
    print("=" * 50)

    checks = [
        ("Retell API", check_retell),
        ("n8n API", check_n8n),
        ("Webhooks", check_webhooks),
    ]

    all_passed = True
    for name, check_fn in checks:
        passed, message = check_fn()
        status = "PASS" if passed else "FAIL"
        if not passed:
            all_passed = False
        print(f"  [{status}] {name}: {message}")

    print("=" * 50)
    if all_passed:
        print("All checks passed!")
    else:
        print("Some checks failed. Review .env configuration.")
    print()
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
