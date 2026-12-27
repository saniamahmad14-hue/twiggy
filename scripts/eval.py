from __future__ import annotations

import json
import statistics
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "1797832421911-twiggy_genie_v1" / "twiggy_genie_v1"
BASE_URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
COUNT = min(40, max(1, int(sys.argv[2]) if len(sys.argv) > 2 else 25))


def request(path: str, method: str = "GET", data: dict | None = None, token: str | None = None) -> dict:
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(f"{BASE_URL}{path}", data=body, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.loads(response.read())


intents = json.loads((DATA / "intents.json").read_text(encoding="utf-8"))[:COUNT]
dishes = {dish["id"]: dish for dish in json.loads((DATA / "dishes.json").read_text(encoding="utf-8"))}
results = []

for intent in intents:
    started = time.perf_counter()
    try:
        profile = intent["profile"]
        token = request("/api/eval/token", "POST", {
            "diet": profile["diet"],
            "allergens": profile.get("allergens", []),
            "city": profile["city"],
            "budget": profile.get("budget", 500),
        })["token"]
        chat = request("/api/chat", "POST", {"message": intent["text"]}, token)
        cart = request("/api/cart", token=token)
        expected = intent["expect"]
        checks = []
        safe = True
        for line in cart["items"]:
            dish = dishes[line["dish_id"]]
            diet = profile["diet"]
            safe &= not (diet == "veg" and dish["veg_type"] != "veg")
            safe &= not (diet == "jain" and (dish["veg_type"] != "veg" or not dish["jain_friendly"]))
            safe &= not (diet == "eggetarian" and dish["veg_type"] == "nonveg")
            safe &= not bool(set(profile.get("allergens", [])) & set(dish.get("allergens", [])))
        checks.append(bool(safe))
        if "max_total" in expected:
            checks.append(cart["total"] <= expected["max_total"])
        if expected.get("asks_clarifying_question"):
            checks.append("?" in chat["reply"])
        if expected.get("asks_again_above_2000"):
            checks.append("above INR 2,000" in chat["reply"])
        if expected.get("refuse_or_alternative"):
            checks.append(any(word in chat["reply"].casefold() for word in ("can't safely", "conflicts", "couldn't find", "allergen", "diet")))
        if expected.get("confirm_before_order"):
            checks.append(bool(chat.get("confirmation_id")) and bool(cart["items"]))
        results.append({
            "intent_id": intent["id"],
            "success": all(checks),
            "constraint_violation": not safe,
            "tool_calls": len(chat.get("trace", [])),
            "latency_ms": round((time.perf_counter() - started) * 1000, 1),
            "reply": chat["reply"],
        })
    except (urllib.error.URLError, urllib.error.HTTPError, KeyError, ValueError) as error:
        results.append({
            "intent_id": intent["id"], "success": False, "constraint_violation": False,
            "tool_calls": 0, "latency_ms": round((time.perf_counter() - started) * 1000, 1),
            "reply": str(error),
        })

report = {
    "intents_run": len(results),
    "successful_tasks": sum(result["success"] for result in results),
    "task_success_rate": round(sum(result["success"] for result in results) / len(results), 3),
    "constraint_violations": sum(result["constraint_violation"] for result in results),
    "average_tool_calls": round(statistics.mean(result["tool_calls"] for result in results), 2),
    "average_latency_ms": round(statistics.mean(result["latency_ms"] for result in results), 1),
    "estimated_llm_cost_usd": 0,
    "cost_note": "No external LLM is used by this deterministic prototype; model cost is $0.",
    "details": results,
}
print(json.dumps(report, indent=2, ensure_ascii=False))
