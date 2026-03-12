# Design: Fix Tool Invocation + Flow Bugs

**Date:** 2026-03-12
**Status:** Approved
**Affects:** `_flow_config.py` (shared by HTTP + MCP agents)

## Problem

30 batch simulation tests revealed 4 issues causing a 46.7% pass rate (14/30):

1. **CRITICAL-1: Tools not invoked** — Flow-level tools exist but nodes lack `tool_ids` references, so the LLM never has access to call them
2. **CRITICAL-2: Hallucinated menu/prices** — Downstream of CRITICAL-1; agent invents items since `get_menu` never fires
3. **HIGH-1: Greeting node loop** — `end_call` only on `node_anything_else`; early goodbye causes infinite loop
4. **HIGH-2: Phone not requested** — Agent doesn't ask for phone when `from_number` is missing

## Root Cause

Retell conversation flows have two tool mechanisms:
- **Flow-level `tools`**: Define tool schemas (URL, params, auth) — already correct
- **Node-level `tool_ids`**: Reference which flow-level tools are available at each node — **MISSING**

Currently only `node_anything_else` has a node-level tool (`end_call`, a built-in). No other node references any tool. The LLM literally cannot call `get_menu`, `save_reservation`, etc.

## Solution

### Fix 1: Add `tool_ids` to nodes

| Node | `tool_ids` to add |
|------|-------------------|
| `node_order` | `["tool_get_menu", "tool_save_order", "tool_send_confirmation"]` |
| `node_reservation` | `["tool_save_reservation", "tool_send_confirmation"]` |
| `node_feedback` | `["tool_save_feedback"]` |

### Fix 2: Add `end_call` + goodbye edge on `node_greeting`

- Add `end_call` tool (same format as `node_anything_else`)
- Add edge: `edge_greeting_to_end` -> `node_anything_else` with condition "The caller wants to end the call, said goodbye, or has the wrong number"

### Fix 3: Strengthen node prompts

- **node_reservation**: "You MUST call the save_reservation tool to save the reservation. Do NOT confirm until the tool returns success. If from_number is not in call metadata, you MUST ask for their phone number."
- **node_order**: "You MUST call the get_menu tool FIRST before discussing any menu items. Use ONLY items and EXACT prices (including cents) from the get_menu response. You MUST call save_order to save the order."
- **node_feedback**: "You MUST call the save_feedback tool to record the feedback before confirming."

### Fix 4: Tighten transition conditions

- `edge_reservation_done`: "The save_reservation tool returned success AND send_confirmation was called"
- `edge_order_done`: "The save_order tool returned success"
- `edge_feedback_done`: "The save_feedback tool was called and returned success"

## What's NOT changing

- Flow-level tool definitions in `conversation_flow.py`
- Agent configs (`agent.py`, `agent_mcp.py`)
- n8n workflows (all working)
- 30 test definitions on Retell (reusable)

## Verification

1. Fix `_flow_config.py`
2. Code review the fix
3. Redeploy flow to Retell
4. Re-run all 30 batch tests
5. Review results — target >90% pass rate
