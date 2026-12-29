"""tools/draft_results.py: a company-file update drafted from the SEC's company facts, applied only when nothing needs
a hand."""
import datetime as dt
import importlib.util
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("draft_results", ROOT / "tools" / "draft_results.py")
dr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dr)

FILED = "2026-11-20"


def fact(val, end, start=None, fy=2027, fp="Q3", filed=FILED, form="10-Q"):
    f = {"val": val, "end": end, "filed": filed, "fy": fy, "fp": fp, "form": form, "accn": "0000000000-26-000001"}
    if start:
        f["start"] = start
    return f


def facts(eps=True, debt=True):
    g = {
        "NetIncomeLoss": {"units": {"USD": [fact(900e6, "2026-07-31", "2026-05-01", fp="Q2", filed="2026-08-20"),
                                            fact(1_000e6, "2026-10-31", "2026-08-01")]}},
        "WeightedAverageNumberOfDilutedSharesOutstanding": {"units": {"shares": [fact(500e6, "2026-10-31", "2026-08-01")]}},
        "CashAndCashEquivalentsAtCarryingValue": {"units": {"USD": [fact(1_900e6, "2026-07-31"), fact(2_000e6, "2026-10-31")]}},
        "ShortTermInvestments": {"units": {"USD": [fact(500e6, "2026-07-31"), fact(500e6, "2026-10-31")]}},
    }
    if eps:
        g["EarningsPerShareDiluted"] = {"units": {"USD/shares": [fact(2.0, "2026-10-31", "2026-08-01"),
                                                                 fact(5.5, "2026-10-31", "2026-02-01")]}}
    if debt:
        g["LongTermDebtNoncurrent"] = {"units": {"USD": [fact(2_950e6, "2026-07-31"), fact(3_000e6, "2026-10-31")]}}
        g["LongTermDebtCurrent"] = {"units": {"USD": [fact(250e6, "2026-07-31"), fact(250e6, "2026-10-31")]}}
        g["DebtInstrumentCarryingAmount"] = {"units": {"USD": [fact(10e6, "2026-10-31")]}}   # one bond: not the total
    return {"facts": {"us-gaap": g}}


def drafted(c, f=None):
    f = f or facts()
    return dr.draft(c, dr.quarter(f), dr.quarter(f, dt.date.fromisoformat(c["period"]["end"])))


def company(**over):
    c = {"ticker": "XYZ", "period": {"label": "Q2-FY27", "end": "2026-07-31", "per_year": 4, "next_report": "2026-11-25"},
         "earnings": {"net_income": 900.0}, "shares_m": 505.0, "balance": {"cash": 2400.0, "debt": 3200.0},
         "sources": ["Q2 release"]}
    c.update(over)
    return c


def test_the_latest_quarter_in_millions():
    q = dr.quarter(facts())
    assert q["end"] == dt.date(2026, 10, 31)
    assert (q["net_income"], q["eps"], q["shares"], q["cash"], q["debt"]) == (1000.0, 2.0, 500.0, 2500.0, 3250.0)
    assert not q["eps_derived"] and q["filed"] == FILED and dr.label(q) == "Q3-FY27 (Oct)"


def test_a_plain_file_drafts_and_applies(tmp_path, monkeypatch):
    d = drafted(company())
    assert d["proposed"]["earnings"] == {"net_income": 1000.0}
    assert d["proposed"]["balance"] == {"cash": 2500.0, "debt": 3250.0}
    assert all(x.startswith(("period label", "note:")) for x in d["check"])
    path = tmp_path / "xyz.yaml"
    path.write_text(yaml.safe_dump(company()))
    monkeypatch.setattr(dr, "ROOT", tmp_path)
    assert "applied" in dr.apply(path, d)[0]
    c = yaml.safe_load(path.read_text())
    assert c["period"]["end"] == "2026-10-31" and "next_report" not in c["period"]
    assert c["shares_m"] == 500.0 and c["earnings"]["net_income"] == 1000.0
    assert c["sources"][0].startswith("SEC 10-Q filed 2026-11-20") and c["sources"][1] == "Q2 release"


def test_an_eps_file_takes_the_quarters_diluted_eps():
    d = dr.draft(company(earnings={"eps_per_period": 1.8}), dr.quarter(facts()))
    assert d["proposed"]["earnings"] == {"eps_per_period": 2.0}
    assert any(x.startswith("note: this is GAAP") for x in d["check"])


@pytest.mark.parametrize("c, needs", [
    (company(earnings={"net_income": 900.0, "adjustments": 50.0}), "hand-made earnings parts"),
    (company(shares_m=300.0), "shares 500.0 is +67%"),
    (company(metals=[{"metal": "gold"}]), "`metals:` block"),
])
def test_a_draft_that_needs_a_hand_is_not_applied(tmp_path, c, needs):
    d = drafted(c)
    assert any(needs in x for x in d["check"])
    path = tmp_path / "xyz.yaml"
    path.write_text(yaml.safe_dump(c))
    before = path.read_text()
    assert "not applied" in dr.apply(path, d)[0]
    assert path.read_text() == before


def test_missing_eps_and_debt_are_flagged():
    q = dr.quarter(facts(eps=False, debt=False))
    assert q["eps"] is None and q["debt"] is None
    d = dr.draft(company(earnings={"eps_per_period": 1.8}), q)
    assert any("diluted EPS for the quarter is not in the SEC facts" in x for x in d["check"])
    assert any("debt is not in the SEC facts" in x for x in d["check"])


def test_cash_and_debt_are_counted_the_way_the_files_last_quarter_was():
    d = drafted(company(balance={"cash": 1900.0, "debt": 2950.0}))   # cash alone, the long-term part alone
    assert d["proposed"]["balance"] == {"cash": 2000.0, "debt": 3000.0}
    assert "note: cash counted as cash and equivalents, as the file's last quarter is" in d["check"]
    assert all(x.startswith(("period label", "note:")) for x in d["check"])


def test_a_file_that_counts_another_way_is_not_applied():
    d = drafted(company(earnings={"net_income": 700.0}, balance={"cash": 9999.0, "debt": 3200.0}))
    blocking = [x for x in d["check"] if x.startswith("basis:")]
    assert len(blocking) == 2 and "net income" in blocking[1] and "cash" in blocking[0]
    f = facts()
    del f["facts"]["us-gaap"]["NetIncomeLoss"]["units"]["USD"][0]          # the file's quarter is not filed
    assert any("cannot check" in x for x in drafted(company(), f)["check"])
