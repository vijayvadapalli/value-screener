"""Metal re-pricing extras: a contract book's pass_through (models._metal_terms) and the hand-entered metal prices that
a run flags when old (prices.manual_spot, follow_uranium_series)."""
import copy
import datetime as dt
from pathlib import Path

import pytest

from valuescreen import loader, models, prices
from valuescreen.settings import ValidationError

FIXTURE = Path(__file__).parent / "fixtures" / "nov2026"
CFG = loader.load_config(FIXTURE / "config.yaml")
AEM = loader.load_companies(FIXTURE / "companies")["AEM"]


def sensitivity(c):
    return {m: sens for m, sens, _, _ in models._metal_terms(c, CFG, CFG["spot"])}


def test_pass_through_scales_how_far_a_spot_move_reaches_earnings():
    c = copy.deepcopy(AEM)
    full = sensitivity(c)["gold"]
    c["metals"][0]["pass_through"] = 0.6
    assert sensitivity(c)["gold"] == pytest.approx(full * 0.6)


@pytest.mark.parametrize("bad", [0, -0.1, 1.2])
def test_pass_through_must_be_a_share(bad):
    c = copy.deepcopy(AEM)
    c["metals"][0]["pass_through"] = bad
    with pytest.raises(ValidationError, match="pass_through"):
        loader.validate_company(c)


def manual_cfg(**manual):
    return {"spot": {"gold": 4000, "uranium": 80.0, "zinc": 1.5}, "spot_manual": manual, "manual_spot_max_days": 30}


def test_hand_entered_prices_are_listed_with_their_age_and_live_ones_left_out():
    cfg = manual_cfg(uranium={"as_of": "2026-11-30", "source": "Cameco"}, zinc={"as_of": dt.date(2026, 12, 24)})
    rows = {r["metal"]: r for r in prices.manual_spot(cfg, dt.date(2027, 1, 5))}
    assert set(rows) == {"uranium", "zinc"}                 # gold comes from Yahoo
    assert rows["uranium"]["age"] == 36 and rows["uranium"]["stale"] and rows["uranium"]["source"] == "Cameco"
    assert rows["zinc"]["age"] == 12 and not rows["zinc"]["stale"]


def test_a_hand_entered_price_with_no_date_counts_as_old():
    rows = prices.manual_spot(manual_cfg(), dt.date(2027, 1, 5))
    assert all(r["stale"] and r["age"] is None for r in rows)


def test_uranium_follows_a_newer_month_end_and_keeps_a_newer_hand_entry():
    cfg = manual_cfg(uranium={"as_of": "2026-10-31", "source": "hand"})
    assert prices.follow_uranium_series(cfg, [("2026-10-01", 82.0), ("2026-11-01", 89.78)])
    assert cfg["spot"]["uranium"] == 89.78 and cfg["spot_manual"]["uranium"]["as_of"] == dt.date(2026, 11, 30)

    cfg = manual_cfg(uranium={"as_of": "2026-12-10", "source": "hand"})
    assert not prices.follow_uranium_series(cfg, [("2026-11-01", 89.78)])
    assert cfg["spot"]["uranium"] == 80.0
