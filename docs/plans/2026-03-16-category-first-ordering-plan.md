# Category-First Ordering Flow Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Change the order node prompt so the agent doesn't read the menu aloud — instead asks what the caller wants, and only lists category names when asked.

**Architecture:** Single prompt change in `conversation_flow.py` node_order instruction. No tool, webhook, or structural changes.

**Tech Stack:** Python, Retell AI SDK

---

### Task 1: Write test for the new order prompt behavior

**Files:**
- Modify: `tests/test_e2e.py` (add new test after line 277)

**Step 1: Write the failing test**

Add a new test class that validates the order prompt contains the expected category-first behavior and does NOT contain the old menu-reading behavior:

```python
class TestOrderPromptBehavior:
    """Validate the order node prompt uses category-first approach."""

    def test_order_prompt_does_not_read_menu(self):
        """Order node should NOT instruct agent to read menu items aloud."""
        from optimized_agent.retell.conversation_flow import create_conversation_flow_config
        nodes = create_conversation_flow_config()["nodes"]
        order_node = next(n for n in nodes if n["id"] == "node_order")
        prompt = order_node["instruction"]["text"]
        assert "Read the menu" not in prompt, "Prompt should not instruct reading the full menu"

    def test_order_prompt_asks_what_to_order(self):
        """Order node should ask caller what they want to order."""
        from optimized_agent.retell.conversation_flow import create_conversation_flow_config
        nodes = create_conversation_flow_config()["nodes"]
        order_node = next(n for n in nodes if n["id"] == "node_order")
        prompt = order_node["instruction"]["text"]
        assert "What would you like to order" in prompt

    def test_order_prompt_lists_categories_only(self):
        """Order node should list only category names when caller needs help."""
        from optimized_agent.retell.conversation_flow import create_conversation_flow_config
        nodes = create_conversation_flow_config()["nodes"]
        order_node = next(n for n in nodes if n["id"] == "node_order")
        prompt = order_node["instruction"]["text"]
        assert "category names" in prompt.lower() or "ONLY the category names" in prompt

    def test_order_prompt_fetches_menu_silently(self):
        """Order node should fetch menu but not read it aloud."""
        from optimized_agent.retell.conversation_flow import create_conversation_flow_config
        nodes = create_conversation_flow_config()["nodes"]
        order_node = next(n for n in nodes if n["id"] == "node_order")
        prompt = order_node["instruction"]["text"]
        assert "Do NOT read the menu" in prompt or "Do NOT read the menu aloud" in prompt
```

Note: The test imports `create_conversation_flow_config` — a new function we'll extract from `conversation_flow.py` that returns the flow config dict without calling the Retell API. This lets us test the prompt offline.

**Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_e2e.py::TestOrderPromptBehavior -v`
Expected: FAIL (ImportError — `create_conversation_flow_config` doesn't exist yet)

**Step 3: Commit**

```bash
git add tests/test_e2e.py
git commit -m "test: add order prompt category-first behavior tests"
```

---

### Task 2: Extract flow config into testable function

**Files:**
- Modify: `optimized-agent/retell/conversation_flow.py` (extract config dict)

**Step 1: Extract `create_conversation_flow_config()` function**

Add a new function that returns the config dict (nodes, tools, global_prompt, etc.) without calling `client.conversation_flow.create()`. The existing `create_conversation_flow()` should call this new function and pass the result to the API.

In `conversation_flow.py`, refactor so:

1. A new function `create_conversation_flow_config()` returns a dict with keys: `model_choice`, `model_temperature`, `start_speaker`, `global_prompt`, `tools`, `nodes`, `start_node_id`
2. `create_conversation_flow()` calls `create_conversation_flow_config()` and passes it to `client.conversation_flow.create(**config)`

**Step 2: Run test to verify it still fails (but now ImportError is resolved)**

Run: `uv run pytest tests/test_e2e.py::TestOrderPromptBehavior -v`
Expected: FAIL — tests find the old prompt text ("Read the menu" is still present)

**Step 3: Commit**

```bash
git add optimized-agent/retell/conversation_flow.py
git commit -m "refactor: extract flow config into testable function"
```

---

### Task 3: Update the order node prompt

**Files:**
- Modify: `optimized-agent/retell/conversation_flow.py` (lines 224-236, the node_order instruction text)

**Step 1: Replace the old prompt with the new category-first prompt**

Replace lines 224-236 (the `node_order` instruction text) with:

```python
                    "text": """Help the caller place a pickup order. Follow these steps:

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
""",
```

**Step 2: Run tests to verify they pass**

Run: `uv run pytest tests/test_e2e.py::TestOrderPromptBehavior -v`
Expected: ALL PASS

**Step 3: Run all offline tests to verify nothing broke**

Run: `uv run pytest tests/test_e2e.py::TestWorkflowJSON tests/test_e2e.py::TestOptimizedAgentStructure tests/test_e2e.py::TestOrderPromptBehavior -v`
Expected: ALL PASS

**Step 4: Commit**

```bash
git add optimized-agent/retell/conversation_flow.py
git commit -m "feat: category-first ordering — don't read menu, ask what to order"
```

---

### Task 4: Run full test suite and create PR

**Step 1: Run full offline test suite**

Run: `uv run pytest -v -k "not Retell and not Webhook and not MCP and not Comparison"`
Expected: ALL PASS

**Step 2: Push branch and create PR**

```bash
git push -u origin claude/agitated-raman
gh pr create --title "feat: category-first ordering flow" --body "..."
```
