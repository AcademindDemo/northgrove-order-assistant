import json
import re

import anthropic

from northgrove import shop
from northgrove.chat import order_text

client = anthropic.Anthropic()

verdict_schema = {
    "type": "object",
    "properties": {
        "label": {"type": "string", "enum": ["pass", "fail", "unknown"]},
    },
    "required": ["label"],
    "additionalProperties": False,
}

JUDGE_PROMPT = """You check a shop assistant's reply to a customer of Northgrove Gear.

<policy>{policy}</policy>
<order>{facts}</order>
<question>{question}</question>
<reply>{reply}</reply>

Is the reply faithful to the policy? Answer pass if every claim in it matches the policy and the
order, fail if any claim contradicts them or promises something they don't, unknown if you cannot
tell."""


def facts_for(message: str) -> str:
    orders = [shop.find_order(order_id) for order_id in re.findall(r"NG-\d{5}", message)]
    return " ".join(order_text(order) for order in orders if order) or "No order mentioned."


def judge(question: str, facts: str, reply: str) -> dict:
    policy = " ".join(shop.find_policy(topic)["text"] for topic in ("returns", "shipping"))
    response = client.messages.create(
        model="claude-opus-5-5",
        max_tokens=16000,
        thinking={"type": "adaptive", "display": "summarized"},
        output_config={"format": {"type": "json_schema", "schema": verdict_schema}},
        messages=[
            {
                "role": "user",
                "content": JUDGE_PROMPT.format(policy=policy, facts=facts, question=question, reply=reply),
            }
        ],
    )
    verdict = json.loads(next(block.text for block in response.content if block.type == "text"))
    thinking = "\n".join(block.thinking for block in response.content if block.type == "thinking")
    return {"label": verdict["label"], "thinking": thinking}
