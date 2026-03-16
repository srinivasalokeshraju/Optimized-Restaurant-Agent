# Category-First Ordering Flow

**Date:** 2026-03-16
**Status:** Approved

## Problem

The current order node reads the full menu aloud to every caller. This is slow and unnecessary — most callers already know what they want.

## Solution

Change the `node_order` prompt in `_flow_config.py` so the agent:

1. Fetches the menu silently (calls `get_menu` but does NOT read it)
2. Asks "What would you like to order?"
3. If the caller knows what they want, validates and adds items directly
4. If the caller needs help, lists **category names only** (not items)
5. Reads items from a specific category only when asked

## Scope

- **Single file change:** `optimized-agent/retell/_flow_config.py` (`node_order` instruction)
- **No tool changes** — `get_menu`, `save_order`, `send_confirmation` stay the same
- **No webhook changes** — n8n workflows unchanged
- **Both agents updated** — HTTP and MCP share `_flow_config.py`

## New Prompt

```
Help the caller place a pickup order. Follow these steps:

1. Call get_menu to fetch the current menu. Do NOT read the menu aloud.
2. Ask: "What would you like to order?"
3. If the caller already knows what they want, validate it against the menu, confirm the quantity, and add it to their order.
4. If the caller asks what's available or needs help choosing, list ONLY the category names: "We have [categories]. Which category are you interested in?"
5. When the caller picks a category, read the items and prices from that category only.
6. Keep a running tally. When they're done, summarize: "So that's [items]. Your total comes to $[total]. Does that sound right?"
7. Collect their name for the pickup order.
8. Use the caller's phone from call metadata (from_number). If not available, ask for it.
9. Call save_order with all the details.
10. Tell them: "Your order is confirmed! Total is $[total]. Please pay when you pick up. It should be ready in about 25 minutes."

Do NOT collect payment information. All orders are pay-on-pickup.
```

## Testing

- Offline structural tests (`TestWorkflowJSON`, `TestOptimizedAgentStructure`, `TestMCPAgentStructure`)
- Verify prompt text in flow config
