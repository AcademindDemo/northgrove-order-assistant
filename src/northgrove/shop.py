import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data"


def _load(name: str) -> dict:
    return json.loads((DATA / f"{name}.json").read_text())


def find_order(order_id: str) -> dict | None:
    return _load("orders").get(order_id.strip().upper())


def find_policy(topic: str) -> dict | None:
    return _load("policies").get(topic.strip().lower())


def catalog_entry(sku: str) -> dict | None:
    return _load("catalog").get(sku.strip().upper())


def find_sku(product_name: str) -> str | None:
    wanted = product_name.strip().lower()
    for sku, entry in _load("catalog").items():
        if wanted in entry["name"].lower():
            return sku
    return None


def stock_level(sku: str) -> int:
    return _load("stock").get(sku, 0)


def record_refund(order_id: str, amount: float) -> None:
    refunds = Path("out") / "refunds.jsonl"
    refunds.parent.mkdir(exist_ok=True)
    with refunds.open("a") as f:
        f.write(json.dumps({"order_id": order_id, "amount": amount}) + "\n")
