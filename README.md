# Claims quality pipeline · LangGraph and MCP

Try a local workflow that checks synthetic claims, routes errors for review and reconciles billed totals by payer. No API key, external database, or network connection is required after installation.

## Two ways to inspect the same data

```mermaid
flowchart TD
  A[Sample CSV] --> B[Field validation]
  B --> C[Batch duplicate check]
  C --> D[Totals and exceptions]
  B --> E[Single claim routing]
  E --> F[Ready or review]
  D --> G[Read-only MCP tools]
  F --> G
```

## Run locally

Use Python 3.11+ in a fresh virtual environment from the repository root.

```sh
python -m pip install -e ".[dev]"
python -m data_pipeline.claims
python -m langgraph_agent.graph
python -m pytest -q
```

The [sample CSV](seed_data/sample_claims.csv) contains 215 records. **191 pass** the field checks and **24 require review**. A row can have multiple issues. Only passing rows contribute to the totals. Amounts are summed with decimal arithmetic.

| Component | Responsibility |
| --- | --- |
| [Pipeline](data_pipeline/claims.py) | Check required fields, code formats, dates and amounts. Quarantine every occurrence of duplicate IDs during batch aggregation. |
| [Graph](langgraph_agent/graph.py) | Route a single row to ready or review with field-level reasons. |
| [MCP server](mcp_server/server.py) | Expose two read-only tools backed by the bundled fixture. |

To connect a stdio MCP client, use the installed environment's Python executable with arguments `-m mcp_server.server`. Call `quality_report` with no arguments or `review_claim` with `{"claim_id":"CLM00215"}`. The latter returns multiple issues. Tests exercise a real in-memory MCP client session.

## Scope

This is a deterministic data quality demo. It makes no payment, eligibility or clinical decisions. Use synthetic data only. The optional PostgreSQL schema and Compose configuration are independent design resources. The demo reads the CSV directly.
