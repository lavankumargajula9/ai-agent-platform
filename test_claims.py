from data_pipeline.claims import sample, summarize, validate
from langgraph_agent.graph import route
from mcp_server.server import quality_report, review_claim


def test_batch():
    report = quality_report()
    assert report["rows"] == 215
    assert report["valid"] + report["review"] == 215
    assert 0 < report["review"] < 215


def test_duplicate():
    row = sample()[0]
    report = summarize([row, row])
    assert report["review"] == 2 and not report["billed_by_payer"]


def test_graph():
    rows = sample()
    assert route(rows[0]) == {"queue": "ready", "issues": []}
    assert route(rows[-1])["queue"] == "review"
    assert review_claim(rows[0]["claim_id"]) == route(rows[0])
    assert "error" in review_claim("unknown")


def test_amounts():
    for bad in ["NaN", "-1", "0.001", "abc", "Infinity", "0"]:
        assert validate(dict(sample()[0], billed_amount=bad)) == [
            "invalid billed_amount"
        ]


def test_fields():
    assert "invalid service_date" in validate(
        dict(sample()[0], service_date="2025-02-30")
    )
    assert "missing patient_id" in validate({})


def test_mcp_session():
    import anyio
    from mcp.client import Client

    from mcp_server.server import server

    async def session():
        async with Client(server) as client:
            tools = (await client.list_tools()).tools
            assert {t.name for t in tools} == {"quality_report", "review_claim"}
            result = await client.call_tool("review_claim", {"claim_id": "CLM00215"})
            assert not result.is_error
            assert "review" in result.content[0].text

    anyio.run(session)


def test_short_or_extra_csv_fields_are_flagged():
    row = sample()[0]
    assert "missing billed_amount" in validate({**row, "billed_amount": None})
    assert "unexpected fields" in validate({**row, None: ["surplus"]})
    assert summarize([{**row, "billed_amount": None}])["review"] == 1
