"""The home page's "what changed": signal changes and zone alerts over the last week, names at or near their buy
levels, and results out or due – across every list, each company once."""
import datetime as dt

from valuescreen.site import changes, out, schema

TODAY = dt.date(2026, 12, 31)


def row(ticker, signal="blue", price=10.0, buy=None, caps=(), name=None):
    return {"ticker": ticker, "display_ticker": ticker, "name": name or ticker, "price": price, "price_ccy": "USD",
            "buy_level": buy, "signal": signal, "action": "Watch", "signal_caps": list(caps)}


def page(name, title, rows, company_pages=True):
    return {"list": name, "title": title, "company_pages": company_pages, "companies": rows}


RUNS = {
    "2026-12-20": {"AEM": {"signal": "green"}},                       # before the window
    "2026-12-23": {"AEM": {"signal": "blue"}, "PAAS": {"signal": "blue", "price": 30.0}},
    "2026-12-28": {"PAAS": {"signal": "blue"}},                       # AEM not run this day (another list's run)
    "2026-12-30": {"AEM": {"signal": "blue"}, "PAAS": {"signal": "red", "price": 32.69}},
}


def build(pages, runs=RUNS, alerts=(), reports=None):
    return changes.build(TODAY, pages, lambda name: runs, list(alerts), reports or {})


def test_each_company_against_its_own_previous_run():
    p = build([page("core", "Core", [row("AEM"), row("PAAS")])])
    assert [(e["date"], e["ticker"], e["before"], e["after"]) for e in p["events"]] == [("2026-12-30", "PAAS", "blue", "red")]
    # AEM went green → blue on the 23rd, outside the 7 days from the 24th


def test_an_alert_and_its_signal_change_are_one_event():
    alerts = ["2026-12-30 Core: PAAS: sell zone, $32.69 at or above $32.38",
              "2026-12-29 Core: YCA: buy – start, 535p at or below the buy level 575p",
              "2026-12-01 Core: AEM: left the buy zone, $150"]          # too old
    p = build([page("core", "Core", [row("AEM"), row("PAAS"), row("YCA")])], alerts=alerts)
    assert [(e["ticker"], e["kind"], e["text"][:9], e["tone"]) for e in p["events"]] == [
        ("PAAS", "signal", "sell zone", "red"), ("YCA", "zone", "buy – sta", "green")]


def test_a_company_in_two_lists_appears_once_linked_to_the_first():
    core = page("core", "Core", [row("PAAS", "green", 30, 32)])
    watch = page("watchlist", "Watchlist", [row("PAAS", "green", 30, 32), row("AG", "blue", 10.4, 10)])
    tech = page("tech", "Tech", [row("NVDA", "blue", 100, 120)], company_pages=False)
    p = build([watch, tech, core], runs={})
    assert [(n["ticker"], n["list_title"], n["link"], n["status"]) for n in p["near_buy"]] == [
        ("PAAS", "Core", "/core/PAAS", "green"), ("AG", "Watchlist", "/watchlist/AG", "near"),
        ("NVDA", "Tech", "/tech", "held")]


def test_near_buy_leaves_out_red_and_names_well_above_the_buy_level():
    assert changes.near_buy(row("A", "red", 9, 10)) is None
    assert changes.near_buy(row("A", "blue", 10.6, 10)) is None
    assert changes.near_buy(row("A", "blue", 10.4, 10)) == "near"
    assert changes.near_buy(row("A", "blue", 9, 10, caps=["cyclical"])) == "held"
    assert changes.near_buy(row("A", "blue", 9)) is None            # no buy level


def test_results_out_and_due():
    reports = {"MYRUF": (dt.date(2026, 12, 30), "Q3"), "AEM": (dt.date(2027, 1, 10), "Q3"),
               "PAAS": (dt.date(2027, 2, 20), "Q3")}
    p = build([page("core", "Core", [row("AEM"), row("PAAS"), row("MYRUF")])], runs={}, reports=reports)
    assert [(r["ticker"], r["overdue"]) for r in p["results"]] == [("MYRUF", True), ("AEM", False)]


def test_the_page_fits_its_schema():
    alerts = ["2026-12-30 Core: PAAS: sell zone, $32.69 at or above $32.38"]
    p = build([page("core", "Core", [row("PAAS", "blue", 9, 10, ["cash runway"])])], alerts=alerts,
              reports={"PAAS": (dt.date(2027, 1, 5), "Q3")})
    out.check(out.clean(p), schema.ChangesPage)
