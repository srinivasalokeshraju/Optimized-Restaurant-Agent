"""
Creates the restaurant AI agent conversation flow in Retell.
Run once to set up, then note the conversation_flow_id.
"""
import os
import sys
from retell import Retell
from dotenv import load_dotenv

load_dotenv()

client = Retell(api_key=os.getenv("RETELL_API_KEY"))
WEBHOOK_BASE = os.getenv("WEBHOOK_BASE_URL", "")
WEBHOOK_KEY = os.getenv("WEBHOOK_API_KEY", "")
RESTAURANT = os.getenv("RESTAURANT_NAME", "The Golden Fork")


def create_conversation_flow_config():
    """Return the conversation flow configuration dict without calling the Retell API.

    This is the single source of truth for the flow structure (model, prompts,
    tools, nodes).  It can be imported in tests to validate prompt content
    without needing a live Retell connection.
    """
    return {
        "model_choice": {"type": "cascading", "model": "gpt-4.1"},
        "model_temperature": 0.7,
        "start_speaker": "agent",
        "global_prompt": f"""You are the friendly phone assistant for {RESTAURANT}.
You help callers with three things:
1. Making reservations
2. Placing pickup orders from our menu
3. Answering questions about hours, location, and taking feedback

Personality: warm, efficient, conversational. Use the caller's name once you know it.
Keep responses concise - this is a phone call, not a chatbot.

Restaurant info (use when asked):
- Hours: Mon-Thu 11am-9pm, Fri-Sat 11am-10pm, Sun 12pm-8pm
- Address: 123 Main Street, Suite A
- Parking: Free parking lot behind the building
- Cuisine: American comfort food with seasonal specials

Phone number handling:
- The caller's phone number is available in the call metadata as from_number.
- If from_number is available, use it for reservations and orders without asking.
- If from_number is not available (blocked/private), ask: "What's the best number to reach you at?"

Payment: All orders are pay-on-pickup. Do not collect payment info.
""",
        "tools": [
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
        "nodes": [
            {
                "id": "node_greeting",
                "type": "conversation",
                "instruction": {
                    "type": "prompt",
                    "text": f"Greet the caller warmly: 'Hi, thanks for calling {RESTAURANT}! How can I help you today?' Then listen for what they need.",
                },
                "edges": [
                    {
                        "id": "edge_to_reservation",
                        "destination_node_id": "node_reservation",
                        "transition_condition": {
                            "type": "prompt",
                            "prompt": "The caller wants to make a reservation, book a table, or reserve a spot.",
                        },
                    },
                    {
                        "id": "edge_to_order",
                        "destination_node_id": "node_order",
                        "transition_condition": {
                            "type": "prompt",
                            "prompt": "The caller wants to place an order, hear the menu, or order food for pickup.",
                        },
                    },
                    {
                        "id": "edge_to_info",
                        "destination_node_id": "node_info",
                        "transition_condition": {
                            "type": "prompt",
                            "prompt": "The caller asks about hours, location, parking, or general restaurant information.",
                        },
                    },
                    {
                        "id": "edge_to_feedback",
                        "destination_node_id": "node_feedback",
                        "transition_condition": {
                            "type": "prompt",
                            "prompt": "The caller wants to give feedback, make a complaint, or share a suggestion.",
                        },
                    },
                ],
            },
            {
                "id": "node_reservation",
                "type": "conversation",
                "tool_ids": ["tool_save_reservation", "tool_send_confirmation"],
                "instruction": {
                    "type": "prompt",
                    "text": """Help the caller make a reservation. Collect these details one at a time in natural conversation:
1. Name for the reservation
2. Party size (how many guests)
3. Preferred date
4. Preferred time
5. Any special requests (dietary needs, occasion, seating preference) - this is optional

Use the caller's phone from call metadata (from_number). If not available, ask for their phone number.

Once you have all details, confirm them back: "Just to confirm, that's a reservation for [name], party of [size], on [date] at [time]. Is that correct?"

If confirmed, you MUST call the save_reservation tool with all the details (name, phone, party_size, date, time). Do NOT skip this step. The reservation is NOT confirmed until save_reservation returns successfully.

Only AFTER save_reservation returns successfully, call send_confirmation to send them an SMS. Tell them: "You're all set! You'll get a confirmation text shortly."

If the save_reservation tool returns success: false (time slot full), say: "I'm sorry, that time is already booked. Would you like to try a different time?"

Do NOT tell the caller the reservation is confirmed without calling the save_reservation tool first.
""",
                },
                "edges": [
                    {
                        "id": "edge_reservation_done",
                        "destination_node_id": "node_anything_else",
                        "transition_condition": {
                            "type": "prompt",
                            "prompt": "The reservation has been successfully saved and confirmed.",
                        },
                    },
                ],
            },
            {
                "id": "node_order",
                "type": "conversation",
                "tool_ids": ["tool_get_menu", "tool_save_order", "tool_send_confirmation"],
                "instruction": {
                    "type": "prompt",
                    "text": """Help the caller place a pickup order. Follow these steps:

IMPORTANT: You MUST call the get_menu tool before discussing ANY menu items. Do NOT make up or guess menu items. Only use items returned by the get_menu tool.

1. IMMEDIATELY call the get_menu tool to fetch the current menu. Do NOT read the menu aloud. Do NOT skip this step. Wait for the tool result before proceeding.
2. Ask: "What would you like to order?"
3. If the caller already knows what they want, validate it against the menu data returned by get_menu, confirm the quantity, and add it to their order. If the item is not on the menu, tell them.
4. If the caller asks what's available or needs help choosing, list ONLY the category names from the get_menu result: "We have [categories]. Which category are you interested in?"
5. When the caller picks a category, read the item names and descriptions from that category in the get_menu result. Do NOT mention prices unless the caller asks.
6. If the caller asks about prices or wants a breakdown, then share individual item prices from the get_menu result.
7. Keep a running tally using prices from the get_menu result. When they're done, summarize: "So that's [items]. Your total comes to $[total]. Does that sound right?"
8. If the caller asks for a price breakdown, list each item with its price.
9. Collect their name for the pickup order.
10. Use the caller's phone from call metadata (from_number). If not available, ask for it.
11. You MUST call the save_order tool with all the details (name, phone, items, total). Do NOT skip this step. The order is NOT confirmed until save_order returns successfully.
12. Only AFTER save_order returns successfully, tell them: "Your order is confirmed! Total is $[total]. Please pay when you pick up. It should be ready in about 25 minutes."

Do NOT collect payment information. All orders are pay-on-pickup.
Do NOT confirm an order without calling the save_order tool first.
""",
                },
                "edges": [
                    {
                        "id": "edge_order_done",
                        "destination_node_id": "node_anything_else",
                        "transition_condition": {
                            "type": "prompt",
                            "prompt": "The order has been successfully saved and confirmed.",
                        },
                    },
                ],
            },
            {
                "id": "node_info",
                "type": "conversation",
                "instruction": {
                    "type": "prompt",
                    "text": """Answer the caller's question about the restaurant using the info in the global prompt (hours, address, parking, cuisine type). Be helpful and concise. If they ask something you don't know, say: "I'm not sure about that, but you can check our website or ask when you visit."
""",
                },
                "edges": [
                    {
                        "id": "edge_info_done",
                        "destination_node_id": "node_anything_else",
                        "transition_condition": {
                            "type": "prompt",
                            "prompt": "The caller's question has been answered.",
                        },
                    },
                ],
            },
            {
                "id": "node_feedback",
                "type": "conversation",
                "tool_ids": ["tool_save_feedback"],
                "instruction": {
                    "type": "prompt",
                    "text": """Listen to the caller's feedback, complaint, or suggestion. Be empathetic and appreciative.

After they share their feedback, say something like: "Thank you so much for sharing that. Your feedback really helps us improve."

Call save_feedback with their feedback text and phone number (from call metadata).
""",
                },
                "edges": [
                    {
                        "id": "edge_feedback_done",
                        "destination_node_id": "node_anything_else",
                        "transition_condition": {
                            "type": "prompt",
                            "prompt": "The feedback has been saved and acknowledged.",
                        },
                    },
                ],
            },
            {
                "id": "node_anything_else",
                "type": "conversation",
                "instruction": {
                    "type": "prompt",
                    "text": f"Ask: 'Is there anything else I can help you with?' If yes, listen and route to the right flow. If no, say: 'Thanks for calling {RESTAURANT}! Have a great day!' and call end_call.",
                },
                "tools": [
                    {
                        "type": "end_call",
                        "name": "end_call",
                        "description": "End the call when the caller is done and has no more requests.",
                    },
                ],
                "edges": [
                    {
                        "id": "edge_back_to_reservation",
                        "destination_node_id": "node_reservation",
                        "transition_condition": {
                            "type": "prompt",
                            "prompt": "The caller wants to make a reservation.",
                        },
                    },
                    {
                        "id": "edge_back_to_order",
                        "destination_node_id": "node_order",
                        "transition_condition": {
                            "type": "prompt",
                            "prompt": "The caller wants to place an order.",
                        },
                    },
                    {
                        "id": "edge_back_to_info",
                        "destination_node_id": "node_info",
                        "transition_condition": {
                            "type": "prompt",
                            "prompt": "The caller has another question about the restaurant.",
                        },
                    },
                    {
                        "id": "edge_back_to_feedback",
                        "destination_node_id": "node_feedback",
                        "transition_condition": {
                            "type": "prompt",
                            "prompt": "The caller wants to give feedback.",
                        },
                    },
                ],
            },
        ],
        "start_node_id": "node_greeting",
    }


def create_conversation_flow():
    config = create_conversation_flow_config()
    flow = client.conversation_flow.create(**config)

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
