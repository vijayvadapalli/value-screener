"""The US screen's SEC bulk file: downloaded only when the figures are due, deleted once loaded. No network calls."""
import importlib.util
import json
import zipfile
from pathlib import Path

from valuescreen import factsdb

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("screen_us", ROOT / "tools" / "screen_us.py")
su = importlib.util.module_from_spec(spec)
spec.loader.exec_module(su)

DAY = 86400
NOW = 1_800_000_000


def _con(tmp_path, **meta):
    con = factsdb.connect(tmp_path / "facts.sqlite")
    for k, v in meta.items():
        factsdb.set_meta(con, k, v)
    return con


def test_facts_due_when_never_loaded_old_refreshed_or_new_tags(tmp_path):
    tags = su._tag_set(su.wanted_tags())
    assert su.facts_due(_con(tmp_path / "a"), False, NOW)
    assert not su.facts_due(_con(tmp_path / "b", facts_downloaded=NOW - 2 * DAY, facts_tags=tags), False, NOW)
    assert su.facts_due(_con(tmp_path / "c", facts_downloaded=NOW - 8 * DAY, facts_tags=tags), False, NOW)
    assert su.facts_due(_con(tmp_path / "d", facts_downloaded=NOW - 2 * DAY, facts_tags=tags), True, NOW)
    assert su.facts_due(_con(tmp_path / "e", facts_downloaded=NOW - 2 * DAY, facts_tags="1"), False, NOW)


def test_older_databases_use_the_file_date_they_recorded(tmp_path):
    tags = su._tag_set(su.wanted_tags())
    assert not su.facts_due(_con(tmp_path, facts_from=NOW - 3 * DAY, facts_tags=tags), False, NOW)


def test_load_uses_a_fresh_leftover_file_then_deletes_it(tmp_path, monkeypatch):
    bulk = tmp_path / "companyfacts.zip"
    facts = {"facts": {"us-gaap": {"NetIncomeLoss": {"units": {"USD": [
        {"start": "2025-01-01", "end": "2025-12-31", "val": 5, "form": "10-K", "fy": 2025, "fp": "FY",
         "filed": "2026-02-01", "accn": "x"}]}}}}}
    with zipfile.ZipFile(bulk, "w") as z:
        z.writestr("CIK0000000042.json", json.dumps(facts))
    monkeypatch.setattr(su, "BULK", bulk)
    monkeypatch.setattr(su.sec, "_open", lambda url: (_ for _ in ()).throw(AssertionError("no download expected")))
    con = _con(tmp_path)
    assert su.load_facts(con, [{"cik": 42, "foreign": False}], refresh=False) == 1
    assert not bulk.exists()
    assert not su.facts_due(con, False)
    assert su.load_facts(con, [{"cik": 42, "foreign": False}], refresh=False) == 0


# ------------------------------------------------------------------------------------------------- locks
def test_a_write_waits_for_another_programs_write_to_finish(tmp_path):
    import subprocess
    import sys
    path = tmp_path / "facts.sqlite"
    factsdb.connect(path).close()
    hold = ("import sqlite3, sys, time; con = sqlite3.connect(sys.argv[1]); con.execute('BEGIN IMMEDIATE'); "
            "con.execute(\"INSERT OR REPLACE INTO meta VALUES ('k', 'theirs')\"); print('writing', flush=True); "
            "time.sleep(1); con.commit()")
    other = subprocess.Popen([sys.executable, "-c", hold, str(path)], stdout=subprocess.PIPE, text=True)
    assert other.stdout.readline().strip() == "writing"   # the other program holds the write lock now
    con = factsdb.connect(path, wait=10)
    factsdb.set_meta(con, "k", "ours")        # waits for its commit instead of "database is locked"
    con.commit()
    assert other.wait(10) == 0
    assert factsdb.get_meta(con, "k") == "ours"


def test_run_by_hand_the_screen_runs_again_under_the_jobs_lock(monkeypatch):
    calls = []
    monkeypatch.delenv("VS_RUN_LOCK_HELD", raising=False)
    su.take_run_lock(["tools/screen_us.py", "--refresh"], execv=lambda prog, args: calls.append(args))
    [args] = calls
    assert args[1].endswith("tools/one_at_a_time.sh") and args[2] == "us-screen"
    assert args[-2:] == ["tools/screen_us.py", "--refresh"]


def test_inside_a_job_the_screen_just_runs(monkeypatch):
    calls = []
    monkeypatch.setenv("VS_RUN_LOCK_HELD", "1")
    su.take_run_lock(["tools/screen_us.py"], execv=lambda prog, args: calls.append(args))
    assert calls == []
