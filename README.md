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

## What's where

- `src/northgrove/chat.py`: the order assistant, a Messages API call with three tools whose
  results are `search_result` blocks Claude cites.
- `src/northgrove/shop.py` and `data/`: the shop's orders, policies, catalog and stock.
