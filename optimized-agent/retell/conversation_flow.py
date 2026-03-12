"""
Creates the restaurant AI agent conversation flow in Retell (HTTP tools variant).
Run once to set up, then note the conversation_flow_id.
"""
import os
import sys
from retell import Retell
from dotenv import load_dotenv

from _flow_config import (
    GLOBAL_PROMPT,
    MODEL_CHOICE,
    MODEL_TEMPERATURE,
    START_NODE_ID,
    build_nodes,
)

load_dotenv()

client = Retell(api_key=os.getenv("RETELL_API_KEY"))
WEBHOOK_BASE = os.getenv("WEBHOOK_BASE_URL", "")
WEBHOOK_KEY = os.getenv("WEBHOOK_API_KEY", "")
RESTAURANT = os.getenv("RESTAURANT_NAME", "The Golden Fork")


def create_conversation_flow():
    flow = client.conversation_flow.create(
        model_choice=MODEL_CHOICE,
        model_temperature=MODEL_TEMPERATURE,
        start_speaker="agent",
        global_prompt=GLOBAL_PROMPT.format(restaurant_name=RESTAURANT),
        tools=[
            {
                "type": "custom",
                "tool_id": "tool_get_menu",
                "name": "get_menu",
                "description": "Fetch the current restaurant menu with available items and prices. Call this when the customer wants to see what's available or place an order.",
                "url": f"{WEBHOOK_BASE}/get-menu",
                "method": "GET",
                "headers": {"X-API-Key": WEBHOOK_KEY},
            },
            {
                "type": "custom",
                "tool_id": "tool_save_reservation",
                "name": "save_reservation",
                "description": "Save a new reservation after collecting all details from the caller.",
                "url": f"{WEBHOOK_BASE}/save-reservation",
                "method": "POST",
                "headers": {"X-API-Key": WEBHOOK_KEY},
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
                "tool_id": "tool_save_order",
                "name": "save_order",
                "description": "Save a new pickup order after confirming items and total with the caller.",
                "url": f"{WEBHOOK_BASE}/save-order",
                "method": "POST",
                "headers": {"X-API-Key": WEBHOOK_KEY},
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
                "tool_id": "tool_save_feedback",
                "name": "save_feedback",
                "description": "Save customer feedback or complaints.",
                "url": f"{WEBHOOK_BASE}/save-feedback",
                "method": "POST",
                "headers": {"X-API-Key": WEBHOOK_KEY},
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
                "tool_id": "tool_send_confirmation",
                "name": "send_confirmation",
                "description": "Send SMS confirmation for a reservation or order.",
                "url": f"{WEBHOOK_BASE}/send-confirmation",
                "method": "POST",
                "headers": {"X-API-Key": WEBHOOK_KEY},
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
        ],
        nodes=build_nodes(RESTAURANT),
        start_node_id=START_NODE_ID,
    )

    print(f"Conversation Flow created!")
    print(f"  ID: {flow.conversation_flow_id}")
    print(f"  Version: {flow.version}")
    print(f"  Start node: {flow.start_node_id}")
    print(f"  Nodes: {len(flow.nodes)}")

    # Auto-generate UML diagram
    sys.path.insert(0, os.path.dirname(__file__))
    from diagram_generator import save_diagrams
    save_diagrams(flow)

    return flow


if __name__ == "__main__":
    flow = create_conversation_flow()
    print(f"\nAdd this to your .env:")
    print(f"RETELL_CONVERSATION_FLOW_ID={flow.conversation_flow_id}")
