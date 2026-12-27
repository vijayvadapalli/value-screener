"""Reserve life: proven + probable reserves ÷ yearly production; below 10 years the producer multiples are cut to what
the remaining years of earnings are worth (models.reserve_life, life_factor, cut_multiples)."""
import copy
import datetime as dt
from pathlib import Path

import pytest

from valuescreen import kinds, loader, models
from valuescreen.engine import run
from valuescreen.settings import ValidationError

FIXTURE = Path(__file__).parent / "fixtures" / "nov2026"
CFG = loader.load_config(FIXTURE / "config.yaml")
AEM = loader.load_companies(FIXTURE / "companies")["AEM"]   # gold: 0.825 Moz sold a quarter → 3.3 Moz a year


def with_reserves(c, **reserves):
    c = copy.deepcopy(c)
    c["reserves"] = {"as_of": dt.date(2026, 11, 4), "source": "test", **reserves}
    return c


def test_life_is_reserves_over_yearly_production_less_the_time_since():
    cfg = dict(CFG, as_of=dt.date(2026, 11, 4))
    assert models.reserve_life(with_reserves(AEM, units=33.0), cfg) == pytest.approx(33.0 / (0.825084 * 4))
    a_year_on = dict(cfg, as_of=dt.date(2027, 11, 4))
    assert models.reserve_life(with_reserves(AEM, units=33.0), a_year_on) == pytest.approx(33.0 / 3.300336 - 1, abs=0.01)
    assert models.reserve_life(with_reserves(AEM, life_years=6), cfg) == 6     # the company's own figure wins
    assert models.reserve_life(with_reserves(AEM, units=1.0, yearly_production=0.5), cfg) == 2
    no_metals = {k: v for k, v in AEM.items() if k != "metals"}           # uranium, oil: no metals block
    assert models.reserve_life(with_reserves(no_metals, units=1.0, yearly_production=0.5), cfg) == 2
    assert models.reserve_life(AEM, cfg) is None
    assert models.reserve_life(with_reserves(AEM, life_years=1), dict(cfg, as_of=dt.date(2030, 1, 1))) == 0


def test_reserves_per_metal_give_the_life_of_the_whole_output_by_value():
    c = copy.deepcopy(AEM)
    c["metals"] = [dict(c["metals"][0], units=1.0, realised=2000), dict(c["metals"][0], metal="silver", units=10.0, realised=20)]
    c["reserves"] = {"as_of": dt.date(2026, 11, 4), "source": "test", "units": {"gold": 40.0, "silver": 400.0}}
    cfg = dict(CFG, as_of=dt.date(2026, 11, 4))
    # a year sells 4 oz gold (8,000) and 40 oz silver (800); reserves are 80,000 + 8,000 → 10 years
    assert models.reserve_life(c, cfg) == pytest.approx(10.0)
    # at spot gold 3,000 / silver 30: (120,000 + 12,000) ÷ (12,000 + 1,200) → still 10 years
    assert models.reserve_life(c, cfg, {"gold": 3000, "silver": 30}) == pytest.approx(10.0)
    c["reserves"]["units"] = {"gold": 40.0, "silver": 0}     # no silver left: (80,000) ÷ (8,800)
    assert models.reserve_life(c, cfg) == pytest.approx(80000 / 8800)
    c["reserves"]["units"] = {"gold": 40.0}                  # silver left out counts as none left, too
    assert models.reserve_life(c, cfg) == pytest.approx(80000 / 8800)
    loader.check_reserves(c)
    c["reserves"]["units"] = {"copper": 5.0}
    with pytest.raises(ValidationError, match="copper, which metals: does not list"):
        loader.check_reserves(c)


def test_the_multiples_are_cut_below_ten_years_only():
    assert models.cut_multiples((12, 15, 25), 10, {}) == (12, 15, 25)
    assert models.cut_multiples((12, 15, 25), None, {}) == (12, 15, 25)
    assert models.cut_multiples((12, 15, 25), 5, {}) == (7.2, 8.7, 13.7)
    assert models.cut_multiples((12, 15, 25), 0, {}) == (0, 0, 0)
    assert models.cut_multiples((12, 15, 25), 5, {"reserve_life": {"full_years": 5}}) == (12, 15, 25)
    assert models.life_factor(12, 9.99, 10) < 1 and models.life_factor(12, 9.99, 10) > 0.99   # no cliff at 10 years


def test_a_short_life_lowers_the_value_and_says_why():
    cfg = dict(CFG, as_of=dt.date(2026, 11, 4))
    long_life, short = (run({"AEM": c}, ["AEM"], cfg)["AEM"]
                        for c in (with_reserves(AEM, life_years=20), with_reserves(AEM, life_years=5)))
    assert long_life["mult_lo"] == 12 and long_life["full_multiples"] is None
    assert (short["mult_lo"], short["mult_hi"], short["sell_multiple"]) == (7.2, 8.7, 13.7)
    assert short["v_low"] == pytest.approx(short["oe"] * 7.2 + short["nc"]) and short["v_low"] < long_life["v_low"]
    kind = kinds.of("producer")
    assert "long enough for the full multiples" in kind.reserve_life_step(long_life)
    assert "12x / 15x / 25x → <b>7.2x / 8.7x / 13.7x</b>" in kind.reserve_life_step(short)
    labels = [label for label, _, _ in kind.figures(short)]
    assert any(label.startswith("Reserve life") for label in labels) and "Multiples after the reserve-life cut" in labels


def test_a_company_can_set_its_own_line_for_the_full_multiples():
    cfg = dict(CFG, as_of=dt.date(2026, 11, 4))
    usual, own = (run({"AEM": c}, ["AEM"], cfg)["AEM"]
                  for c in (with_reserves(AEM, life_years=8), with_reserves(AEM, life_years=8, full_years=7)))
    assert usual["full_multiples"] == (12, 15, 25) and usual["full_years"] == 10 and not usual["full_years_own"]
    assert own["full_multiples"] is None and own["mult_lo"] == 12 and own["full_years"] == 7
    step = kinds.of("producer").reserve_life_step(own)
    assert "7 years or more – this company's own line" in step
    short = run({"AEM": with_reserves(AEM, life_years=5, full_years=7)}, ["AEM"], cfg)["AEM"]
    assert 7.2 < short["mult_lo"] < 12                       # cut against 7 years, so less than against 10
    assert "under 7 years – this company's own line" in kinds.of("producer").reserve_life_step(short)


@pytest.mark.parametrize("reserves, problem", [
    ({"as_of": "2025-12-31", "units": 10}, "reserves.source is required"),
    ({"source": "x", "units": 10}, "reserves.as_of is required"),
    ({"as_of": "2025-12-31", "source": "x"}, r"units \(P&P reserves, > 0\) or life_years"),
    ({"as_of": "2025-12-31", "source": "x", "units": 10, "metal": "copper"}, "needs yearly_production"),
    ({"as_of": "2025-12-31", "source": "x", "life_years": 5, "full_years": 0}, "full_years must be a number above 0"),
])
def test_a_reserves_block_must_be_complete(reserves, problem):
    c = copy.deepcopy(AEM)
    c["reserves"] = reserves
    with pytest.raises(ValidationError, match=problem):
        loader.check_reserves(c)


def test_reserves_are_for_producers_only():
    c = dict(copy.deepcopy(AEM), model="developer", reserves={"as_of": "2025-12-31", "source": "x", "life_years": 5})
    with pytest.raises(ValidationError, match="for producers"):
        loader.check_reserves(c)
