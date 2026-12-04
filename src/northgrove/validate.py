import json
import sys
from pathlib import Path

from northgrove.config import settings
from northgrove.product_job import PROMPT, client, output_config, supplier_rows

MAX_RETRIES = 1

CORRECTION = (
    "This record fails our checks: {errors}. Correct it from the supplier row, and keep every "
    "value exactly as the row states it."
)


def problems(record: dict) -> list[str]:
    errors = []
    if record["sale_price"] >= record["price"]:
        errors.append(f"sale_price {record['sale_price']:.2f} is not below price {record['price']:.2f}")
    return errors


def correct(sku: str, record: dict, errors: list[str]) -> dict:
    response = client.messages.create(
        model=settings["products"]["MODEL_ID"],
        max_tokens=2048,
        output_config=output_config,
        messages=[
            {"role": "user", "content": PROMPT.format(sku=sku, text=supplier_rows()[sku])},
            {"role": "assistant", "content": json.dumps(record)},
            {"role": "user", "content": CORRECTION.format(errors="; ".join(errors))},
        ],
    )
    return json.loads(next(block.text for block in response.content if block.type == "text"))


def check(custom_id: str, record: dict) -> tuple[dict, list[str]]:
    errors = problems(record)
    attempt = 0
    while errors and attempt < MAX_RETRIES:
        attempt += 1
        print(f"{custom_id}: {'; '.join(errors)}, correction attempt {attempt} of {MAX_RETRIES}")
        record = correct(custom_id.removeprefix("sku-"), record, errors)
        print(f"{custom_id}: {json.dumps(record)}")
        errors = problems(record)
    return record, errors


def main() -> None:
    records = json.loads(Path(sys.argv[1]).read_text())
    approved, needs_review = {}, {}
    for custom_id, record in records.items():
        record, errors = check(custom_id, record)
        if errors:
            needs_review[custom_id] = {"record": record, "errors": errors}
            print(f"{custom_id}: needs review, {'; '.join(errors)}")
        else:
            approved[custom_id] = record
            print(f"{custom_id}: approved")
    out = Path("out")
    (out / "catalog-updates.json").write_text(json.dumps(approved, indent=2))
    (out / "needs-review.json").write_text(json.dumps(needs_review, indent=2))
    print(f"{len(approved)} records approved, {len(needs_review)} for review")
