"""Integration tests for n8n webhook workflows.

These tests call the live n8n webhook endpoints. They will SKIP gracefully
when the n8n instance is not running or not reachable.
"""
import pytest
import requests


def _is_n8n_reachable(url):
    """Check if the webhook base URL is reachable."""
    try:
        requests.get(url, timeout=3)
        return True
    except (requests.ConnectionError, requests.Timeout):
        return False


@pytest.fixture(autouse=True)
def skip_if_n8n_down(webhook_base_url):
    """Skip all tests if n8n is not reachable."""
    if not _is_n8n_reachable(webhook_base_url):
        pytest.skip(
            f"n8n instance not reachable at {webhook_base_url} "
            "(expected for local dev without n8n running)"
        )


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
