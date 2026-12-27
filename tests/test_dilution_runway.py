"""Fully diluted shares (dilution.py) and cash runway (runway.py)."""
import copy
import datetime as dt
from pathlib import Path

import pytest

from valuescreen import dilution, kinds, loader, models, rules, runway, wording
from valuescreen.engine import run
from valuescreen.settings import ValidationError

FIXTURE = Path(__file__).parent / "fixtures" / "nov2026"
CFG = dict(loader.load_config(FIXTURE / "config.yaml"), as_of=dt.date(2026, 11, 4))
COMPANIES = loader.load_companies(FIXTURE / "companies")
ABRA = COMPANIES["ABRA"]     # developer: 165.49m shares, price C$11.77
AEM = COMPANIES["AEM"]       # producer


def with_block(c, name, **block):
    c = copy.deepcopy(c)
    c[name] = {"as_of": dt.date(2026, 9, 30), "source": "test", **block}
    return c


def test_only_options_in_the_money_are_counted_with_their_cash():
    c = with_block(ABRA, "dilution", items=[{"kind": "options", "count_m": 10.0, "strike": 5.0, "currency": "CAD"},
                                            {"kind": "warrants", "count_m": 20.0, "strike": 15.0, "currency": "CAD"},
                                            {"kind": "units", "count_m": 1.5}])
    diluted, d = dilution.apply(c, CFG)
    assert (d["basic_m"], d["added_m"], d["diluted_m"]) == (165.49, 11.5, pytest.approx(176.99))
    assert diluted["shares_m"] == pytest.approx(176.99) and c["shares_m"] == 165.49      # the file is left as it was
    assert d["cash"] == pytest.approx(50.0)                                               # 10m options × C$5
    assert [x["counted"] for x in d["items"]] == [True, False, True]


def test_the_value_is_per_fully_diluted_share():
    plain = run({"ABRA": ABRA}, ["ABRA"], CFG)["ABRA"]
    c = with_block(ABRA, "dilution", items=[{"kind": "options", "count_m": 10.0, "strike": 5.0, "currency": "CAD"}])
    r = run({"ABRA": c}, ["ABRA"], CFG)["ABRA"]
    # NAV per share = (project + cash) ÷ shares: the shares grow by 10m and the cash by 10m × C$5
    assert r["v_low"] < plain["v_low"]
    project = plain["v_low"] * 165.49 - models.net_cash_ps(ABRA, CFG) * 165.49
    expected = (project + models.net_cash_ps(ABRA, CFG) * 165.49 + 50.0) / 175.49
    assert r["v_low"] == pytest.approx(expected, rel=1e-6)
    step = dilution.step(r)
    assert "165.5m basic + 10.0m from options in the money" in step and "<b>175.5m</b>" in step and "C$50.0m" in step
    assert ("Shares – basic / fully diluted (in the money)", "165.5m / 175.5m", True) in wording.key_figures(r)


def test_a_convertible_in_the_money_trades_its_notes_for_shares():
    c = with_block(AEM, "dilution", items=[{"kind": "convertible", "count_m": 5.0, "strike": 1.0, "currency": "USD",
                                            "principal": 100.0}])
    r = run({"AEM": c}, ["AEM"], CFG)["AEM"]
    assert r["dilution"]["added_m"] == 5.0 and r["dilution"]["cash"] == pytest.approx(100.0)
    assert r["nc"] == pytest.approx(models.net_cash_ps(dilution.apply(c, CFG)[0], CFG))


def test_a_short_runway_is_flagged_and_holds_a_cheap_signal_at_blue():
    long_, short = (run({"ABRA": with_block(ABRA, "runway", cash=100.0, quarterly_burn=b, currency="CAD")}, ["ABRA"], CFG)["ABRA"]
                    for b in (10.0, 40.0))
    assert long_["runway_quarters"] == pytest.approx(10 - 35 / (365.25 / 4)) and not long_["runway_short"]
    assert short["runway_quarters"] == pytest.approx(2.5 - 35 / (365.25 / 4)) and short["runway_short"]
    assert any(f.startswith("cash runway 2.1 quarters") for f in short["flags"])
    if short["band"] == "BUY" and not short.get("stale"):
        assert short["signal"] == "blue" and "cash runway" in short["signal_caps"]
    assert "under 4, so a share sale is likely soon" in runway.step(short)
    assert "enough for now" in runway.step(long_)


def test_the_runway_cap_holds_a_buy_at_blue():
    r = {"band": "BUY", "stale": False, "runway_short": True, "cyclical": False}
    colour, caps = rules.signal(r, CFG)
    assert (colour, caps) == ("blue", ["cash runway"])


@pytest.mark.parametrize("block, value, problem", [
    ("dilution", {"as_of": "2026-09-30", "source": "x", "items": [{"kind": "rights", "count_m": 1}]}, "kind must be one of"),
    ("dilution", {"as_of": "2026-09-30", "source": "x", "items": [{"kind": "options", "count_m": 1}]}, "need a strike"),
    ("dilution", {"as_of": "2026-09-30", "source": "x", "items": [{"kind": "convertible", "count_m": 1, "strike": 2}]},
     "needs principal"),
    ("dilution", {"source": "x", "items": [{"kind": "units", "count_m": 1}]}, "dilution.as_of is required"),
    ("runway", {"as_of": "2026-09-30", "source": "x", "currency": "CAD", "cash": 10, "quarterly_burn": 0}, "above 0"),
    ("runway", {"as_of": "2026-09-30", "source": "x", "cash": 10, "quarterly_burn": 2}, "runway.currency is required"),
])
def test_the_blocks_must_be_complete(block, value, problem):
    c = copy.deepcopy(ABRA)
    c[block] = value
    with pytest.raises(ValidationError, match=problem):
        loader.validate_company(c)


def test_dilution_is_not_for_models_valued_without_a_share_count():
    c = dict(copy.deepcopy(COMPANIES["MSFT"]), dilution={"as_of": "2026-09-30", "source": "x",
                                                         "items": [{"kind": "units", "count_m": 1}]})
    with pytest.raises(ValidationError, match="dilution: is for models"):
        loader.validate_company(c)


def test_the_nav_curve_uses_the_diluted_count_too():
    c = with_block(ABRA, "dilution", items=[{"kind": "options", "count_m": 10.0, "strike": 5.0, "currency": "CAD"}])
    r = run({"ABRA": c}, ["ABRA"], CFG)["ABRA"]
    assert kinds.of("developer").curve_data(r, c, CFG) != kinds.of("developer").curve_data(run({"ABRA": ABRA}, ["ABRA"], CFG)["ABRA"], ABRA, CFG)
