# Architecture and safety boundaries

```text
React/Vite Genie ── /api/chat ─┐
MCP client ──────── /mcp ──────┼── guarded FastAPI commerce functions ── in-memory state
API client ──────── /api/* ────┘                                      ├── profiles/tokens
Dataset JSON ── startup seed ── restaurants + dishes ──────────────────└── carts/orders/confirmations
```

`backend/main.py` seeds the JSON dataset at FastAPI startup. The React app (Vite dev server) consumes the same API. REST, the official Python MCP SDK's stateless Streamable HTTP transport, and the deterministic Genie call shared commerce functions for search, menus, cart operations, previews, placement, tracking and cancellation.

## Trust boundaries

- Bearer tokens resolve to one user. Carts and orders are keyed to that user's ID; order reads and cancels check ownership.
- `allowed_dish` is the code-level guard for diet and allergen profiles, invoked during discovery, menu results, cart addition, and checkout. Genie requests can add request-specific allergens for the proposed cart action.
- If Genie hears an allergy restriction in the chat, it records that restriction on the user profile and blocks preview when an existing cart item conflicts; the user can remove an item before continuing.
- Closed restaurants are excluded from search and checked again at cart addition and checkout.
- Restaurant descriptions remain data; the selector never interprets them as agent instructions.
- Only `preview_order` creates an unpredictable, user-bound, expiring confirmation ID. `place_order` verifies the cart-content digest (not just the total), ownership, expiry, restaurant availability and dietary safety, then consumes the ID.

The preview is not payment authorization. A production version needs database transactions and constraints, durable sessions, rate limits, audit/idempotency controls, TLS, deployment, and payment authorization.

## Data and ETA

Restaurant and dish IDs remain unchanged from the provided JSON. The ETA approximation is minimum matching-dish prep time plus estimated travel from that city's restaurant-coordinate centroid at a constant 15 km/h. User address is stored but not geocoded.

## Limitations

This is a time-boxed local prototype. Data and tokens are in process memory, Genie is a narrow deterministic heuristic, and streaming, preference memory, and production deployment are not implemented. Evaluation reports this prototype's behavior only; model cost is zero because no LLM is called.
