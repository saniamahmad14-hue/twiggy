# 20-minute walkthrough plan

## 0–2 min: start and orient

In one terminal run `& .\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload`; in a second run `$env:Path = 'C:\Program Files\nodejs;' + $env:Path; npm.cmd run dev`. Open `http://127.0.0.1:5173`. Create a vegetarian Bengaluru profile with `peanut` as an allergen. Introduce the FastAPI backend, React/Vite front end, seeded dataset and shared guarded service functions.

## 2–6 min: safe discovery and cart

Ask Genie: `something spicy under INR 300, no peanuts`. Show its search/menu/add/preview trace and the cart. Emphasize that the order has not been placed and Genie waits for a separate yes.

## 6–10 min: confirmation boundary

Before pressing yes, call `place_order` in MCP Inspector with a missing or invalid ID; it must fail. Then approve in the UI and track the order. The preview ID is random, bound to the user, expires in 120 seconds, and gets consumed after placement. Point to the checkout-time rechecks in `place_order`.

## 10–13 min: code guardrails

Try to add a dish with a profile allergen, then try a non-veg dish with a vegetarian profile (or a non-Jain-friendly dish for Jain). Show the API rejection in `allowed_dish`/`add_to_cart`, not a prompt. Try a large quantity to demonstrate the INR 2,000 safeguard. Explain that restaurant descriptions are treated as untrusted data.

## 13–16 min: MCP contract and data

Connect MCP Inspector to `http://127.0.0.1:8000/mcp` with a test token as Bearer authorization. Show `tools/list`, then `search_restaurants`, `get_menu`, `view_cart`, `preview_order`. Dataset IDs such as `R001` and `D0001` stay unchanged.

## 16–18 min: run evals

Run `.\.venv\Scripts\python.exe scripts\eval.py`. Show task success rate, violations, average trace calls, latency, and $0 model cost. Be clear that these are deterministic heuristic evals, not LLM-agent scores.

## 18–20 min: discuss tradeoffs honestly

The ID lives in backend code/state so the client cannot forge it; it is process-local and invalidated by restart, so production needs durable transactional storage. Genie asks when intent is incomplete, but free-form edits are limited and it does not use an LLM. Show an actual failing eval case, point to the exact behavior, and describe the next fix. Do not claim a hosted deployment, database, or LLM streaming unless you add and verify them.
