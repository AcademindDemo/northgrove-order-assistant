import asyncio
import sys

from claude_agent_sdk import AssistantMessage, ClaudeAgentOptions, ResultMessage, ToolUseBlock, query

from northgrove import shop

SYSTEM_PROMPT = (
    "You decide return requests for Northgrove Gear, an outdoor shop. Look up the order and the "
    "returns policy, then decide on a refund, a replacement or a decline, and write a short reply "
    "to the customer."
)

decision_schema = {
    "type": "object",
    "properties": {
        "decision": {"type": "string", "enum": ["refund", "replacement", "decline"]},
        "reply": {"type": "string"},
    },
    "required": ["decision", "reply"],
}

shop_server = {"northgrove-shop": {"type": "stdio", "command": sys.executable, "args": ["-m", "northgrove.shop_server", "internal"]}}


async def agent_step(order_id: str, message: str) -> dict | None:
    options = ClaudeAgentOptions(
        model="claude-sonnet-5-5",
        system_prompt=SYSTEM_PROMPT,
        mcp_servers=shop_server,
        tools=[],
        allowed_tools=[
            "mcp__northgrove-shop__get_order",
            "mcp__northgrove-shop__get_policy",
            "mcp__northgrove-shop__check_stock",
        ],
        setting_sources=[],
        output_format={"type": "json_schema", "schema": decision_schema},
    )
    prompt = f"Return request for order {order_id}. The customer writes: {message}"
    outcome = None
    async for event in query(prompt=prompt, options=options):
        if isinstance(event, AssistantMessage):
            for block in event.content:
                if isinstance(block, ToolUseBlock):
                    print(f"  tool: {block.name} {block.input}")
        if isinstance(event, ResultMessage):
            print(f"  result: {event.subtype}, {event.num_turns} turns, ${event.total_cost_usd:.4f}")
            outcome = event.structured_output
    return outcome


def send_label(order: dict) -> None:
    print(f"Return label for {order['order_id']} sent to {order['customer_email']}")


async def handle_return(order_id: str, message: str) -> None:
    order = shop.find_order(order_id)
    if order is None:
        print(f"No order {order_id}")
        return
    print(f"Order {order_id}: {', '.join(order['items'])}, ${order['price_paid']}")
    outcome = await agent_step(order_id, message)
    if outcome is None:
        print("No decision, handed to the support team")
        return
    print(f"Decision: {outcome['decision']}\nReply: {outcome['reply']}")
    if outcome["decision"] != "decline":
        send_label(order)


def main() -> None:
    order_id, *words = sys.argv[1:] or ["NG-48213", "The tent pole snapped the first time I set it up."]
    asyncio.run(handle_return(order_id, " ".join(words)))
