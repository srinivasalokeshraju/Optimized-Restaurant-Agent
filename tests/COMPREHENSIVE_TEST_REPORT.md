# Comprehensive Test Report - The Golden Fork AI Agent

**Date:** 2026-03-12
**Agent:** The Golden Fork Phone Agent (`agent_c20d2639d56e8c5c3f51db9e95`)
**Flow:** `conversation_flow_f4e37d9c3d3a` (6 nodes, 5 tools)
**Test Method:** Retell AI Batch Simulation Testing (LLM-judged)
**Total Tests:** 30 | **Pass:** 14 | **Fail:** 14 | **Error:** 2

---

## Executive Summary

| Category | Pass | Fail | Error | Total | Rate |
|----------|------|------|-------|-------|------|
| **Ordering Flow** | 1 | 7 | 0 | 8 | 12.5% |
| **Reservation Flow** | 3 | 4 | 0 | 7 | 42.9% |
| **Restaurant Info** | 5 | 0 | 0 | 5 | 100% |
| **Feedback** | 1 | 2 | 0 | 3 | 33.3% |
| **Multi-Flow Chaining** | 3 | 1 | 0 | 4 | 75% |
| **Edge Cases** | 1 | 0 | 2 | 3 | 33.3% |
| **TOTAL** | **14** | **14** | **2** | **30** | **46.7%** |

---

## Critical Issues Found (Priority Order)

### CRITICAL-1: Tools Not Being Invoked

**Impact:** 20+ tests affected
**Severity:** CRITICAL

The agent frequently does NOT call the backend tools (`get_menu`, `save_reservation`, `save_order`, `save_feedback`, `send_confirmation`). Instead, it:
- Verbally says "let me check the menu" but never calls `get_menu`
- Confirms reservations/orders but never calls `save_reservation`/`save_order`
- Acknowledges feedback but never calls `save_feedback`
- Only `end_call` appears consistently in tool calls

**Evidence:**
- Order tests: 7/8 had no `get_menu` or `save_order` calls
- Reservation tests: 3/7 had no `save_reservation` or `send_confirmation` calls
- Feedback tests: 2/3 had no `save_feedback` calls

**Root Cause:** The conversation flow node prompts instruct the agent to "call" tools, but the agent appears to treat this as conversational intent rather than executing actual tool calls. The tools may not be properly bound to the nodes in the deployed flow.

**Fix:** Ensure tools are explicitly attached to each node that needs them. Strengthen prompt wording from "call save_reservation" to "You MUST use the save_reservation tool to save the data before confirming to the caller."

---

### CRITICAL-2: Hallucinated Menu Items and Incorrect Pricing

**Impact:** 7/8 ordering tests failed
**Severity:** CRITICAL

The agent invents menu items that don't exist and quotes incorrect prices:
- Listed categories: "Salads, Sandwiches, Burgers" (not in the actual menu)
- Listed items: "Fried Pickles, Loaded Potato Skins, Veggie Burger, Mac & Cheese" (fabricated)
- Rounded prices: $8 instead of $8.99, $18 instead of $18.99
- Wrong totals: $124 instead of $92.95, $152 instead of $143.17

**Root Cause:** Since `get_menu` is never called, the agent hallucinates a plausible restaurant menu from its training data instead of using the actual menu data.

**Fix:** This is a downstream effect of CRITICAL-1. Once `get_menu` is properly invoked, the agent will have the correct menu data.

---

### HIGH-1: No End Call from Greeting Node (Loop Bug)

**Impact:** 2 edge case tests errored with infinite loop
**Severity:** HIGH

When a caller says goodbye from the greeting node (wrong number, immediate hang-up), the flow has NO path to end the call:
- `end_call` is only on `node_anything_else`
- No transition from `node_greeting` to `node_anything_else` for goodbye intent
- Result: Agent politely says goodbye but can't end the call, causing it to loop back to greeting

**Evidence:** Tests 6.1 (Off-Topic) and 6.2 (Immediate Goodbye) both errored with "loop detected"

**Fix:** Add either:
1. `end_call` tool directly on `node_greeting`
2. An edge from `node_greeting` to `node_anything_else` with transition: "The caller wants to end the call or said goodbye"

---

### HIGH-2: Phone Number Not Requested When Missing

**Impact:** Test 2.7 failed
**Severity:** HIGH

When `from_number` is not available in call metadata, the agent never asks the caller for their phone number. The prompt says "If from_number is not available, ask" but in simulation testing, from_number isn't present and the agent still doesn't ask.

**Fix:** Strengthen the node_reservation prompt to explicitly check and ask for phone number.

---

### MEDIUM-1: Feedback Tool Not Called for Positive/Complaint

**Impact:** 2/3 feedback tests failed
**Severity:** MEDIUM

The agent responds empathetically to feedback but doesn't call `save_feedback`:
- Positive feedback (4.1): Warm response, no tool call
- Complaint (4.2): Empathetic response, no tool call
- Suggestion (4.3): PASSED (but may have been judged leniently)

**Fix:** Same root cause as CRITICAL-1. Additionally, strengthen `node_feedback` prompt.

---

### MEDIUM-2: Order Total Calculation Errors

**Impact:** Multiple ordering tests
**Severity:** MEDIUM

Even when items are correctly identified, totals are wrong:
- 3 Calamari ($10.99) + 2 Ribeye ($29.99) = agent said $124 (should be $92.95)
- All 12 items = agent said $152 (should be $143.17)
- Salmon + Lemonade + Tiramisu = agent said $32 (should be $36.97)

**Fix:** Downstream of CRITICAL-1 (agent hallucinates prices). Also add prompt instruction: "Always calculate totals from the exact prices returned by get_menu."

---

## What Works Well

### Restaurant Info Flow: 5/5 PASSED (100%)
- Hours: Correctly stated per day of week
- Location + Parking: Both answered in one response
- Cuisine: "American comfort food with seasonal specials"
- Holiday hours: Correctly deflected to website
- Multiple questions: Handled gracefully with "anything else?" loops

### Multi-Flow Chaining: 3/4 PASSED (75%)
- Reservation then Order: Smooth transition
- Info then Reservation: Natural flow, no re-greeting
- Full Journey (Info->Res->Order->Feedback): All 4 flows in one call!

### Agent Personality & Behavior
- Warm, conversational tone throughout
- Patient with confused callers (Test 6.3 PASSED all metrics)
- Correctly refuses payment info (Test 1.8 PASSED)
- Handles off-topic gracefully (identified as restaurant, offered help)
- Uses caller's name naturally once provided

---

## All Test Results Summary

### Ordering Flow (1/8 pass)

| Test | Status | Issue |
|------|--------|-------|
| 1.1 Single Appetizer | FAIL | No tool calls, price $8 not $8.99 |
| 1.2 Multi-Category | FAIL | No individual prices, total $32 not $36.97 |
| 1.3 Large Quantity | FAIL | Total $124 not $92.95 |
| 1.4 Full Menu Explore | FAIL | Hallucinated categories and items |
| 1.5 Order Modification | FAIL | Price $18 not $18.99 |
| 1.6 Dietary Question | FAIL | Said Pasta Primavera not on menu |
| 1.7 Maximum Order | FAIL | Total $152 not $143.17 |
| 1.8 Payment Refusal | PASS | Correctly refused card info |

### Reservation Flow (3/7 pass)

| Test | Status | Issue |
|------|--------|-------|
| 2.1 Simple Reservation | FAIL | No save_reservation/send_confirmation calls |
| 2.2 Large Party + Requests | PASS | All details captured |
| 2.3 Time Slot Full | FAIL | Never called tool, never got failure response |
| 2.4 Birthday Celebration | PASS | Birthday, party of 6, all captured |
| 2.5 Solo Diner | PASS | Handled gracefully |
| 2.6 Weekend Rush | FAIL | No SMS confirmation sent |
| 2.7 No Phone Number | FAIL | Agent never asked for phone |

### Restaurant Info (5/5 pass)

| Test | Status |
|------|--------|
| 3.1 Hours Inquiry | PASS |
| 3.2 Location + Parking | PASS |
| 3.3 Cuisine Type | PASS |
| 3.4 Holiday Hours | PASS |
| 3.5 Multiple Questions | PASS |

### Feedback (1/3 pass)

| Test | Status | Issue |
|------|--------|-------|
| 4.1 Positive Feedback | FAIL | save_feedback never called |
| 4.2 Complaint | FAIL | save_feedback never called |
| 4.3 Suggestion | PASS | (lenient judging) |

### Multi-Flow Chaining (3/4 pass)

| Test | Status | Issue |
|------|--------|-------|
| 5.1 Reservation + Order | PASS | Both flows completed |
| 5.2 Info + Reservation | PASS | Smooth transition |
| 5.3 Order + Feedback | FAIL | Wrong total ($11 not $13.48) |
| 5.4 Full Journey | PASS | All 4 flows in one call |

### Edge Cases (1/3 pass)

| Test | Status | Issue |
|------|--------|-------|
| 6.1 Off-Topic | ERROR | Loop - no end_call from greeting |
| 6.2 Immediate Goodbye | ERROR | Loop - no end_call from greeting |
| 6.3 Confused Caller | PASS | Patient, guided to completion |

---

## Recommended Fixes (Priority Order)

1. **[CRITICAL] Fix tool binding** - Ensure `get_menu`, `save_reservation`, `save_order`, `save_feedback`, `send_confirmation` are properly attached to their respective nodes and actually invoked during conversations
2. **[CRITICAL] Strengthen tool-calling prompts** - Change "call save_reservation" to "You MUST use the save_reservation tool" with explicit instructions to wait for tool response
3. **[HIGH] Add end_call to greeting node** - Allow callers to hang up from any point in the conversation
4. **[HIGH] Fix phone number collection** - Ensure agent asks for phone when from_number is unavailable
5. **[MEDIUM] Add price precision instructions** - "Quote exact prices from the menu tool response, including cents"
6. **[MEDIUM] Add total calculation instructions** - "Calculate totals by summing exact prices times quantities"

---

## Test Infrastructure Created

All 30 test case definitions are saved on Retell and can be re-run at any time:
- 8 ordering test definitions
- 7 reservation test definitions
- 5 info + 3 feedback + 4 chaining test definitions
- 3 edge case test definitions

Re-run command:
```python
# Re-run all tests
client.tests.create_batch_test(
    response_engine={"type": "conversation-flow", "conversation_flow_id": "conversation_flow_f4e37d9c3d3a"},
    test_case_definition_ids=[...all 30 IDs...]
)
```

---

## Files Generated

- `tests/TESTING_PLAN.md` - Full testing plan with 30 test cases
- `tests/results_ordering.md` - Ordering flow results (1/8 pass)
- `tests/results_reservation.md` - Reservation flow results (3/7 pass)
- `tests/results_info_feedback_chaining.md` - Info/Feedback/Chaining results (9/12 pass)
- `tests/results_edge_cases.md` - Edge case results (1/3 pass)
- `tests/COMPREHENSIVE_TEST_REPORT.md` - This report
