"""A physical holder with several metals (a gold and silver trust) is valued on all of them; one metal is unchanged."""
import datetime as dt

import pytest

from valuescreen import loader, models, price_cases
from valuescreen.kinds import of


def _trust(holdings, **extra):
    return {"ticker": "TST", "name": "Test trust", "model": "physical", "currency": "USD",
            "period": {"label": "NAV", "end": dt.date(2026, 11, 13), "per_year": 4}, "units_m": 100.0,
            "other_net_assets": 10.0, "holdings": holdings,
            "price": {"value": 20.0, "currency": "USD", "date": dt.date(2026, 12, 1)}, "sources": ["test"], **extra}


def test_two_metals_are_both_valued():
    cfg = loader.load_config()
    spot = {"gold": 4000.0, "silver": 50.0}
    c = _trust([{"metal": "gold", "units": 0.25}, {"metal": "silver", "units": 20.0}])
    r = models.value_company(c, cfg, spot)
    assert r["nav"] == pytest.approx((0.25 * 4000 + 20 * 50 + 10) / 100)            # 20.10 a unit
    assert r["primary_metal"] == "gold" and r["metal_mix"]["silver"] == pytest.approx(0.5)
    # the gold price at which NAV equals the price, silver held at spot
    assert r["implied_metal_hi"] == pytest.approx((20.0 * 100 - 10 - 20 * 50) / 0.25)
    assert of("physical").check(c) is None
    assert price_cases.metals_for(c, r, cfg) == ["gold"]


def test_one_metal_is_unchanged():
    cfg = loader.load_config()
    one = _trust({"metal": "silver", "units": 20.0})
    as_list = _trust([{"metal": "silver", "units": 20.0}])
    a, b = models.value_company(one, cfg, {"silver": 50.0}), models.value_company(as_list, cfg, {"silver": 50.0})
    assert a["nav"] == b["nav"] == pytest.approx((20 * 50 + 10) / 100) and a["implied_metal_hi"] == b["implied_metal_hi"]


def test_nav_ref_needs_a_price_per_metal():
    c = _trust([{"metal": "gold", "units": 0.25}, {"metal": "silver", "units": 20.0}], nav_ref={"value": 20.0, "spot": 4000})
    assert "price for each metal" in of("physical").check(c)
    c["nav_ref"]["spot"] = {"gold": 4000.0, "silver": 50.0}
    r = models.value_company(c, loader.load_config(), {"gold": 4400.0, "silver": 50.0})   # gold +10%
    assert r["nav"] == pytest.approx(20.0 * (0.25 * 4400 + 20 * 50 + 10) / (0.25 * 4000 + 20 * 50 + 10))
