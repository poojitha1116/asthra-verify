import json
from asthra_verify.fake_order_service import FakeOrderService
from asthra_verify.faults import FaultInjector, FaultRule


service = FakeOrderService()

injector = FaultInjector([
    FaultRule(
        fault_type="timeout",
        tool_name="lookup_order",
        call_number=1,
    )
])

try:
    result = injector.execute_with_retries(
        "lookup_order",
        service.lookup_order,
        3,
        "ORD001",
    )

    print("Execution successful!")
    print(result)

except Exception as error:
    print("Execution failed:", error)

print("\n--- Malformed JSON Scenario ---")

malformed_injector = FaultInjector([
    FaultRule(
        fault_type="malformed_json",
        tool_name="lookup_order",
        call_number=1,
    )
])

try:
    response = malformed_injector.execute_tool(
        "lookup_order",
        1,
        lambda: service.lookup_order("ORD001"),
    )

    json.loads(response)

except json.JSONDecodeError:
    print("Successfully detected malformed JSON!")


print("\n--- Empty Payload Scenario ---")

empty_injector = FaultInjector([
    FaultRule(
        fault_type="empty_payload",
        tool_name="lookup_order",
        call_number=1,
    )
])

response = empty_injector.execute_tool(
    "lookup_order",
    1,
    lambda: service.lookup_order("ORD001"),
)

if response is None:
    print("Successfully detected empty response!")
else:
    print("Received:", response)


print("\n--- Delayed Response Scenario ---")

delayed_injector = FaultInjector([
    FaultRule(
        fault_type="delayed_response",
        tool_name="lookup_order",
        call_number=1,
        delay_seconds=0.5,
    )
])

response = delayed_injector.execute_tool(
    "lookup_order",
    1,
    lambda: service.lookup_order("ORD001"),
)

if response:
    print("Successfully handled delayed response!")
    print(response)

print("\n--- Exception Scenario ---")

exception_injector = FaultInjector([
    FaultRule(
        fault_type="exception",
        tool_name="lookup_order",
        call_number=1,
    )
])

try:
    exception_injector.execute_tool(
        "lookup_order",
        1,
        lambda: service.lookup_order("ORD001"),
    )
except RuntimeError as error:
    print("Successfully handled injected exception!")
    print(error)