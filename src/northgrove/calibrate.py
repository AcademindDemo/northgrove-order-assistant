import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from northgrove.evals import EVALS
from northgrove.judge import judge


def report(name: str, people: list[str], judged: list[str]) -> None:
    total = len(people)
    agreed = sum(p == j for p, j in zip(people, judged))
    fails = people.count("fail")
    caught = sum(p == "fail" and j == "fail" for p, j in zip(people, judged))
    people_share, judged_share = Counter(people), Counter(judged)
    chance = sum(people_share[label] * judged_share[label] for label in people_share) / total**2
    kappa = (agreed / total - chance) / (1 - chance)
    print(f"{name}: agrees on {agreed} of {total} ({agreed / total:.0%}), catches {caught} of {fails} fails, kappa {kappa:.2f}")


def main() -> None:
    labels = [json.loads(line) for line in (EVALS / "labels.jsonl").read_text().splitlines()]
    with ThreadPoolExecutor(max_workers=8) as pool:
        verdicts = list(pool.map(lambda row: judge(row["question"], row["facts"], row["reply"]), labels))
    people = [row["label"] for row in labels]
    report("Always Pass", people, ["pass"] * len(people))
    report("Our judge", people, [verdict["label"] for verdict in verdicts])
    for row, verdict in zip(labels, verdicts):
        if row["label"] != verdict["label"]:
            print(f"\n{row['id']}: people said {row['label']}, the judge said {verdict['label']}")
            print(f"  reply: {row['reply']}\n  judge: {verdict['thinking']}")
