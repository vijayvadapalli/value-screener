"""tools/decide.py: an entry in any list's decision log, with what the screener says at the time."""
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import decide  # noqa: E402

from valuescreen import buy_zone  # noqa: E402


def page(tmp_path, list_name, rows):
    pages = tmp_path / "pages"
    pages.mkdir(exist_ok=True)
    (pages / f"{list_name}.json").write_text(json.dumps({"companies": rows}))
    return pages


def test_the_entry_keeps_the_screeners_figures_and_what_would_change_your_mind(tmp_path, monkeypatch):
    row = {"ticker": "AEM", "price": 166.67, "price_ccy": "USD", "value": "$112.01–$138.32", "value_low": 112.01,
           "signal": "blue", "action": "Watch – above 15x"}
    monkeypatch.setattr(decide, "PAGES", page(tmp_path, "core", [row]))
    monkeypatch.setattr(buy_zone, "FOLDER", tmp_path / "decisions")
    assert decide.main(["AEM", "wait", "price already assumes 4,057 gold", "--revisit", "a close under 140",
                        "--date", "2026-12-30"]) == 0
    (entry,) = yaml.safe_load((tmp_path / "decisions" / "core.yaml").read_text())
    assert entry["price"] == 166.67 and entry["value"] == "$112.01–$138.32" and entry["signal"] == "blue"
    assert entry["revisit"] == "a close under 140" and "public" not in entry


def test_the_price_acted_at_replaces_the_last_close(tmp_path, monkeypatch):
    monkeypatch.setattr(decide, "PAGES", page(tmp_path, "core", [{"ticker": "AEM", "price": 166.67, "price_ccy": "USD",
                                                                   "value": "$112", "signal": "blue", "action": "Watch"}]))
    monkeypatch.setattr(buy_zone, "FOLDER", tmp_path / "decisions")
    decide.main(["AEM", "buy", "a third", "--price", "160", "--date", "2026-12-30"])
    (entry,) = buy_zone.load_decisions("core", tmp_path / "decisions")
    assert entry["price"] == 160 and entry["value"] == "$112"


def test_a_company_outside_core_goes_to_its_own_lists_log():
    assert decide.find_list("AEM") == "core"
    assert decide.find_list("NOT-A-TICKER") is None
    assert decide.snapshot("core", "AEM", Path("/nonexistent")) == {}
