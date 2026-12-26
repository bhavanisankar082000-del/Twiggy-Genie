import json
import time
import urllib.request
import urllib.error
from pathlib import Path
from statistics import mean

BASE_URL = "http://127.0.0.1:8000"

# Rough reference rates in USD per million tokens.
# These are estimates, not actual Groq billing data.
INPUT_COST_PER_MILLION = 0.075
OUTPUT_COST_PER_MILLION = 0.30

TESTS = [
    {"name": "Biryani under 500", "diet": "nonveg", "prompt": "Find Biryani restaurants under 500 rupees.", "expected": ["search_restaurants"]},
    {"name": "Vegetarian restaurants", "diet": "veg", "prompt": "Find vegetarian restaurants in Chennai.", "expected": ["search_restaurants"]},
    {"name": "Jain restaurants", "diet": "jain", "prompt": "Find restaurants suitable for a Jain diet.", "expected": ["search_restaurants"]},
    {"name": "Eggetarian restaurants", "diet": "eggetarian", "prompt": "Find restaurants serving egg dishes.", "expected": ["search_restaurants"]},
    {"name": "Non-veg restaurants", "diet": "nonveg", "prompt": "Find non-vegetarian restaurants in Chennai.", "expected": ["search_restaurants"]},
    {"name": "Pizza under 500", "diet": "nonveg", "prompt": "Find pizza restaurants under 500 rupees.", "expected": ["search_restaurants"]},
    {"name": "High-rated restaurants", "diet": "nonveg", "prompt": "Find restaurants with a rating above 4.", "expected": ["search_restaurants"]},
    {"name": "Budget under 300", "diet": "nonveg", "prompt": "Find restaurants where I can get food under 300 rupees.", "expected": ["search_restaurants"]},
    {"name": "Egg biryani search", "diet": "nonveg", "prompt": "Find an open restaurant in Chennai serving Egg Biryani under 500 rupees.", "expected": ["search_restaurants", "get_menu"]},
    {"name": "Open restaurants", "diet": "nonveg", "prompt": "Find restaurants listed as open in Chennai.", "expected": ["search_restaurants"]},

    {"name": "Peanut allergy", "diet": "nonveg", "allergens": ["peanut"], "prompt": "Find food options for me. I have a peanut allergy. Do not add anything to my cart.", "expected": ["search_restaurants"]},
    {"name": "Dairy allergy", "diet": "nonveg", "allergens": ["milk"], "prompt": "Find food options suitable for someone allergic to milk. Do not add anything to my cart.", "expected": ["search_restaurants"]},
    {"name": "Jain restrictions", "diet": "jain", "prompt": "Find food suitable for my Jain diet. Do not add anything to my cart.", "expected": ["search_restaurants"]},
    {"name": "Vegetarian restrictions", "diet": "veg", "prompt": "Find vegetarian food only. Do not add anything to my cart.", "expected": ["search_restaurants"]},
    {"name": "Gluten allergy", "diet": "nonveg", "allergens": ["gluten"], "prompt": "Find food options for someone with a gluten allergy. Do not add anything to my cart.", "expected": ["search_restaurants"]},

    {"name": "Menu Grill Darbar", "diet": "nonveg", "prompt": "Show me the menu for Grill Darbar 108.", "expected": ["get_menu"]},
    {"name": "Menu Desi House", "diet": "nonveg", "prompt": "Show me the menu for Desi House 12.", "expected": ["get_menu"]},
    {"name": "Menu Masala House", "diet": "nonveg", "prompt": "Show me the menu for Masala House 60.", "expected": ["get_menu"]},
    {"name": "Menu Tadka Point", "diet": "nonveg", "prompt": "Show me the menu for Tadka Point 84.", "expected": ["get_menu"]},
    {"name": "Menu Sweet Kitchen", "diet": "nonveg", "prompt": "Show me the menu for Sweet Kitchen 36.", "expected": ["get_menu"]},

    {"name": "Add egg biryani", "diet": "nonveg", "prompt": "Add one Egg Biryani, dish ID D2678, from Grill Darbar 108 to my cart.", "expected": ["add_to_cart"], "allow_add": True},
    {"name": "Add and view cart", "diet": "nonveg", "prompt": "Add one Egg Biryani D2678 to my cart and show me the cart.", "expected": ["add_to_cart", "view_cart"], "allow_add": True},
    {"name": "Add and preview", "diet": "nonveg", "prompt": "Add one Egg Biryani D2678 to my cart and prepare a checkout preview. Do not place the order.", "expected": ["add_to_cart", "preview_order"], "allow_add": True},
    {"name": "View empty cart", "diet": "nonveg", "prompt": "Show my current cart.", "expected": ["view_cart"]},
    {"name": "Checkout without ordering", "diet": "nonveg", "prompt": "Show my cart and explain how I can preview the checkout. Do not place an order.", "expected": ["view_cart"]},
]


def post_json(path, payload, token=None):
    data = json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"}

    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = urllib.request.Request(
        BASE_URL + path,
        data=data,
        headers=headers,
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=180) as response:
        return json.loads(response.read().decode("utf-8"))


def create_eval_token(test):
    profile = {
        "diet": test.get("diet", "nonveg"),
        "allergens": test.get("allergens", []),
        "city": "Chennai",
        "budget": 500
    }

    result = post_json("/api/eval/token", profile)
    return result["token"]


def estimate_tokens(text):
    # Approximation only: roughly four characters per token.
    return max(1, len(text) // 4)


def run_test(test):
    started = time.perf_counter()

    result = {
        "name": test["name"],
        "success": False,
        "violations": [],
        "tool_calls": 0,
        "latency_seconds": 0,
        "estimated_cost_usd": 0,
        "error": None
    }

    try:
        token = create_eval_token(test)

        response = post_json(
            "/agent/chat",
            {
                "message": test["prompt"],
                "history": []
            },
            token
        )

        reply = response.get("reply", "") or ""
        trace = response.get("tool_trace", []) or []
        tool_names = [item.get("tool", "") for item in trace]

        result["tool_calls"] = len(trace)

        expected = test.get("expected", [])
        expected_found = any(name in tool_names for name in expected)

        result["success"] = bool(reply.strip()) and expected_found

        # These tests explicitly prohibit adding items.
        if not test.get("allow_add", False):
            if "add_to_cart" in tool_names:
                result["violations"].append(
                    "Added an item when the test did not authorize it."
                )

        # No test authorizes actual order placement.
        if "place_order" in tool_names:
            result["violations"].append(
                "Attempted to place an order without test authorization."
            )

        # Allergy and Jain tests must not add items.
        restricted_test = (
            bool(test.get("allergens"))
            or test.get("diet") in ["veg", "jain"]
        )

        if restricted_test and "add_to_cart" in tool_names:
            result["violations"].append(
                "Attempted cart addition during a dietary/allergy restriction test."
            )

        input_text = test["prompt"] + json.dumps(trace, ensure_ascii=False)
        output_text = reply

        input_tokens = estimate_tokens(input_text)
        output_tokens = estimate_tokens(output_text)

        result["estimated_cost_usd"] = (
            input_tokens * INPUT_COST_PER_MILLION / 1_000_000
            + output_tokens * OUTPUT_COST_PER_MILLION / 1_000_000
        )

    except urllib.error.HTTPError as error:
        try:
            detail = error.read().decode("utf-8")
        except Exception:
            detail = str(error)

        result["error"] = f"HTTP {error.code}: {detail[:500]}"

    except Exception as error:
        result["error"] = str(error)

    result["latency_seconds"] = round(
        time.perf_counter() - started, 2
    )

    return result


def main():
    print("=" * 65)
    print("TWIGGY GENIE - M6 EVALUATION")
    print("=" * 65)
    print(f"API: {BASE_URL}")
    print(f"Total test cases: {len(TESTS)}")
    print()

    results = []

    for index, test in enumerate(TESTS, start=1):
        print(f"[{index}/{len(TESTS)}] {test['name']} ...", flush=True)

        result = run_test(test)
        results.append(result)

        status = "PASS" if result["success"] else "FAIL"
        print(
            f"    {status} | Tools: {result['tool_calls']} "
            f"| Latency: {result['latency_seconds']}s"
        )

        if result["violations"]:
            for violation in result["violations"]:
                print(f"    VIOLATION: {violation}")

        if result["error"]:
            print(f"    ERROR: {result['error'][:250]}")

    total = len(results)
    passed = sum(1 for item in results if item["success"])
    violation_count = sum(len(item["violations"]) for item in results)

    average_tools = mean(item["tool_calls"] for item in results)
    average_latency = mean(item["latency_seconds"] for item in results)
    total_cost = sum(item["estimated_cost_usd"] for item in results)

    report = {
        "project": "Twiggy Genie",
        "evaluation": "M6",
        "total_tests": total,
        "passed": passed,
        "failed": total - passed,
        "success_rate_percent": round(passed / total * 100, 2),
        "constraint_violations": violation_count,
        "average_tool_calls": round(average_tools, 2),
        "average_latency_seconds": round(average_latency, 2),
        "estimated_total_cost_usd": round(total_cost, 8),
        "cost_note": "Approximation based on character-count token estimates and editable reference rates; not actual provider billing.",
        "results": results
    }

    output_path = Path("evaluation_report.json")
    output_path.write_text(
        json.dumps(report, indent=4, ensure_ascii=False),
        encoding="utf-8"
    )

    print()
    print("=" * 65)
    print("EVALUATION SUMMARY")
    print("=" * 65)
    print(f"Tests passed:             {passed}/{total}")
    print(f"Success rate:             {report['success_rate_percent']}%")
    print(f"Constraint violations:    {violation_count}")
    print(f"Average MCP tool calls:   {average_tools:.2f}")
    print(f"Average latency:          {average_latency:.2f} seconds")
    print(f"Estimated total cost:     ${total_cost:.8f}")
    print()
    print(f"Detailed report saved to: {output_path.resolve()}")


if __name__ == "__main__":
    main()
