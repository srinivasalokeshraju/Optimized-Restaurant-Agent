# Restaurant AI Agent - Design Document

**Date:** 2026-02-26
**Status:** Approved
**Architecture:** Retell-Centric (Approach 1)

## Overview

Voice-only restaurant AI agent that handles phone calls for reservations, menu ordering (pickup), and general inquiries. Retell AI manages the conversation flow and voice interface. n8n serves as the backend API layer for data operations, with Google Sheets + Calendar as the initial data store (designed for future POS migration).

## Architecture

```
Caller (Phone)
    │
    ▼
Retell AI Agent (Conversation Flow + LLM)
    │ Tool Calls (HTTP POST/GET)
    ▼
n8n Backend (Self-Hosted, 5 Webhook Workflows)
    │
    ├── Google Sheets (Menu, Reservations, Orders, Feedback)
    ├── Google Calendar (Reservation events + availability)
    ├── Twilio (SMS confirmations)
    └── Gmail/SMTP (Email confirmations, optional)
```

**Key principle:** Retell owns all conversation logic (state machine). n8n is a thin backend for CRUD operations and notifications. The caller never knows n8n exists.

**Why this approach:**
- Flows are straightforward (no complex business rules)
- Payment is on pickup (no payment processing needed)
- Menu is fixed (no complex pricing logic)
- Fewer HTTP round-trips = lower latency = better caller experience
- n8n stays simple and maintainable
- Designed so n8n webhook interfaces can be swapped to a POS system later without changing Retell

## Conversation Flow

```
[START]
  │
  ▼
[GREETING]
  "Hi, thanks for calling [Restaurant Name]! How can I help you today?"
  │
  ▼
[INTENT DETECTION] ← Retell LLM classifies user intent
  │
  ├──→ "book a table" / "reservation" / "reserve"
  │         ▼
  │    [RESERVATION FLOW]
  │    ├── Collect: name
  │    ├── Collect: party size
  │    ├── Collect: date
  │    ├── Collect: time
  │    ├── Phone: use from_number from Retell call metadata; if unavailable, ask caller
  │    ├── Collect: special requests (optional - dietary, occasion, seating)
  │    ├── Confirm all details back to caller
  │    ├── Tool call → n8n: save_reservation
  │    ├── Tool call → n8n: send_confirmation (SMS + calendar invite)
  │    └── "You're all set! You'll get a confirmation text shortly."
  │         ▼
  │    [ANYTHING ELSE?] → loop back to intent or end
  │
  ├──→ "order" / "place an order" / "menu" / "food"
  │         ▼
  │    [ORDER FLOW]
  │    ├── Tool call → n8n: get_menu (returns available items + prices)
  │    ├── Read menu categories to caller
  │    ├── Collect: items + quantities (multi-turn conversation)
  │    ├── Confirm order + total back to caller
  │    ├── Collect: name for pickup
  │    ├── Phone: use from_number from Retell call metadata; if unavailable, ask caller
  │    ├── Tool call → n8n: save_order
  │    └── "Your order is confirmed! Total is $X. Pay when you pick up."
  │         ▼
  │    [ANYTHING ELSE?] → loop back to intent or end
  │
  ├──→ "hours" / "when are you open" / "location" / "where"
  │         ▼
  │    [INFO FLOW] (static - served from global prompt, no n8n call)
  │    └── Respond with hours/location/parking info
  │         ▼
  │    [ANYTHING ELSE?] → loop back to intent or end
  │
  └──→ "feedback" / "complaint" / "suggestion" / "question"
            ▼
       [FEEDBACK FLOW]
       ├── Collect: feedback text
       ├── Tool call → n8n: save_feedback
       └── "Thank you for your feedback! We really appreciate it."
            ▼
       [ANYTHING ELSE?] → loop back to intent or end

[END CALL]
  "Thanks for calling [Restaurant Name]! Have a great day."
```

## Retell Agent Configuration

| Setting | Value | Notes |
|---|---|---|
| `start_speaker` | `agent` | Agent initiates greeting |
| `begin_message` | `"Hi, thanks for calling [Restaurant Name]! How can I help you today?"` | Warm, natural greeting |
| `language` | `en-US` | |
| `enable_backchannel` | `true` | Natural conversation feel |
| `backchannel_words` | `["mm-hmm", "got it", "okay"]` | |
| `end_call_after_silence_ms` | `15000` | 15 seconds of silence = end call |
| `max_call_duration_ms` | `600000` | 10 minute max call |
| `ambient_sound` | `coffee-shop` | Optional - adds warmth |
| `webhook_url` | n8n base URL | For call event notifications |

### Global Prompt (Static Restaurant Info)

The Retell agent's global prompt will contain:
- Restaurant name, cuisine type
- Hours of operation (per day)
- Address + parking info
- Personality guidelines (friendly, efficient, helpful)
- Instructions to redirect off-topic queries to the 3 supported flows

### Retell Tools (HTTP calls to n8n)

| Tool Name | Method | n8n Endpoint | Payload |
|---|---|---|---|
| `get_menu` | GET | `/webhook/get-menu` | None |
| `save_reservation` | POST | `/webhook/save-reservation` | `{name, phone, party_size, date, time, special_requests}` |
| `save_order` | POST | `/webhook/save-order` | `{name, phone, items: [{name, qty, price}], total}` |
| `save_feedback` | POST | `/webhook/save-feedback` | `{phone, feedback_text}` |
| `send_confirmation` | POST | `/webhook/send-confirmation` | `{type: "reservation", reservation_id, phone, details}` |

## n8n Backend Design

### Authentication

All webhooks secured with **Header Auth** (`X-API-Key` header). Retell tool calls include this key.

### Workflow 1: get-menu

```
[Webhook GET /get-menu]
    → [Google Sheets: Read "Menu" tab]
    → [Filter: Available = "Y"]
    → [Transform: group by category, format as JSON]
    → [Respond to Webhook: {categories: [{name, items: [{name, price, description}]}]}]
```

### Workflow 2: save-reservation

```
[Webhook POST /save-reservation]
    → [Google Sheets: Read "Reservations" tab, filter by date/time]
    → [IF conflict: Respond {success: false, message: "That time slot is full. Can you try another time?"}]
    → [IF available:]
        → [Generate reservation ID (R-XXXXX)]
        → [Google Sheets: Append row to "Reservations" tab]
        → [Google Calendar: Create event with guest name, party size, time, special requests]
        → [Respond to Webhook: {success: true, reservation_id: "R-12345"}]
```

### Workflow 3: save-order

```
[Webhook POST /save-order]
    → [Generate order ID (ORD-XXXXX)]
    → [Calculate total from items]
    → [Google Sheets: Append row to "Orders" tab]
    → [Respond to Webhook: {success: true, order_id: "ORD-789", total: "$42.50", estimated_pickup: "25 min"}]
```

### Workflow 4: save-feedback

```
[Webhook POST /save-feedback]
    → [Google Sheets: Append row to "Feedback" tab]
    → [Respond to Webhook: {success: true}]
```

### Workflow 5: send-confirmation

```
[Webhook POST /send-confirmation]
    → [Twilio: Send SMS with reservation/order details]
    → [Gmail/SMTP: Send email confirmation (optional)]
    → [Respond to Webhook: {success: true}]
```

## Google Sheets Structure

One Google Spreadsheet, 4 tabs:

### Menu Tab
| Column | Type | Example |
|---|---|---|
| Category | text | Appetizers |
| Item Name | text | Spring Rolls |
| Description | text | Crispy vegetable rolls with dipping sauce |
| Price | number | 8.99 |
| Available | Y/N | Y |

### Reservations Tab
| Column | Type | Example |
|---|---|---|
| ID | text | R-00001 |
| Name | text | Jane Smith |
| Phone | text | +14155551234 |
| Party Size | number | 4 |
| Date | date | 2026-03-01 |
| Time | time | 19:00 |
| Special Requests | text | Window seat, birthday |
| Status | text | confirmed |
| Created At | datetime | 2026-02-26T10:30:00Z |

### Orders Tab
| Column | Type | Example |
|---|---|---|
| Order ID | text | ORD-00001 |
| Name | text | John Doe |
| Phone | text | +14155559876 |
| Items | JSON string | [{"name":"Spring Rolls","qty":2,"price":8.99}] |
| Total | number | 42.50 |
| Status | text | pending |
| Created At | datetime | 2026-02-26T11:00:00Z |

### Feedback Tab
| Column | Type | Example |
|---|---|---|
| ID | text | FB-00001 |
| Phone | text | +14155551234 |
| Feedback Text | text | Great food, but the wait was long |
| Created At | datetime | 2026-02-26T12:00:00Z |

## Phone Number Handling

1. **Primary:** Extract `from_number` from Retell call metadata (available automatically for inbound calls)
2. **Fallback:** If caller is on a blocked/private number (from_number unavailable), the Retell agent asks: "What's the best number to reach you at?"
3. This phone number is passed to n8n with every `save_reservation`, `save_order`, and `send_confirmation` request

## Error Handling

| Scenario | Handling |
|---|---|
| n8n webhook timeout | Retell retries once; if still failing, tells caller "I'm having a bit of trouble right now. Could you try calling back in a moment?" |
| Reservation time slot full | n8n returns `{success: false}`, Retell asks for an alternative time |
| Menu item unavailable | `Available` column = N, item not returned by get_menu, agent doesn't mention it |
| Caller changes mind mid-flow | Retell LLM handles naturally - re-detects intent, routes to different flow |
| Off-topic question | Global prompt instructs agent to politely redirect to supported flows |
| No phone number available | Retell asks caller directly (fallback path) |

## Future POS Migration Path

The n8n webhook interfaces are designed to be swappable:
- Replace Google Sheets reads/writes with POS API calls (Square, Toast, etc.)
- Retell tools stay exactly the same (same endpoints, same payloads)
- Only the n8n workflow internals change

**Recommended POS upgrade path:**
1. **Square** - easiest API access (open, free sandbox, no partner approval)
2. **Toast** - strongest n8n community node (100+ operations) but requires partner approval
3. **Lightspeed** - only POS with native reservations API

## Tech Stack Summary

| Layer | Technology | Purpose |
|---|---|---|
| Voice + Conversation | Retell AI | Phone calls, speech-to-text, LLM conversation flow, text-to-speech |
| Backend APIs | n8n (self-hosted) | 5 webhook workflows for CRUD + notifications |
| Data Store | Google Sheets | Menu, reservations, orders, feedback |
| Calendar | Google Calendar | Reservation visualization + conflict detection |
| SMS | Twilio (via n8n) | Reservation/order confirmations |
| Email | Gmail/SMTP (via n8n) | Optional confirmation emails |
