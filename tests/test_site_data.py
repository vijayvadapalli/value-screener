"""The site's data (valuescreen/site/): rich text, the schema check, the TypeScript types, and every page type written
from real figures – the Nov 2026 fixtures, the model portfolio's test universe. No network calls."""
import datetime as dt
import importlib.util
import json
from pathlib import Path
from typing import List, Optional, TypedDict

import pytest

from valuescreen import buy_zone, loader
from valuescreen import model_portfolio as mp
from valuescreen.engine import run
from valuescreen.site.parts import ReportExtras
from valuescreen.site import lists, out, portfolios, schema, screens

HERE = Path(__file__).parent
ROOT = HERE.parent
CFG = loader.load_config(HERE / "fixtures" / "nov2026" / "config.yaml")
COS = loader.load_companies(HERE / "fixtures" / "nov2026" / "companies")
RES = run(COS, sorted(COS), CFG)

spec = importlib.util.spec_from_file_location("site_types", ROOT / "tools" / "site_types.py")
site_types = importlib.util.module_from_spec(spec)
spec.loader.exec_module(site_types)


# ------------------------------------------------------------------------------------------------- rich text
@pytest.mark.parametrize("raw, text", [
    ("At <b>$12.50</b> (4 Nov)", "At **$12.50** (4 Nov)"),
    ("one<br/>two<br>three", "one\ntwo\nthree"),
    ("<font color='#C8463D'>red</font> &amp; plain", "red & plain"),
    ("Tom &lt;3", "Tom <3"),
    (None, ""),
])
def test_rich_text_keeps_bold_and_breaks_only(raw, text):
    assert out.rich(raw) == text


# ------------------------------------------------------------------------------------------------- the schema check
class Inner(TypedDict):
    n: int


class Outer(TypedDict):
    name: str
    price: Optional[float]
    items: List[Inner]


def test_check_accepts_a_page_that_fits():
    out.check({"name": "x", "price": None, "items": [{"n": 1}]}, Outer)
    out.check({"name": "x", "price": 3, "items": []}, Outer)   # a whole number is a number


@pytest.mark.parametrize("bad, says", [
    ({"name": "x", "price": 1.0}, "missing ['items']"),
    ({"name": "x", "price": 1.0, "items": [], "extra": 1}, "extra ['extra']"),
    ({"name": "x", "price": "1", "items": []}, "page.price"),
    ({"name": "x", "price": 1.0, "items": [{"n": 1.5}]}, "page.items[0].n"),
    ({"name": "x", "price": True, "items": []}, "page.price"),
])
def test_check_names_the_field_that_does_not_fit(bad, says):
    with pytest.raises(out.SchemaError, match=says.replace("[", r"\[").replace("]", r"\]")):
        out.check(bad, Outer)


def test_clean_makes_dates_text_and_drops_nan():
    assert out.clean({"d": dt.date(2026, 11, 4), "x": float("nan"), "t": (1, 2), "f": 0.1234567891234}) == \
        {"d": "2026-11-04", "x": None, "t": [1, 2], "f": 0.123456789}


def test_typescript_types_are_up_to_date():
    current = site_types.TARGET.read_text(encoding="utf-8") if site_types.TARGET.exists() else ""
    assert current == site_types.render(), "run python tools/site_types.py"


# ------------------------------------------------------------------------------------------------- list report
def _extras(**kw):
    return ReportExtras(log_lines=["stored prices"], **kw)


def test_list_and_company_pages_from_the_fixtures(tmp_path, monkeypatch):
    monkeypatch.setattr(out, "PUBLIC", tmp_path)
    written = lists.write_list("core", RES, COS, CFG, [], _extras())
    page = json.loads((tmp_path / "lists" / "core.json").read_text())
    assert page["kind"] == "list" and len(page["companies"]) == len(RES)
    assert sum(page["counts"].values()) == len(RES)
    tickers = sorted(r["display_ticker"] for r in RES.values())
    assert [c["display_ticker"] for c in page["companies"]] == tickers
    for t in RES:
        company = json.loads((tmp_path / "lists" / "core" / f"{t}.json").read_text())
        assert company["ticker"] == t and company["headline"] and "<b>" not in company["headline"]
    assert len(written) == 1 + len(RES)   # no price charts in the fixtures


def test_company_pages_link_to_their_neighbours(tmp_path, monkeypatch):
    monkeypatch.setattr(out, "PUBLIC", tmp_path)
    lists.write_list("core", RES, COS, CFG, [], _extras())
    ordered = sorted(RES.values(), key=lambda r: r["display_ticker"])
    first = json.loads((tmp_path / "lists" / "core" / f"{ordered[0]['ticker']}.json").read_text())
    second = json.loads((tmp_path / "lists" / "core" / f"{ordered[1]['ticker']}.json").read_text())
    assert first["neighbours"] == {"previous": None, "next": ordered[1]["ticker"]}
    assert second["neighbours"]["previous"] == ordered[0]["ticker"]


def test_companies_that_left_the_list_are_removed(tmp_path, monkeypatch):
    monkeypatch.setattr(out, "PUBLIC", tmp_path)
    (tmp_path / "lists" / "core").mkdir(parents=True)
    (tmp_path / "lists" / "core" / "GONE.json").write_text("{}")
    lists.write_list("core", RES, COS, CFG, [], _extras())
    assert not (tmp_path / "lists" / "core" / "GONE.json").exists()


# ------------------------------------------------------------------------------------------------- company files for other projects
def test_company_files_for_another_project(tmp_path, monkeypatch):
    """`valuescreen run --pages <name> --out <folder>` (portfolio-manager): one file per company with its chart, and
    the file that draws them – nothing in the site's own data."""
    monkeypatch.setattr(out, "PUBLIC", tmp_path / "site")
    written = lists.write_embedded(RES, COS, CFG, [], _extras(), None, tmp_path / "pm", "companies")
    assert len(written) == len(RES) + 1 and not (tmp_path / "site").exists()
    assert (tmp_path / "pm" / "assets" / "vs-company.js").read_bytes() == lists.EMBED_FILE.read_bytes()
    for t in RES:
        f = json.loads((tmp_path / "pm" / "companies" / f"{t}.json").read_text())
        out.check(f, schema.EmbeddedCompany)
        assert f["kind"] == "embedded-company" and f["page"]["ticker"] == t
        assert f["page"]["chart"] is None and f["page"]["neighbours"] == {"previous": None, "next": None}


def test_the_company_page_file_is_built_from_the_current_sources():
    """vs-company.js is committed (so Python runs need no Node). Its build lists the web/src files it used and their
    hash; a component changed without `npm run build:embed` in web/ fails here."""
    import hashlib  # noqa: PLC0415
    built = json.loads((lists.EMBED_FILE.parent / "vs-company.sources.json").read_text())
    web = Path(lists.__file__).resolve().parents[2] / "web"
    h = hashlib.sha256()
    for f in built["files"]:
        h.update((f + "\n").encode())
        h.update((web / f).read_bytes())
    assert h.hexdigest() == built["sha256"], "run `npm run build:embed` in web/"
    assert lists.EMBED_FILE.read_text().startswith("var ValueScreener=")


def test_public_buy_zone_shows_only_public_decisions():
    rows = [{"ticker": "AAA", "display_ticker": "AAA", "name": "A", "signal": "green", "price": 10.0, "currency": "USD",
             "support": 9.8, "support_source": "auto", "distance": 0.02, "rsi": 25.0, "met": 3, "missing": [],
             "conditions": {"value": True, "support": True, "rsi": True}}]
    decisions = [{"date": dt.date(2026, 11, 20), "ticker": "AAA", "decision": "bought", "note": "secret", "price": 10.0, "public": False},
                 {"date": dt.date(2026, 11, 18), "ticker": "AAA", "decision": "watch", "note": "", "price": None, "public": True}]
    public = lists.buy_zone(rows, decisions, {"buy_zone": buy_zone.DEFAULTS})
    assert [d["decision"] for d in public["decisions"]] == ["watch"]
    assert "secret" not in json.dumps(out.clean(public))
    private = lists.buy_zone(rows, decisions, {"buy_zone": buy_zone.DEFAULTS}, private=True)
    assert len(private["decisions"]) == 2


def test_private_pages_go_to_the_private_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(out, "PRIVATE", tmp_path / "private")
    monkeypatch.setattr(out, "PUBLIC", tmp_path / "public")
    path = out.write({"name": "x", "price": None, "items": []}, "secret.json", Outer, private=True)
    assert path == tmp_path / "private" / "secret.json" and not (tmp_path / "public").exists()


def test_private_folder_is_ignored_by_git():
    assert "web/data-private/" in (ROOT / ".gitignore").read_text()


# ------------------------------------------------------------------------------------------------- other pages
def test_model_portfolio_page(tmp_path, monkeypatch):
    from test_model_portfolio import universe
    monkeypatch.setattr(out, "PUBLIC", tmp_path)
    result = mp.build(universe(), "balanced")
    portfolios.write_portfolio(result, {"vol": 0.2, "max_fall": -0.15, "return_1y": 0.1, "covered": 1.0},
                               dt.date(2026, 11, 20), ["a note"])
    page = json.loads((tmp_path / "model" / "balanced.json").read_text())
    assert abs(sum(h["weight"] for h in page["holdings"]) - 1) < 1e-6
    assert {s["key"] for s in page["sleeves"]} >= {"us", "defensive"}


def test_source_page_links_list_holdings_to_their_company():
    assert portfolios._source_page({"source": "core list", "anchor": "FNV"}) == "core/FNV"
    assert portfolios._source_page({"source": "US screen", "anchor": "AAPL"}) == "us-screen"
    assert portfolios._source_page({"source": "elsewhere"}) is None


def test_miners_screen_page(tmp_path, monkeypatch):
    monkeypatch.setattr(out, "PUBLIC", tmp_path)
    row = {"ticker": "ABC", "name": "Abc Mining", "yahoo": "ABC.TO", "signal": "green", "action": "Cheap", "mos": 0.3,
           "metals": ["gold"], "etfs": ["GDX"], "stage": "producer", "period": "TTM", "price": 5.0, "price_date": "2026-11-20",
           "currency": "CAD", "market_value_usd": 1.2, "v12": 7.0, "v15": 8.5, "fcf_yield": 0.06, "grade": "B", "flags": []}
    screens.write_miners([row], "Miners", dt.date(2026, 11, 20), ["GDX", "core list"], {"ABC"}, ["XYZ"])
    page = json.loads((tmp_path / "miners-screen.json").read_text())
    assert page["etfs"] == ["GDX"] and page["rows"][0]["in_files"] and page["shortlist"] == ["ABC"]


def test_every_page_type_has_a_kind():
    for t in schema.PAGES:
        assert "kind" in t.__annotations__ and "schema" in t.__annotations__, t.__name__


# ------------------------------------------------------------------------------------------------- model charts as data
@pytest.mark.parametrize("t", sorted(RES))
def test_each_models_chart_data_fits_the_schema(t):
    """curve_data() and extra_data() give a chart with a title and something to draw, in the schema's shape."""
    from valuescreen import kinds  # noqa: PLC0415
    r, c = RES[t], COS[t]
    kind = kinds.of(r["model"])
    for data in (kind.curve_data(r, c, CFG), kind.extra_data(r)):
        if data:
            out.check(out.clean(data), schema.Curve)
            assert data["title"] and (data["series"] or data["bars"])


def test_the_models_with_charts_are_all_covered():
    with_curve = {RES[t]["model"] for t in RES if kinds_of(t).curve_data(RES[t], COS[t], CFG)}
    assert {"producer", "developer", "growth"} <= with_curve


def kinds_of(t):
    from valuescreen import kinds  # noqa: PLC0415
    return kinds.of(RES[t]["model"])
