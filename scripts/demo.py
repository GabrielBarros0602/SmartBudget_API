"""Walk through the API as a client would, and fail if an answer is not the expected one.

    python scripts/demo.py [http://127.0.0.1:8000]

It needs only Python and a running API. Each run creates an account of its own
and deletes it, which an address may do ten times in fifteen minutes. CI runs it
against the containers.
"""

import json
import sys
import time
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request, urlopen

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
HIDDEN = {"password", "current_password", "new_password", "access_token"}
token = ""


def call(method: str, path: str, body: dict[str, Any] | None = None, *, expect: int) -> Any:
    """Send a request, show it with its answer, and return the answer."""
    request = Request(f"{BASE}{path}", method=method)
    if body is not None:
        request.data = json.dumps(body).encode()
        request.add_header("Content-Type", "application/json")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    try:
        # A free host takes about a minute to answer after a while without requests.
        with urlopen(request, timeout=90) as response:
            content = response.read()
            status, answer = response.status, json.loads(content) if content else None
    except HTTPError as error:
        status, answer = error.code, json.load(error)

    print(f"\n{method} {path}")
    if body is not None:
        print("  sent    ", shown(body))
    print("  answered", status, shown(answer) if answer else "")
    check(status, expect)
    return answer


def shown(content: dict[str, Any]) -> str:
    masked = {key: "..." if key in HIDDEN else value for key, value in content.items()}
    return json.dumps(masked, ensure_ascii=False)


def check(got: object, expected: object) -> None:
    if got != expected:
        sys.exit(f"\nFAILED: expected {expected!r}, got {got!r}")


def step(text: str) -> None:
    print(f"\n=== {text}")


step("The API is up and reaches its database")
call("GET", "/health/ready", expect=200)

step("Without a token, nothing is answered")
call("GET", "/api/v1/transactions", expect=401)

step("Create an account and log in")
account = {"email": f"demo-{time.time_ns()}@example.com", "password": "only for this demo"}
call("POST", "/api/v1/auth/register", account, expect=201)
token = call("POST", "/api/v1/auth/login", account, expect=200)["access_token"]

step("Two categories; a name is used once, whatever its case")
food = call("POST", "/api/v1/categories", {"name": "Mercado"}, expect=201)["id"]
salary = call("POST", "/api/v1/categories", {"name": "Salário"}, expect=201)["id"]
call("POST", "/api/v1/categories", {"name": "MERCADO"}, expect=409)

# The day in São Paulo, which is the API's today, wherever this runs.
today = (datetime.now(UTC) - timedelta(hours=3)).date().isoformat()
month = today[:7]


def record(category: int, kind: str, amount: str, day: str = today, expect: int = 201) -> None:
    body = {"category_id": category, "kind": kind, "amount": amount, "occurred_on": day}
    call("POST", "/api/v1/transactions", body, expect=expect)


step("Limit the month's groceries to 1000.00")
budget = {"category_id": food, "month": month, "limit_amount": "1000.00"}
budget_path = f"/api/v1/budgets/{call('POST', '/api/v1/budgets', budget, expect=201)['id']}"

step("A salary and some groceries, one cent short of 80% of the limit")
record(salary, "income", "5000.00")
record(food, "expense", "799.99")
check(call("GET", budget_path, expect=200)["status"], "ok")

step("One more cent, and the budget warns")
record(food, "expense", "0.01")
check(call("GET", budget_path, expect=200)["status"], "warning")

step("The rest of the limit, and it is reached")
record(food, "expense", "200.00")
check(call("GET", budget_path, expect=200)["status"], "reached")

step("Mistakes are refused: a date in the future, more than two decimals")
record(food, "expense", "10.00", day="2999-01-01", expect=422)
record(food, "expense", "10.005", expect=422)

step("The month, added up to the cent")
report = call("GET", f"/api/v1/reports/monthly?month={month}", expect=200)
check((report["income"], report["expense"], report["balance"]), ("5000.00", "1000.00", "4000.00"))

step("Change the password, and leave: the account goes with all it owns")
change = {"current_password": account["password"], "new_password": "another one for this demo"}
call("POST", "/api/v1/auth/change-password", change, expect=204)
call("POST", "/api/v1/auth/delete-account", {"password": change["new_password"]}, expect=204)
call("GET", "/api/v1/transactions", expect=401)

print("\nEverything answered as expected.")
