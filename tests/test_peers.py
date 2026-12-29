"""Peer comparison for miners (valuescreen/peers.py): groups, metal-equivalent output and reserves, EV per unit and
the group medians."""
import copy
import datetime as dt
from pathlib import Path

import pytest

from valuescreen import engine, loader, peers
from valuescreen.site import out, schema

FIXTURE = Path(__file__).parent / "fixtures" / "nov2026"
CFG = dict(loader.load_config(FIXTURE / "config.yaml"), as_of=dt.date(2026, 11, 4))
COMPANIES = loader.load_companies(FIXTURE / "companies")
SPOT = {"gold": 4000.0, "silver": 50.0, "copper": 5.0, "uranium": 80.0}


@pytest.mark.parametrize("model, sector, group", [
    ("producer", "gold", "gold"), ("producer", "royalty", "royalty"), ("producer", "royalty (oil & gas)", None),
    ("producer", "energy", None), ("developer", "uranium", "developer"), ("physical", "uranium", "physical"),
    ("liquid", "uranium", None), ("growth", "tech", None),
])
def test_groups(model, sector, group):
    assert peers.group_of({"model": model}, {"sector": sector}) == group


def test_output_is_counted_in_the_main_metal_at_spot():
    c = {"period": {"per_year": 4}, "metals": [{"metal": "gold", "units": 0.1, "realised": 3900},
                                                {"metal": "silver", "units": 2.0, "realised": 45}]}
    assert peers.production(c, "gold", SPOT) == pytest.approx(0.4 + 8.0 * 50 / 4000)          # 0.5 Moz gold-eq
    assert peers.production(c, "silver", SPOT) == pytest.approx(0.4 * 4000 / 50 + 8.0)
    cameco = {"period": {"per_year": 1}, "reserves": {"units": 400.0, "yearly_production": 20.0}}
    assert peers.production(cameco, "uranium", SPOT) == 20.0
    assert peers.production({"period": {"per_year": 1}}, "uranium", SPOT) is None


def test_reserves_per_metal_one_figure_a_stated_life_or_none():
    c = {"metals": [{"metal": "gold", "units": 0.1, "realised": 3900}, {"metal": "silver", "units": 2.0, "realised": 45}]}
    assert peers.reserves({**c, "reserves": {"units": {"gold": 10.0, "silver": 400.0}}}, "gold", SPOT, 1.0) == (15.0, "")
    assert peers.reserves({**c, "reserves": {"units": 10.0}}, "gold", SPOT, 1.0) == (10.0, "")
    value, note = peers.reserves({**c, "reserves": {"life_years": 20}}, "gold", SPOT, 0.5)
    assert value == 10.0 and "reserve life" in note
    assert peers.reserves(c, "gold", SPOT, 0.5) == (None, "not on file")


def run(tickers):
    return engine.run(COMPANIES, tickers, CFG)


def test_ev_per_ounce_and_medians_from_three_companies():
    results = run(["AEM", "NEM", "AGI"])
    t = peers.table(results, COMPANIES, CFG)
    (gold,) = t["groups"]
    assert gold["key"] == "gold" and gold["unit"] == "oz" and len(gold["rows"]) == 3
    aem = next(r for r in gold["rows"] if r["ticker"] == "AEM")
    r = results["AEM"]
    assert aem["ev_usd_m"] == pytest.approx(r["market_value_usd_bn"] * 1000 * (1 - r["nc"] / r["price"]), rel=1e-6)
    assert aem["ev_per_production"] == pytest.approx(aem["ev_usd_m"] / aem["production"])
    assert aem["price_to_value"] == pytest.approx(r["price"] / r["v_low"])
    evs = sorted(x["ev_per_production"] for x in gold["rows"])
    assert gold["medians"]["ev_per_production"] == evs[1]
    assert [x["ev_per_production"] for x in gold["rows"]] == evs                   # cheapest output first
    out.check(t, schema.Peers)


def test_fewer_than_three_figures_give_no_median_and_too_few_miners_no_table():
    two = peers.table(run(["AEM", "NEM", "NXE"]), COMPANIES, CFG)
    gold = next(g for g in two["groups"] if g["key"] == "gold")
    assert all(m is None for m in gold["medians"].values())
    assert peers.table(run(["AEM", "MSFT"]), COMPANIES, CFG) is None


def test_developers_and_physical_holders_compare_on_price_to_nav():
    results = run(["NXE", "DNN", "ABRA", "AEM"])
    devs = next(g for g in peers.table(results, COMPANIES, CFG)["groups"] if g["key"] == "developer")
    assert devs["kind"] == "nav" and {r["ticker"] for r in devs["rows"]} == {"NXE", "DNN", "ABRA"}
    assert all(r["price_to_value"] == results[r["ticker"]]["pnav"] for r in devs["rows"])
    assert devs["medians"]["price_to_value"] is not None


def test_a_company_without_a_balance_still_gets_its_market_value_as_ev():
    c = copy.deepcopy(COMPANIES)
    del c["AEM"]["balance"]
    row = peers.row(run(["AEM"])["AEM"], c["AEM"], CFG, "gold")
    assert row["ev_usd_m"] == row["market_cap_usd_m"]
