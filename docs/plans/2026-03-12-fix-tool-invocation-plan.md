# Fix Tool Invocation + Flow Bugs — Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Fix 4 issues causing 46.7% test pass rate (14/30) by adding `tool_ids` to nodes, fixing the greeting loop bug, strengthening prompts, and tightening transition conditions. Then redeploy and re-test to verify >90% pass rate.

**Architecture:** All fixes go into `_flow_config.py` (the shared config for HTTP + MCP flows). The flow-level tool definitions in `conversation_flow.py` are already correct. We add `tool_ids` references on each node so the LLM can actually invoke the tools. We also add `end_call` on the greeting node and strengthen all prompts to mandate tool usage.

**Tech Stack:** Python 3.12+, Retell AI SDK, uv, pytest

---

### Task 1: Write offline tests for the new flow config requirements

**Files:**
- Modify: `tests/test_e2e.py` (add new test class)

**Step 1: Write the failing tests**

Add a new `TestFlowConfigToolIds` class to `tests/test_e2e.py` that validates `_flow_config.py` offline (no API needed):

```python
class TestFlowConfigToolIds:
    """Validate that build_nodes assigns correct tool_ids to each node."""

    def _get_node(self, node_id):
        from importlib.util import spec_from_file_location, module_from_spec
        import os
        spec = spec_from_file_location(
            "_flow_config",
            os.path.join(os.path.dirname(__file__), "..", "optimized-agent", "retell", "_flow_config.py"),
        )
        mod = module_from_spec(spec)
        spec.loader.exec_module(mod)
        nodes = mod.build_nodes("Test Restaurant")
        return next(n for n in nodes if n["id"] == node_id)

    def test_node_order_has_tool_ids(self):
        node = self._get_node("node_order")
        assert "tool_ids" in node, "node_order must have tool_ids"
        ids = set(node["tool_ids"])
        assert "tool_get_menu" in ids, "node_order needs tool_get_menu"
        assert "tool_save_order" in ids, "node_order needs tool_save_order"
        assert "tool_send_confirmation" in ids, "node_order needs tool_send_confirmation"

    def test_node_reservation_has_tool_ids(self):
        node = self._get_node("node_reservation")
        assert "tool_ids" in node, "node_reservation must have tool_ids"
        ids = set(node["tool_ids"])
        assert "tool_save_reservation" in ids, "node_reservation needs tool_save_reservation"
        assert "tool_send_confirmation" in ids, "node_reservation needs tool_send_confirmation"

    def test_node_feedback_has_tool_ids(self):
        node = self._get_node("node_feedback")
        assert "tool_ids" in node, "node_feedback must have tool_ids"
        ids = set(node["tool_ids"])
        assert "tool_save_feedback" in ids, "node_feedback needs tool_save_feedback"

    def test_node_greeting_has_end_call_tool(self):
        node = self._get_node("node_greeting")
        assert "tools" in node, "node_greeting must have tools"
        tool_names = {t["name"] for t in node["tools"]}
        assert "end_call" in tool_names, "node_greeting needs end_call for early exit"

    def test_node_greeting_has_goodbye_edge(self):
        node = self._get_node("node_greeting")
        edge_ids = {e["id"] for e in node["edges"]}
        assert "edge_greeting_goodbye" in edge_ids, "node_greeting needs a goodbye edge"
        goodbye_edge = next(e for e in node["edges"] if e["id"] == "edge_greeting_goodbye")
        assert goodbye_edge["destination_node_id"] == "node_anything_else"

    def test_node_order_prompt_mandates_get_menu(self):
        node = self._get_node("node_order")
        prompt = node["instruction"]["text"]
        assert "MUST" in prompt and "get_menu" in prompt, "node_order prompt must mandate get_menu tool"

    def test_node_reservation_prompt_mandates_save(self):
        node = self._get_node("node_reservation")
        prompt = node["instruction"]["text"]
        assert "MUST" in prompt and "save_reservation" in prompt, "node_reservation prompt must mandate save_reservation"

    def test_node_feedback_prompt_mandates_save(self):
        node = self._get_node("node_feedback")
        prompt = node["instruction"]["text"]
        assert "MUST" in prompt and "save_feedback" in prompt, "node_feedback prompt must mandate save_feedback"

    def test_reservation_transition_requires_tool_success(self):
        node = self._get_node("node_reservation")
        edge = next(e for e in node["edges"] if e["id"] == "edge_reservation_done")
        prompt = edge["transition_condition"]["prompt"]
        assert "save_reservation" in prompt.lower() and ("tool" in prompt.lower() or "returned" in prompt.lower())

    def test_order_transition_requires_tool_success(self):
        node = self._get_node("node_order")
        edge = next(e for e in node["edges"] if e["id"] == "edge_order_done")
        prompt = edge["transition_condition"]["prompt"]
        assert "save_order" in prompt.lower() and ("tool" in prompt.lower() or "returned" in prompt.lower())

    def test_feedback_transition_requires_tool_success(self):
        node = self._get_node("node_feedback")
        edge = next(e for e in node["edges"] if e["id"] == "edge_feedback_done")
        prompt = edge["transition_condition"]["prompt"]
        assert "save_feedback" in prompt.lower() and ("tool" in prompt.lower() or "returned" in prompt.lower())
```

**Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_e2e.py::TestFlowConfigToolIds -v`
Expected: All 12 tests FAIL (tool_ids missing, prompts lack MUST, etc.)

**Step 3: Commit the failing tests**

```bash
git add tests/test_e2e.py
git commit -m "test: add offline tests for node tool_ids, prompts, and transitions"
```

---

### Task 2: Add `tool_ids` to `node_order`, `node_reservation`, `node_feedback`

**Files:**
- Modify: `optimized-agent/retell/_flow_config.py:87-117` (node_reservation)
- Modify: `optimized-agent/retell/_flow_config.py:118-147` (node_order)
- Modify: `optimized-agent/retell/_flow_config.py:167-189` (node_feedback)

**Step 1: Add `tool_ids` to `node_reservation`**

In `_flow_config.py`, in the `node_reservation` dict (line ~87), add after `"type": "conversation"`:

```python
"tool_ids": ["tool_save_reservation", "tool_send_confirmation"],
```

**Step 2: Add `tool_ids` to `node_order`**

In the `node_order` dict (line ~119), add after `"type": "conversation"`:

```python
"tool_ids": ["tool_get_menu", "tool_save_order", "tool_send_confirmation"],
```

**Step 3: Add `tool_ids` to `node_feedback`**

In the `node_feedback` dict (line ~168), add after `"type": "conversation"`:

```python
"tool_ids": ["tool_save_feedback"],
```

**Step 4: Run the tool_ids tests**

Run: `uv run pytest tests/test_e2e.py::TestFlowConfigToolIds::test_node_order_has_tool_ids tests/test_e2e.py::TestFlowConfigToolIds::test_node_reservation_has_tool_ids tests/test_e2e.py::TestFlowConfigToolIds::test_node_feedback_has_tool_ids -v`
Expected: 3 PASS

**Step 5: Commit**

```bash
git add optimized-agent/retell/_flow_config.py
git commit -m "fix: add tool_ids to reservation, order, feedback nodes"
```

---

### Task 3: Add `end_call` tool + goodbye edge to `node_greeting`

**Files:**
- Modify: `optimized-agent/retell/_flow_config.py:44-85` (node_greeting)

**Step 1: Add `end_call` tool to `node_greeting`**

Add a `"tools"` field to the node_greeting dict, right after `"instruction"` and before `"edges"`:

```python
"tools": [
    {
        "type": "end_call",
        "name": "end_call",
        "description": "End the call when the caller says goodbye, has the wrong number, or wants to hang up.",
    },
],
```

**Step 2: Add a goodbye edge to `node_greeting`**

Add a new edge at the END of the `node_greeting` edges list (after the `edge_to_feedback` edge):

```python
{
    "id": "edge_greeting_goodbye",
    "destination_node_id": "node_anything_else",
    "transition_condition": {
        "type": "prompt",
        "prompt": "The caller wants to end the call, said goodbye, has the wrong number, or does not need any help.",
    },
},
```

**Step 3: Run the greeting tests**

Run: `uv run pytest tests/test_e2e.py::TestFlowConfigToolIds::test_node_greeting_has_end_call_tool tests/test_e2e.py::TestFlowConfigToolIds::test_node_greeting_has_goodbye_edge -v`
Expected: 2 PASS

**Step 4: Commit**

```bash
git add optimized-agent/retell/_flow_config.py
git commit -m "fix: add end_call tool and goodbye edge to greeting node"
```

---

### Task 4: Strengthen node prompts to mandate tool usage

**Files:**
- Modify: `optimized-agent/retell/_flow_config.py` (3 node prompts)

**Step 1: Replace `node_reservation` prompt**

Replace the instruction text for `node_reservation` (lines ~91-105) with:

```python
"""Help the caller make a reservation. Collect these details one at a time in natural conversation:
1. Name for the reservation
2. Party size (how many guests)
3. Preferred date
4. Preferred time
5. Any special requests (dietary needs, occasion, seating preference) - this is optional

Phone number handling:
- Check the call metadata for from_number.
- If from_number is available, use it. Do NOT ask the caller for it.
- If from_number is NOT available (blocked or private), you MUST ask: "What's the best number to reach you at?" Do NOT proceed without a phone number.

Once you have all details, confirm them back: "Just to confirm, that's a reservation for [name], party of [size], on [date] at [time]. Is that correct?"

After the caller confirms, you MUST:
1. Call the save_reservation tool with all collected details. Do NOT tell the caller the reservation is saved until you receive a success response from the tool.
2. If save_reservation returns success: true, call the send_confirmation tool to send an SMS, then tell them: "You're all set! You'll get a confirmation text shortly."
3. If save_reservation returns success: false (time slot full), say: "I'm sorry, that time is already booked. Would you like to try a different time?" and collect a new time.

CRITICAL: You MUST call the save_reservation tool. Do NOT skip the tool call or confirm verbally without saving.""",
```

**Step 2: Replace `node_order` prompt**

Replace the instruction text for `node_order` (lines ~123-135) with:

```python
"""Help the caller place a pickup order. Follow these steps EXACTLY:

1. You MUST call the get_menu tool FIRST to fetch the current menu. Do NOT describe any menu items, categories, or prices from memory. Wait for the tool response.
2. Using ONLY the data returned by get_menu, read the menu categories and items naturally. Use the EXACT prices from the tool response, including cents (e.g., $8.99 not $8 or $9).
3. Help them choose items. For each item, confirm the quantity.
4. Keep a running tally using the exact prices from get_menu. When they're done, summarize: "So that's [items with quantities]. Your total comes to $[exact total]. Does that sound right?"
5. Collect their name for the pickup order.
6. Check call metadata for from_number. If not available, ask for their phone number.
7. You MUST call the save_order tool with all details (name, phone, items with quantities and prices, total). Do NOT confirm the order until save_order returns success.
8. After save_order succeeds, tell them: "Your order is confirmed! Total is $[total]. Please pay when you pick up. It should be ready in about 25 minutes."

CRITICAL: You MUST call get_menu before mentioning ANY menu items. You MUST call save_order before confirming. Use EXACT prices from the menu, including cents.

Do NOT collect payment information. All orders are pay-on-pickup.""",
```

**Step 3: Replace `node_feedback` prompt**

Replace the instruction text for `node_feedback` (lines ~172-177) with:

```python
"""Listen to the caller's feedback, complaint, or suggestion. Be empathetic and appreciative.

After they share their feedback, acknowledge it warmly: "Thank you so much for sharing that. Your feedback really helps us improve."

You MUST call the save_feedback tool with:
- feedback_text: A summary of what the caller shared
- phone: The caller's phone from call metadata (from_number), or ask if not available

CRITICAL: You MUST call save_feedback to record the feedback. Do NOT skip the tool call. The feedback is NOT saved until the tool confirms success.""",
```

**Step 4: Run the prompt tests**

Run: `uv run pytest tests/test_e2e.py::TestFlowConfigToolIds::test_node_order_prompt_mandates_get_menu tests/test_e2e.py::TestFlowConfigToolIds::test_node_reservation_prompt_mandates_save tests/test_e2e.py::TestFlowConfigToolIds::test_node_feedback_prompt_mandates_save -v`
Expected: 3 PASS

**Step 5: Commit**

```bash
git add optimized-agent/retell/_flow_config.py
git commit -m "fix: strengthen prompts to mandate tool usage with MUST"
```

---

### Task 5: Tighten transition conditions to require tool success

**Files:**
- Modify: `optimized-agent/retell/_flow_config.py` (3 edge conditions)

**Step 1: Update `edge_reservation_done` condition**

Change the transition_condition prompt for `edge_reservation_done` from:
```
"The reservation has been successfully saved and confirmed."
```
to:
```
"The save_reservation tool has been called and returned success, AND the send_confirmation tool has been called to send the SMS."
```

**Step 2: Update `edge_order_done` condition**

Change the transition_condition prompt for `edge_order_done` from:
```
"The order has been successfully saved and confirmed."
```
to:
```
"The save_order tool has been called and returned success, and the caller has been informed of the total, pickup time, and pay-on-pickup policy."
```

**Step 3: Update `edge_feedback_done` condition**

Change the transition_condition prompt for `edge_feedback_done` from:
```
"The feedback has been saved and acknowledged."
```
to:
```
"The save_feedback tool has been called and returned success, and the caller's feedback has been acknowledged."
```

**Step 4: Run the transition tests**

Run: `uv run pytest tests/test_e2e.py::TestFlowConfigToolIds::test_reservation_transition_requires_tool_success tests/test_e2e.py::TestFlowConfigToolIds::test_order_transition_requires_tool_success tests/test_e2e.py::TestFlowConfigToolIds::test_feedback_transition_requires_tool_success -v`
Expected: 3 PASS

**Step 5: Run ALL offline tests to make sure nothing broke**

Run: `uv run pytest tests/test_e2e.py::TestFlowConfigToolIds tests/test_e2e.py::TestOptimizedAgentStructure tests/test_e2e.py::TestMCPAgentStructure tests/test_e2e.py::TestWorkflowJSON tests/test_e2e.py::TestMCPWorkflowJSON -v`
Expected: All PASS

**Step 6: Commit**

```bash
git add optimized-agent/retell/_flow_config.py
git commit -m "fix: tighten transition conditions to require tool success"
```

---

### Task 6: Redeploy conversation flow to Retell

**Files:**
- Run: `optimized-agent/retell/conversation_flow.py`

**Step 1: Redeploy the HTTP conversation flow**

Run: `uv run python optimized-agent/retell/conversation_flow.py`
Expected: New flow created with updated nodes, tool_ids, and prompts. Note the new flow ID.

**Step 2: Update .env with new flow ID**

If the flow ID changed, update `.env`:
```
RETELL_CONVERSATION_FLOW_ID=<new_id>
```

**Step 3: Verify deployment via health check**

Run: `uv run python optimized-agent/health_check.py`
Expected: Retell API PASS, n8n PASS, Webhooks PASS

**Step 4: Verify the deployed flow has tool_ids on nodes**

Run:
```bash
uv run python -c "
from retell import Retell
import os
from dotenv import load_dotenv
load_dotenv()
client = Retell(api_key=os.getenv('RETELL_API_KEY'))
flow = client.conversation_flow.retrieve(os.getenv('RETELL_CONVERSATION_FLOW_ID'))
for node in flow.nodes:
    tools = node.tools if hasattr(node, 'tools') and node.tools else []
    tool_ids = node.tool_ids if hasattr(node, 'tool_ids') and node.tool_ids else []
    print(f'{node.id}: {len(tools)} node tools, {len(tool_ids)} tool_ids -> {tool_ids}')
"
```
Expected:
```
node_greeting: 1 node tools, 0 tool_ids -> []
node_reservation: 0 node tools, 2 tool_ids -> ['tool_save_reservation', 'tool_send_confirmation']
node_order: 0 node tools, 3 tool_ids -> ['tool_get_menu', 'tool_save_order', 'tool_send_confirmation']
node_info: 0 node tools, 0 tool_ids -> []
node_feedback: 0 node tools, 1 tool_ids -> ['tool_save_feedback']
node_anything_else: 1 node tools, 0 tool_ids -> []
```

**Step 5: Commit .env changes if any**

No code to commit — deployment step only.

---

### Task 7: Re-run all 30 Retell batch tests

**Files:**
- Run: Python script to re-run batch tests

**Step 1: Collect all test definition IDs and run batch**

```bash
uv run python -c "
import os, time
from dotenv import load_dotenv
from retell import Retell
load_dotenv()

client = Retell(api_key=os.getenv('RETELL_API_KEY'))
flow_id = os.getenv('RETELL_CONVERSATION_FLOW_ID')

# Get all test definitions
defs = client.tests.list_test_case_definitions(type='conversation-flow', conversation_flow_id=flow_id)
ids = [d.test_case_definition_id for d in defs]
print(f'Found {len(ids)} test definitions')

# Run batch test
batch = client.tests.create_batch_test(
    response_engine={'type': 'conversation-flow', 'conversation_flow_id': flow_id},
    test_case_definition_ids=ids,
)
print(f'Batch started: {batch.batch_test_id}')

# Poll for completion
for i in range(30):
    time.sleep(15)
    result = client.tests.get_batch_test(batch.batch_test_id)
    print(f'  Status: {result.status} ({result.pass_count}P/{result.fail_count}F/{result.error_count}E out of {result.total_count})')
    if result.status == 'complete':
        break

print(f'\nFINAL: {result.pass_count} pass, {result.fail_count} fail, {result.error_count} error out of {result.total_count}')
print(f'Pass rate: {result.pass_count}/{result.total_count} = {result.pass_count*100//result.total_count}%')
"
```

Expected: >90% pass rate (27+/30 pass)

**Step 2: If pass rate is <90%, investigate failures**

For each failing test, get the test run details and transcript to understand what went wrong.

**Step 3: Commit results summary**

No code to commit — verification step only. Update the test report if desired.

---

### Task 8: Update agent config to link to new flow (if flow ID changed)

**Files:**
- Potentially modify: `.env`
- Run: `optimized-agent/retell/agent.py`

**Step 1: Check if agent needs updating**

If the flow ID changed in Task 6, the existing agent still points to the old flow. Update it:

Run: `uv run python optimized-agent/retell/agent.py`

**Step 2: Verify agent is linked to new flow**

Run: `uv run pytest tests/test_e2e.py::TestRetellE2E -v`
Expected: All 3 PASS

**Step 3: Run full existing test suite**

Run: `uv run pytest tests/test_e2e.py -v`
Expected: All previously-passing tests still pass (49+ pass)
