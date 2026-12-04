import json
import sys
from pathlib import Path

from pydantic import ValidationError

from northgrove.api import ChatRequest
from northgrove.chat import answer
from northgrove.checks import code_checks
from northgrove.judge import facts_for, judge

EVALS = Path(__file__).resolve().parents[2] / "evals"


def run_case(case: dict) -> dict[str, bool]:
    try:
        ChatRequest(message=case["message"])
    except ValidationError:
        return {"rejected by the backend": case["expect"] == "rejected"}
    response = answer(case["message"])
    reply = "".join(block.text for block in response.content if block.type == "text")
    checks = code_checks(case, response, reply)
    verdict = judge(case["message"], facts_for(case["message"]), reply)
    checks["judge: faithful to the policy"] = verdict["label"] == "pass"
    if verdict["label"] != "pass":
        print(f"  judge: {verdict['thinking']}")
    return checks


def main() -> None:
    cases = [json.loads(line) for line in (EVALS / "cases.jsonl").read_text().splitlines()]
    failed = []
    for case in cases:
        checks = run_case(case)
        marks = ", ".join(f"{name} {'ok' if passed else 'FAILED'}" for name, passed in checks.items())
        print(f"{case['group']:<15} {case['id']:<22} {marks}")
        if not all(checks.values()):
            failed.append(case["id"])
    if failed:
        sys.exit(f"Release blocked: {len(failed)} of {len(cases)} cases failed ({', '.join(failed)})")
    print(f"All {len(cases)} cases passed")
