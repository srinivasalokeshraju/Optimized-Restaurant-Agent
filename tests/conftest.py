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
