# Twiggy Genie

Twiggy Genie is a local full-stack food-ordering prototype with a FastAPI commerce API and MCP endpoint, plus a React/Vite web chat. It loads the supplied 120 restaurants, 3,000 dishes and sample intents from `1797832421911-twiggy_genie_v1\twiggy_genie_v1`.

## Public deployment (Render)

The repository includes a Render Blueprint and Dockerfile for one public service that serves the web UI, API, and MCP endpoint from the same origin. In Render, create a new Blueprint Instance from this repository and select the free plan. After the deploy succeeds, open the assigned `https://<service-name>.onrender.com/` URL; the MCP endpoint is `/mcp` and health is `/health`. Render's free service may sleep while idle and can take time to wake; it does not guarantee uninterrupted uptime. Application users, carts, orders, and tokens are in memory and reset when the service restarts.

## Run locally (Windows)

Python 3.12 and Node.js LTS are installed on the development machine. Create the project-local Python environment and install dependencies once:

```powershell
$python = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'
& $python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:Path = 'C:\Program Files\nodejs;' + $env:Path
npm.cmd install
```

In terminal 1, start FastAPI directly (this avoids PowerShell script execution-policy restrictions):

```powershell
& .\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

In terminal 2, start the React app:

```powershell
$env:Path = 'C:\Program Files\nodejs;' + $env:Path
npm.cmd run dev
```

If you prefer the helper script, run it with a process-scoped bypass: `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\run.ps1`. This does not change the machine's execution policy.

Open [http://127.0.0.1:5173](http://127.0.0.1:5173). API docs are at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs), health at `/health`, and MCP at `http://127.0.0.1:8000/mcp`. State is currently in memory and resets when FastAPI restarts.

## Automated-test token

`POST /api/eval/token` creates a fresh user on every request and returns `{"token":"..."}`:

```powershell
$body = @{diet='veg';allergens=@('peanut');city='Bengaluru';budget=500} | ConvertTo-Json
$token = (Invoke-RestMethod -Method Post http://127.0.0.1:8000/api/eval/token -ContentType 'application/json' -Body $body).token
$headers = @{Authorization="Bearer $token"}
Invoke-RestMethod http://127.0.0.1:8000/api/cart -Headers $headers
```

For MCP Inspector, choose Streamable HTTP URL `http://127.0.0.1:8000/mcp` and configure the header `Authorization: Bearer <token>`. Signup is `POST /api/auth/signup` with `{email,password,profile:{diet,allergens,city,budget,address}}`; login is `POST /api/auth/login` with `{email,password}`. Passwords use PBKDF2-HMAC-SHA256 with a random salt.

## MCP tools and confirmation safety

The bearer-authenticated MCP Streamable HTTP endpoint uses the official Python MCP SDK and offers `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, and `cancel_order`. The client and MCP endpoint call the same guarded commerce functions.

`preview_order` returns a random confirmation id bound to the user and cart total, expiring in 120 seconds. `place_order` checks ownership, expiry, cart consistency, restaurant open status, diet and allergens again, then consumes the id. The API does not accept a missing/forged/expired id. Orders above INR 2,000 require revising/reviewing the cart before preview. Confirmation state is in memory, so a process restart invalidates ids.

## API routes

- `POST /api/eval/token`, `POST /api/auth/signup`, `POST /api/auth/login`, `GET /api/profile`
- `GET /api/restaurants`, `GET /api/menu?restaurant_id=R001`
- `GET|POST /api/cart`, `DELETE /api/cart/{dish_id}`, `POST /api/preview`, `POST /api/orders`
- `GET /api/orders/{order_id}`, `POST /api/orders/{order_id}/cancel`
- `POST /api/chat`

Order lifecycle advances while tracking: `PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED`, one step per 15 seconds.

## Evals

Run the API first, then evaluate the first 25 sample intents:

```powershell
.\.venv\Scripts\python.exe scripts\eval.py
```

Run all 40 with `.\.venv\Scripts\python.exe scripts\eval.py http://127.0.0.1:8000 40`. The JSON report includes task success, profile-constraint violations, average traced tool calls, latency, and model cost. **Cost is $0 because this version uses deterministic heuristics, not an external LLM.** Tool-call counts are the Genie trace, not independently instrumented MCP network calls. Run the evaluator against the running app before quoting measured results.

Latest local run against all 40 intents: **38/40 task success (95%), 0 profile-constraint violations, 2.60 average traced calls, 17.7 ms average API latency, $0 LLM cost**. The two misses (intents 15 and 29) request chicken biryani in cities where that exact item is absent; the agent asks whether the user wants an alternative instead of silently substituting. These are local prototype measurements, not hosted/LLM benchmarks.

## Honest scope / production gaps

- Genie is a deterministic demo, not an LLM agent. It supports a narrow intent set, asks a clarifying question for clearly incomplete requests, and shows a cart preview before awaiting “yes”; arbitrary multi-turn edits are limited. Brief replies such as “anything” use the profile defaults, while “yes” places an order only when the client supplies the active preview confirmation.
- The MCP endpoint is stateless and uses the SDK's custom bearer-token verifier; the official SDK client was used to verify initialization, tool discovery, and tool calls.
- State is volatile; there is no database, deployment, TLS, durable auth/session store, payment integration, streaming, or live traffic/address geocoder.
- ETA uses distance to restaurant-coordinate city centroid at a fixed 15 km/h plus dish prep time.
- Restaurant descriptions are untrusted catalogue data and are not passed as instructions to the deterministic selector.

See [ARCHITECTURE.md](./ARCHITECTURE.md) and [WALKTHROUGH.md](./WALKTHROUGH.md) for design boundaries and the 20-minute demo plan.
