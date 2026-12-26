"""The private pages' data (valuescreen/site/private.py): written to web/data-private/ only, never to the published
web/data/, and kept out of git."""
import datetime as dt
import json
import subprocess

from valuescreen import loader
from valuescreen import research as R
from valuescreen.site import out, private

WEEK = {"date": dt.date(2026, 11, 15), "title": "t", "themes": ["silver"], "macro": {"Fed": "on hold"},
        "if_then": [{"asset": "GOLD", "when": "below", "level": [3500, 3600], "then": "add"}],
        "assets": {"GOLD": {"name": "Gold", "stance": "neutral", "support": [3500], "resistance": [[3900, 3955]]},
                   "GOLD/SILVER": {"name": "ratio", "support": [62]}}}


def monthly_chart():
    from valuescreen import price_chart
    months = [f"{2024 + m // 12}-{m % 12 + 1:02d}-01" for m in range(30)]   # it needs 24 months or more
    return price_chart.payload_monthly("Gold", [(d, 3000.0 + 20 * i) for i, d in enumerate(months)], "gold month-end")


def test_the_research_page_and_its_charts_go_to_the_private_folder_only():
    rows = R.evaluate(WEEK, {"GOLD": 3647.0}, {})
    written = private.research(WEEK, rows, {}, {"GOLD": monthly_chart(), "GOLD/SILVER": monthly_chart()}, {}, [WEEK])
    assert all(out.PRIVATE in p.parents for p in written) and not out.PUBLIC.exists()
    page = json.loads((out.PRIVATE / "research" / "2026-11-15.json").read_text())
    assert [a["chart"] for a in page["assets"]] == ["research/2026-11-15/GOLD.chart.json",
                                                   "research/2026-11-15/GOLD_SILVER.chart.json"]   # a safe file name
    chart = json.loads((out.PRIVATE / page["assets"][0]["chart"]).read_text())
    assert chart["kind"] == "chart" and chart["data"]["monthly_only"]
    assert page["macro"] == [{"name": "Fed", "text": "on hold"}] and page["assets"][1]["history"] == []


def test_a_rerun_replaces_the_weeks_charts():
    rows = R.evaluate(WEEK, {"GOLD": 3647.0}, {})
    private.research(WEEK, rows, {}, {"GOLD": monthly_chart(), "GOLD/SILVER": monthly_chart()}, {}, [WEEK])
    private.research(WEEK, rows, {}, {"GOLD": monthly_chart()}, {}, [WEEK])
    assert sorted(p.name for p in (out.PRIVATE / "research" / "2026-11-15").iterdir()) == ["GOLD.chart.json"]


def test_the_decisions_page_goes_to_the_private_folder_only():
    cfg = {"as_of": dt.date(2026, 11, 18), "buy_zone": {}}
    path = private.decisions("core", "Core", [], [], cfg)
    assert out.PRIVATE in path.parents and not out.PUBLIC.exists()


def test_git_ignores_every_private_folder():
    for path in ("web/data-private/research/2026-11-15.json", "data/private/research/2026-11-15.yaml",
                 "output/private/site/index.html", "web/.svelte-kit-private/output"):
        ignored = subprocess.run(["git", "check-ignore", "-q", path], cwd=loader.ROOT).returncode == 0
        assert ignored, f"{path} is not git-ignored"
