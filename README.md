# Northgrove order assistant

Northgrove Gear is a made-up outdoor shop. This project is its order assistant: customers ask about
their orders, returns and stock, and Claude answers from the shop's own data, citing the order and
the policy it used.

This is a demo for Academind's Claude Certified Developer course; the concepts are the same in any
language Anthropic's SDKs serve. All customers, orders and products are made up.

## Run it

You need [uv](https://docs.astral.sh/uv/) and an Anthropic API key from the
[Claude Console](https://platform.claude.com/).

```sh
export ANTHROPIC_API_KEY=your-key
uv run northgrove-chat "Can I still return order NG-48213?"
```

The nightly product-data job sends the supplier rows as one Message Batch and collects the
records once the batch has ended:

```sh
uv run northgrove-products submit
uv run northgrove-products collect msgbatch_...
```

## What's where

- `src/northgrove/chat.py`: the order assistant, a Messages API call with three tools whose
  results are `search_result` blocks Claude cites.
- `src/northgrove/product_job.py`: the nightly product-data job, a Message Batch whose requests
  use structured outputs, results matched by `custom_id`.
- `src/northgrove/shop.py` and `data/`: the shop's orders, policies, catalog and stock.
