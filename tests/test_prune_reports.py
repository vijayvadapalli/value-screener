"""The job logs keep their last few runs, cut in place so the running job's output still lands in the file."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import prune_reports  # noqa: E402


def log_of(runs):
    lines = []
    for i in range(1, runs + 1):
        lines += [f"=== 2026-12-{i:02d} 09:30:00 daily\n", f"run {i}\n",
                  f"=== 2026-12-{i:02d} 09:31:00 daily finished (exit 0)\n",
                  f"2026-12-{i:02d} 10:30:00 daily already done today\n"]
    return "".join(lines)


def test_keeps_the_last_runs(tmp_path):
    log = tmp_path / "daily.log"
    log.write_text("=== Wed Dec 23 15:56:01 GMT 2026\nold format run\n" + log_of(5))
    assert prune_reports.trim_log(log, 3) == 2 + 4 * 2
    text = log.read_text()
    assert text.startswith("=== 2026-12-03 09:30:00 daily\n")
    assert "run 5" in text and "run 2" not in text and "old format" not in text


def test_a_short_log_is_left_alone(tmp_path):
    log = tmp_path / "weekly.log"
    log.write_text(log_of(2))
    assert prune_reports.trim_log(log, 30) == 0
    assert log.read_text() == log_of(2)


def test_dry_run_changes_nothing(tmp_path):
    log = tmp_path / "daily.log"
    log.write_text(log_of(4))
    assert prune_reports.trim_logs(1, dry_run=True, logs=tmp_path) == {log: 12}
    assert log.read_text() == log_of(4)


def test_the_running_job_still_writes_to_the_trimmed_file(tmp_path):
    log = tmp_path / "daily.log"
    log.write_text(log_of(4))
    inode = log.stat().st_ino
    with open(log, "a") as job:  # launchd holds the log open for appending, as here
        prune_reports.trim_log(log, 1)
        job.write("=== later line\n")
    assert log.stat().st_ino == inode
    assert log.read_text().endswith("already done today\n=== later line\n")
    assert log.read_text().startswith("=== 2026-12-04 09:30:00 daily\n")
