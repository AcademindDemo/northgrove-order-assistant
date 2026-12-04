import sys

import anthropic

from northgrove import shop

client = anthropic.Anthropic()

SYSTEM_PROMPT = (
    "You are Northgrove Gear's order assistant. Answer customers' questions about "
    "their orders, returns and stock. Use the tools to look up facts; never guess "
    "an order's details or a policy."
)

tools = [
    {
        "name": "get_order",
        "description": "Looks up one order by its id, such as NG-48213.",
        "input_schema": {
            "type": "object",
            "properties": {"order_id": {"type": "string"}},
            "required": ["order_id"],
        },
    },
    {
        "name": "get_policy",
        "description": "Looks up one of the shop's policies: returns or shipping.",
        "input_schema": {
            "type": "object",
            "properties": {"topic": {"type": "string", "enum": ["returns", "shipping"]}},
            "required": ["topic"],
        },
    },
    {
        "name": "check_stock",
        "description": "Checks how many units of a product are in stock.",
        "input_schema": {
            "type": "object",
            "properties": {"product_name": {"type": "string"}},
            "required": ["product_name"],
        },
    },
]


def search_result(source: str, title: str, text: str) -> dict:
    return {
        "type": "search_result",
        "source": source,
        "title": title,
        "content": [{"type": "text", "text": text}],
        "citations": {"enabled": True},
    }


def run_tool(name: str, tool_input: dict) -> list[dict] | str:
    if name == "get_order":
        order = shop.find_order(tool_input["order_id"])
        if order is None:
            return f"No order {tool_input['order_id']}"
        text = f"{', '.join(order['items'])}, {order['status']}, ${order['price_paid']} paid, delivered on {order['delivered_on']}"
        return [search_result(f"order:{order['order_id']}", f"Order {order['order_id']}", text)]
    if name == "get_policy":
        policy = shop.find_policy(tool_input["topic"])
        return [search_result(f"policy:{tool_input['topic']}", policy["title"], policy["text"])]
    if name == "check_stock":
        sku = shop.find_sku(tool_input["product_name"])
        if sku is None:
            return f"No product named {tool_input['product_name']}"
        text = f"{tool_input['product_name']}: {shop.stock_level(sku)} in stock"
        return [search_result(f"stock:{sku}", tool_input["product_name"], text)]
    return f"Unknown tool {name}"


def answer(question: str) -> anthropic.types.Message:
    messages = [{"role": "user", "content": question}]
    while True:
        response = client.messages.create(
            model="claude-opus-5-5",
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            tools=tools,
            messages=messages,
        )
        if response.stop_reason != "tool_use":
            return response
        messages.append({"role": "assistant", "content": response.content})
        results = [
            {"type": "tool_result", "tool_use_id": block.id, "content": run_tool(block.name, block.input)}
            for block in response.content
            if block.type == "tool_use"
        ]
        messages.append({"role": "user", "content": results})


def render(response: anthropic.types.Message) -> str:
    parts = []
    for block in response.content:
        if block.type != "text":
            continue
        parts.append(block.text)
        for citation in block.citations or []:
            parts.append(f" [{citation.source}]")
    return "".join(parts)


def main() -> None:
    question = " ".join(sys.argv[1:]) or "Can I still return order NG-48213?"
    print(render(answer(question)))
