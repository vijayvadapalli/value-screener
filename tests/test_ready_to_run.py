"""tools/ready_to_run.sh: launchd's job slots run only when the job is due, the Mac is fully awake and Yahoo answers."""
import datetime as dt
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "tools" / "ready_to_run.sh"
REACHABLE = f"file://{SCRIPT}"            # curl reads a local file: "Yahoo answers" without the network
UNREACHABLE = "http://127.0.0.1:9/"       # the discard port: nothing listens, the connection is refused


def ready(tmp_path, job="daily", wake="full", url=REACHABLE):
    env = dict(os.environ, VS_DONE_DIR=str(tmp_path), VS_WAKE=wake, VS_PROBE_URL=url)
    p = subprocess.run([str(SCRIPT), job], env=env, capture_output=True, text=True)
    return p.returncode, p.stdout


def test_a_due_job_on_an_awake_mac_with_yahoo_answering_runs(tmp_path):
    assert ready(tmp_path) == (0, "")


def test_a_job_already_done_today_or_this_week_is_skipped(tmp_path):
    (tmp_path / ".done-daily").write_text(dt.date.today().isoformat() + "\n")
    code, why = ready(tmp_path)
    assert code == 1 and "already ran" in why
    (tmp_path / ".done-daily").write_text("2020-01-01\n")      # an older day: due again
    assert ready(tmp_path)[0] == 0
    iso = dt.date.today().isocalendar()
    (tmp_path / ".done-weekly").write_text(f"{iso[0]}-W{iso[1]:02d}\n")
    assert ready(tmp_path, job="weekly")[0] == 1


def test_a_mac_not_fully_awake_or_no_answer_from_yahoo_skips_the_slot(tmp_path):
    code, why = ready(tmp_path, wake="dark")
    assert code == 1 and "not fully awake" in why
    code, why = ready(tmp_path, url=UNREACHABLE)
    assert code == 1 and "does not answer" in why
