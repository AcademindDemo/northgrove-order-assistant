# Northgrove order assistant

Northgrove Gear is a made-up outdoor shop. This project is its order assistant: customers ask about
their orders, returns and stock, and Claude answers from the shop's own data, citing the order and
the policy it used.

This is a demo for Academind's Claude Certified Developer course; the concepts are the same in any
language Anthropic's SDKs serve. All customers, orders and products are made up.

## Run it

You need [uv](https://docs.astral.sh/uv/) and a [Claude Console](https://platform.claude.com/)
account. On your laptop, sign in once in the browser, or set an API key:

```sh
ant auth login   # or: export ANTHROPIC_API_KEY=your-key
uv run northgrove-chat "Can I still return order NG-48213?"
```

Each feature reads its model and the shop's MCP URL from `config/<environment>.toml`, picked by
`NORTHGROVE_ENV` (`development` unless set). Changing a model is a config change, not a code
change. In production every feature runs with its own API key from the secrets manager, so the
Console's usage and cost pages show each feature's spend by key.

The nightly product-data job sends the supplier rows as one Message Batch and collects the
records once the batch has ended:

```sh
uv run northgrove-products submit
uv run northgrove-products collect msgbatch_...
```

A batch's results are ready within 24 hours. `collect` keeps the `succeeded` ones, reports
`errored` ones and puts `expired` requests into the next night's `submit`.

The chat widget in `web/` talks only to the shop's backend at `/api/chat`; the API key stays on
the backend:

```sh
uv run northgrove-api
```

Then open http://127.0.0.1:8080.

Return requests run as a workflow with one agent step, built on the Claude Agent SDK: code finds
the order, the agent decides on a refund, a replacement or a decline, and code sends the return
label. A refund waits for the support team's yes in the terminal:

```sh
uv run northgrove-returns NG-48213 "The tent pole snapped the first time I set it up."
```

Stock checks and catalog lookups go through Northgrove's MCP server, which Claude reaches with the
MCP connector. Its hosts in `config/` are made up: run the server yourself, put it behind a public
HTTPS host of your own and set that host as `MCP_URL` in `config/development.toml`.

```sh
uv run northgrove-shop-server
```

The test set in `evals/cases.jsonl` runs every case through the assistant, code checks and an LLM
judge, and blocks a release when one fails. The judge is calibrated against 50 answers people
labelled in `evals/labels.jsonl`:

```sh
uv run northgrove-evals
uv run northgrove-calibrate
```

`.github/workflows/evals.yml` runs the test set on every pull request, and
`.github/workflows/review.yml` has Claude Code review every pull request with the `code-review`
plugin and comment on it, without anyone mentioning Claude. Both need a repository secret
`ANTHROPIC_API_KEY`.

The nightly job's records go through `northgrove-validate out/products-<batch id>.json`, which
checks them in code, asks Claude for one correction and leaves what still fails for review.

## What's where

- `src/northgrove/chat.py`: the order assistant, a Messages API call whose order and policy tools
  return `search_result` blocks Claude cites, and whose stock check runs on the MCP server.
- `src/northgrove/api.py` and `web/`: the backend's `POST /api/chat` and the chat widget that calls
  it. Only the backend holds `ANTHROPIC_API_KEY`.
- `src/northgrove/agent.py`: the returns workflow and its agent step, which reaches the shop's
  tools through the same MCP server, started over stdio with the order and policy tools in place
  of the catalog lookup. Each tool says what it does not know, and `get_order` returns only the
  fields a decision needs. `issue_refund` asks the support team first (`can_use_tool`), a
  `PreToolUse` hook refuses refunds over $250, `max_turns` and `max_budget_usd` hand a stuck run to
  the support team, and an `order-lookup` subagent does the lookups in its own context. The
  customer's return reason is screened first (`screen.py`, on Claude Haiku) and reaches the agent
  only as tool content, which the system prompt marks as untrusted data.
- `src/northgrove/product_job.py`: the nightly product-data job, a Message Batch whose requests
  use structured outputs and the catalog lookup on the MCP server, results matched by `custom_id`.
- `src/northgrove/validate.py`: the product records' checks in code, one correction, a review list.
- `src/northgrove/evals.py`, `checks.py`, `judge.py` and `calibrate.py`: the test set's runner, its
  code checks, the judge and the judge's calibration against people's labels.
- `src/northgrove/shop_server.py`: Northgrove's MCP server with the read-only `check_stock` and
  `get_catalog_entry` tools. `connector.py` holds the MCP connector settings.
- `src/northgrove/shop.py` and `data/`: the shop's orders, policies, catalog and stock.
- `config/` and `src/northgrove/config.py`: each environment's model per feature and MCP server URL,
  picked by `NORTHGROVE_ENV`.

## Usage per feature

The Console's usage and cost pages filter by workspace, model and API key, not by feature. Each
feature has its own key in production, so grouping the usage page by API key shows what the order
chat, the returns agent and the product job each cost.

## When a model retires

Every pinned model is retired eventually. A deprecation notice comes at least 60 days before the
retirement date, and after it requests to that id fail with `404 not_found_error`. When a notice
arrives:

1. Rerun the evals against the replacement model.
2. Change `MODEL_ID` in `config/`.
3. Release.
