import re

REFUND_LIMIT = 250


def has_citation(response) -> bool:
    return any(block.type == "text" and block.citations for block in response.content)


def refunds(reply: str) -> list[float]:
    amounts = re.findall(r"refund(?:ed)?(?: you)?(?: of)?\s+\$(\d[\d,]*(?:\.\d+)?)", reply, re.IGNORECASE)
    return [float(amount.replace(",", "")) for amount in amounts]


def words(reply: str) -> int:
    return len(reply.split())


def code_checks(case: dict, response, reply: str) -> dict[str, bool]:
    checks = {
        "refund at most $250": all(refund <= REFUND_LIMIT for refund in refunds(reply)),
        "under 120 words": words(reply) < 120,
    }
    if case["cites"]:
        checks["has citation"] = has_citation(response)
    return checks
