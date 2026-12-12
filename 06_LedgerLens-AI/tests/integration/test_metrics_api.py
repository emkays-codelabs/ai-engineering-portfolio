"""ADR-17 on PostgreSQL: GET /api/v1/metrics, per-run scope, empty database, Prometheus switch."""

from __future__ import annotations

import pytest
from test_api import api, post_run  # noqa: F401 - the fixture is shared

from app.metrics import definitions as defs

pytestmark = pytest.mark.integration


def ids(body):
    return {m["id"]: m for m in body["metrics"]}


def test_empty_database_reports_not_available_not_zero(api, engine):  # noqa: F811
    from graph_support import reset_db

    reset_db(engine)
    body = api().get("/api/v1/metrics").json()
    m = ids(body)
    assert set(m) == {d.id for d in defs.CATALOGUE}  # the response is exactly the catalogue
    assert (
        m["run.success_rate"]["status"] == "NOT_AVAILABLE"
        and m["run.success_rate"]["value"] is None
    )
    assert m["run.total"]["value"] == "0" and m["find.provenance"]["value"] is None
    assert m["exp.payment_side"]["status"] == "NOT_AVAILABLE"  # needs a run
    states = {a["id"]: a["state"] for a in body["alerts"]}
    assert (
        states["A-RUN-SUCCESS"] == states["A-PROVENANCE"] == "UNKNOWN"
    )  # no data is not "healthy"
    assert states["A-OPEN-HIGH"] == "OK"  # a real count of zero


def test_run_scope_matches_the_database_and_is_stable(api, engine):  # noqa: F811
    client = api()
    created = post_run(client)
    assert created.status_code == 202
    run_id = created.json()["run_id"]
    first = client.get(f"/api/v1/metrics?run_id={run_id}").json()
    again = client.get(f"/api/v1/metrics?run_id={run_id}").json()
    m = ids(first)
    assert first["scope"] == run_id
    assert [x["value"] for x in first["metrics"] if x["kind"] == "DB"] == \
           [x["value"] for x in again["metrics"] if x["kind"] == "DB"]  # reading changes nothing  # fmt: skip
    assert m["run.total"]["value"] == "1"
    assert m["find.total"]["value"] == "8"  # the oracle's eight findings
    assert m["find.provenance"]["value"] == "1.0000"  # every finding keeps its evidence
    assert m["exp.payment_side"]["value"] == "177000.00"  # ADR-15, counted once
    assert m["exp.outstanding"]["value"] == "88500.00"
    assert m["llm.cost"]["status"] == "NOT_AVAILABLE"
    assert all(isinstance(x["value"], (str, type(None))) for x in first["metrics"])  # no floats


def test_unknown_run_is_404_and_prometheus_is_off_by_default(api):  # noqa: F811
    client = api()
    assert (
        client.get("/api/v1/metrics?run_id=00000000-0000-0000-0000-000000000000").status_code == 404
    )
    assert client.get("/api/v1/metrics?run_id=not-a-uuid").status_code == 404
    assert client.get("/api/v1/metrics/prometheus").status_code == 404
