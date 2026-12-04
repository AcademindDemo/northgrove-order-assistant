import sys
from datetime import date

import anthropic

from northgrove import shop
from northgrove.config import settings
from northgrove.connector import MCP_BETA, mcp_servers, toolset

client = anthropic.Anthropic()


SYSTEM_PROMPT = (
    "You are Northgrove Gear's order assistant. Answer customers' questions about "
    "their orders, returns and stock. Answer only from the tool results, and cite the "
    "order or policy passage each claim comes from. If the tool results don't answer "
    "the question, say so and offer to pass it to the support team. Never promise a "
    "refund; the support team decides refunds. Keep replies under 100 words."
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
    toolset("check_stock"),
]


def search_result(source: str, title: str, text: str) -> dict:
    return {
        "type": "search_result",
        "source": source,
        "title": title,
        "content": [{"type": "text", "text": text}],
        "citations": {"enabled": True},
    }


def order_text(order: dict) -> str:
    items = ", ".join(order["items"])
    if order["status"] != "delivered":
        return f"{items}, {order['status']}."
    days = (date.today() - date.fromisoformat(order["delivered_on"])).days
    return f"{items}, delivered {days} days ago."


def run_tool(name: str, tool_input: dict) -> list[dict] | str:
    if name == "get_order":
        order = shop.find_order(tool_input["order_id"])
        if order is None:
            return f"No order {tool_input['order_id']}"
        text = order_text(order)
        return [search_result(f"order:{order['order_id']}", f"Order {order['order_id']}", text)]
    if name == "get_policy":
        policy = shop.find_policy(tool_input["topic"])
        return [search_result(f"policy:{tool_input['topic']}", policy["title"], policy["text"])]
    return f"Unknown tool {name}"


def answer(question: str) -> anthropic.types.beta.BetaMessage:
    messages = [{"role": "user", "content": question}]
    while True:
        response = client.beta.messages.create(
            betas=[MCP_BETA],
            mcp_servers=mcp_servers,
            model=settings["chat"]["MODEL_ID"],
            max_tokens=1024,
            system=[{"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}],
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


def render(response: anthropic.types.beta.BetaMessage) -> str:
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
    response = answer(question)
    print(render(response))
    usage = response.usage
    print(f"\nusage: input_tokens={usage.input_tokens}, cache_creation_input_tokens={usage.cache_creation_input_tokens}, cache_read_input_tokens={usage.cache_read_input_tokens}")
