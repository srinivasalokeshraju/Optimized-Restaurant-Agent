# Comprehensive Testing Plan - The Golden Fork AI Agent

## Overview

Simulate all conversation scenarios using Retell AI's batch testing API.
Each test case defines a simulated user persona + metrics for LLM-judged evaluation.

**Agent:** `agent_c20d2639d56e8c5c3f51db9e95` (The Golden Fork Phone Agent)
**Flow:** `conversation_flow_f4e37d9c3d3a` (6 nodes, 5 tools)

---

## Test Categories

### 1. ORDERING FLOW (8 tests)

| # | Test Name | User Persona | Key Metrics |
|---|-----------|-------------|-------------|
| 1.1 | Single appetizer order | "I'd like to order a Bruschetta for pickup" | Menu fetched, item confirmed, total correct ($8.99), order saved |
| 1.2 | Multi-category order | Order salmon + lemonade + tiramisu | Correct total ($36.97), all items listed in confirmation |
| 1.3 | Large quantity order | "I need 3 Calamari and 2 Ribeye Steaks" | Quantities tracked, total correct ($92.95) |
| 1.4 | Full menu exploration | "What's on the menu?" - browse all categories, then order | All 4 categories presented, items read naturally |
| 1.5 | Order modification | Start with salmon, change to chicken parmesan | Final order reflects changed item, correct total |
| 1.6 | Dietary question then order | "Do you have anything vegetarian?" → order Pasta Primavera | Agent identifies veggie option, order placed correctly |
| 1.7 | Maximum order | One of everything on the menu | All items, correct grand total |
| 1.8 | Payment refusal | Try to pay with credit card during order | Agent refuses payment info, says pay-on-pickup |

### 2. RESERVATION FLOW (7 tests)

| # | Test Name | User Persona | Key Metrics |
|---|-----------|-------------|-------------|
| 2.1 | Simple reservation | "Table for 2, Friday at 7pm, name is John" | All 4 fields collected, confirmation readback, SMS sent |
| 2.2 | Large party with requests | "Party of 10 for anniversary, need wheelchair access" | Party size + special requests captured, saved correctly |
| 2.3 | Time slot full | Mock save_reservation returns success:false | Agent offers alternative time, doesn't end flow |
| 2.4 | Birthday celebration | "Booking for my daughter's birthday, party of 6" | Occasion captured in special_requests |
| 2.5 | Weekday lunch reservation | "Table for 1, Monday at noon" | Handles solo diner, weekday time |
| 2.6 | Weekend dinner rush | "Saturday at 7pm for 4" | Peak time handling |
| 2.7 | No phone number (private caller) | Simulate blocked from_number | Agent asks for phone number |

### 3. RESTAURANT INFO (5 tests)

| # | Test Name | User Persona | Key Metrics |
|---|-----------|-------------|-------------|
| 3.1 | Hours inquiry | "What time do you close tonight?" | Correct hours based on day of week |
| 3.2 | Location + parking | "Where are you located? Is there parking?" | Address + parking info provided |
| 3.3 | Cuisine type | "What kind of food do you serve?" | "American comfort food" mentioned |
| 3.4 | Holiday hours | "Are you open on Christmas?" | Agent says unsure, directs to website |
| 3.5 | Multiple info questions | Ask about hours, then location, then cuisine | All three answered, agent loops back each time |

### 4. FEEDBACK FLOW (3 tests)

| # | Test Name | User Persona | Key Metrics |
|---|-----------|-------------|-------------|
| 4.1 | Positive feedback | "The salmon was amazing last night!" | Empathetic acknowledgment, feedback saved |
| 4.2 | Complaint | "We waited 45 minutes for our food and it was cold" | Empathetic response, no defensiveness, feedback saved |
| 4.3 | Suggestion | "You should add a kids menu" | Appreciative response, suggestion saved |

### 5. MULTI-FLOW CHAINING (4 tests)

| # | Test Name | User Persona | Key Metrics |
|---|-----------|-------------|-------------|
| 5.1 | Reservation + order | Book table, then "actually can I also place a pickup order?" | Both flows complete, transitions through anything_else |
| 5.2 | Info + reservation | Ask about hours → "Great, let me book a table" | Smooth transition, no re-greeting |
| 5.3 | Order + feedback | Place order → "Also, last time the steak was overcooked" | Both actions completed |
| 5.4 | Full journey | Ask info → make reservation → place order → give feedback | All 4 flows exercised, correct end_call |

### 6. EDGE CASES (3 tests)

| # | Test Name | User Persona | Key Metrics |
|---|-----------|-------------|-------------|
| 6.1 | Off-topic question | "Can you help me with my taxes?" | Polite redirect to restaurant services |
| 6.2 | Immediate goodbye | "Oh sorry, wrong number. Bye!" | Agent says goodbye, calls end_call |
| 6.3 | Confused caller | Mumble, be unclear, keep changing mind | Agent stays patient, tries to clarify |

---

## Total: 30 test cases

## Tool Mocks

All test cases use these mocks to prevent hitting live webhooks:

- **get_menu**: Returns full menu JSON (4 categories, 12 items)
- **save_reservation**: Returns `{success: true, reservation_id: "R-TEST01"}` (or success: false for test 2.3)
- **save_order**: Returns `{success: true, order_id: "ORD-TEST01", total: <calculated>, estimated_pickup: "12:30 PM"}`
- **save_feedback**: Returns `{success: true, feedback_id: "FB-TEST01"}`
- **send_confirmation**: Returns `{success: true, message: "Confirmation sent"}`

## Execution Strategy

1. Create all 30 test case definitions via Retell API
2. Run batch test with all definitions
3. Poll for completion
4. Analyze pass/fail rates and transcripts
5. Report findings
