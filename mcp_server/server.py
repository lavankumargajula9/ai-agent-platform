"""Read-only stdio tools restricted to bundled demo records."""

from mcp.server.mcpserver import MCPServer

from data_pipeline.claims import sample, summarize
from langgraph_agent.graph import route

server = MCPServer("claims-demo")


@server.tool()
def review_claim(claim_id: str) -> dict:
    """Route one synthetic claim through field checks by ID."""
    matches = [row for row in sample() if row["claim_id"] == claim_id]
    if len(matches) != 1:
        return {"error": "Unknown or ambiguous claim ID"}
    return route(matches[0])


@server.tool()
def quality_report() -> dict:
    """Summarize batch validation and totals by payer."""
    return summarize(sample())


if __name__ == "__main__":
    server.run("stdio")
