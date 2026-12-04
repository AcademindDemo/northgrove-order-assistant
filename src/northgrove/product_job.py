import csv
import json
import sys
import time
from pathlib import Path

import anthropic

from northgrove.connector import MCP_BETA, mcp_servers, toolset
from northgrove.shop import DATA

client = anthropic.Anthropic()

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
                "model": "claude-haiku-5-5",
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
    batch = client.beta.messages.batches.create(requests=supplier_requests(), betas=[MCP_BETA])
    print(f"Submitted batch {batch.id} with {batch.request_counts.processing} supplier rows")


def collect(batch_id: str) -> None:
    while (batch := client.beta.messages.batches.retrieve(batch_id)).processing_status != "ended":
        print(f"Batch {batch_id} is {batch.processing_status}, checking again in a minute")
        time.sleep(60)
    records = {}
    for entry in client.beta.messages.batches.results(batch_id):
        if entry.result.type != "succeeded":
            print(f"{entry.custom_id}: {entry.result.type}")
            continue
        text = next(block.text for block in entry.result.message.content if block.type == "text")
        records[entry.custom_id] = json.loads(text)
        print(f"{entry.custom_id}: {text}")
    out = Path("out") / f"products-{batch_id}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(records, indent=2))
    print(f"Saved {len(records)} product records to {out}")


def main() -> None:
    match sys.argv[1:]:
        case ["submit"]:
            submit()
        case ["collect", batch_id]:
            collect(batch_id)
        case _:
            sys.exit("usage: northgrove-products submit | collect <batch_id>")
