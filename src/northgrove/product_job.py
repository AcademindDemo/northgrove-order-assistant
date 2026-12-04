import csv
import json
import sys
import time
from pathlib import Path

import anthropic

from northgrove.config import settings
from northgrove.connector import MCP_BETA, mcp_servers, toolset
from northgrove.shop import DATA

client = anthropic.Anthropic()

OUT = Path("out")
RESEND = OUT / "resend.json"

product_schema = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "weight_grams": {"type": "integer"},
        "material": {"type": "string"},
        "season": {"type": "string", "enum": ["3-season", "4-season", "all-season"]},
        "price": {"type": "number"},
        "sale_price": {"type": "number"},
    },
    "required": ["name", "weight_grams", "material", "season", "price", "sale_price"],
    "additionalProperties": False,
}

PROMPT = """Turn this supplier row into a product record for Northgrove Gear's catalog.
Look up the SKU's catalog entry and use the product name and season the shop uses.
Use the regular retail price (RRP) as price and the promotional price as sale_price.

<supplier_row sku="{sku}">{text}</supplier_row>"""


output_config = {"effort": "low", "format": {"type": "json_schema", "schema": product_schema}}


def supplier_rows() -> dict[str, str]:
    with open(DATA / "supplier_rows.csv", newline="") as f:
        return {row["sku"]: row["supplier_text"] for row in csv.DictReader(f)}


def supplier_requests() -> list[dict]:
    return [
        {
            "custom_id": f"sku-{sku}",
            "params": {
                "model": settings["products"]["MODEL_ID"],
                "max_tokens": 2048,
                "mcp_servers": mcp_servers,
                "tools": [toolset("get_catalog_entry")],
                "output_config": output_config,
                "messages": [{"role": "user", "content": PROMPT.format(sku=sku, text=text)}],
            },
        }
        for sku, text in supplier_rows().items()
    ]


def submit() -> None:
    resend = json.loads(RESEND.read_text()) if RESEND.exists() else []
    requests = supplier_requests() + resend
    batch = client.beta.messages.batches.create(requests=requests, betas=[MCP_BETA])
    OUT.mkdir(exist_ok=True)
    (OUT / f"requests-{batch.id}.json").write_text(json.dumps(requests))
    RESEND.unlink(missing_ok=True)
    print(f"Submitted batch {batch.id} with {len(requests)} requests, {len(resend)} of them resent")


def collect(batch_id: str) -> None:
    while (batch := client.beta.messages.batches.retrieve(batch_id)).processing_status != "ended":
        print(f"Batch {batch_id} is {batch.processing_status}, checking again in a minute")
        time.sleep(60)
    records, expired = {}, []
    for entry in client.beta.messages.batches.results(batch_id):
        match entry.result.type:
            case "succeeded":
                text = next(block.text for block in entry.result.message.content if block.type == "text")
                records[entry.custom_id] = json.loads(text)
                print(f"{entry.custom_id}: succeeded {text}")
            case "expired":
                expired.append(entry.custom_id)
                print(f"{entry.custom_id}: expired, resent tomorrow night")
            case "errored":
                print(f"{entry.custom_id}: errored, {entry.result.error.error.message}")
            case other:
                print(f"{entry.custom_id}: {other}")
    OUT.mkdir(exist_ok=True)
    out = OUT / f"products-{batch_id}.json"
    out.write_text(json.dumps(records, indent=2))
    print(f"Saved {len(records)} product records to {out}")
    if expired:
        sent = json.loads((OUT / f"requests-{batch_id}.json").read_text())
        RESEND.write_text(json.dumps([request for request in sent if request["custom_id"] in expired]))


def main() -> None:
    match sys.argv[1:]:
        case ["submit"]:
            submit()
        case ["collect", batch_id]:
            collect(batch_id)
        case _:
            sys.exit("usage: northgrove-products submit | collect <batch_id>")
