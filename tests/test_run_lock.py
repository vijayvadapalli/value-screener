"""tools/one_at_a_time.sh: the run lock that keeps the daily and weekly jobs from running at the same time."""
import os
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "tools" / "one_at_a_time.sh"


def lock_env(tmp_path, **extra):
    env = {k: v for k, v in os.environ.items() if k != "VS_RUN_LOCK_HELD"}
    env.update(VS_LOCK=str(tmp_path / "run.lock"), VS_LOCK_POLL="0.1", **extra)
    return env


def locked(tmp_path, label, command, **extra):
    return subprocess.Popen([str(SCRIPT), label, "/bin/sh", "-c", command], env=lock_env(tmp_path, **extra),
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


def dead_pid():
    p = subprocess.Popen(["/usr/bin/true"])
    p.wait()
    return p.pid


def test_a_second_run_waits_for_the_first(tmp_path):
    log = tmp_path / "order.txt"
    first = locked(tmp_path, "daily", f"echo daily-start >> {log}; sleep 1; echo daily-end >> {log}")
    time.sleep(0.3)
    second = locked(tmp_path, "weekly", f"echo weekly-start >> {log}; echo weekly-end >> {log}")
    assert first.wait(10) == 0 and second.wait(10) == 0
    assert log.read_text().split() == ["daily-start", "daily-end", "weekly-start", "weekly-end"]
    assert "waiting for the daily run to finish" in second.stdout.read()
    assert not (tmp_path / "run.lock").exists()


def test_the_commands_exit_status_is_kept_and_the_lock_released(tmp_path):
    run = locked(tmp_path, "daily", "exit 3")
    assert run.wait(10) == 3
    assert not (tmp_path / "run.lock").exists()


def test_a_lock_left_by_a_run_that_died_is_taken_over(tmp_path):
    lock = tmp_path / "run.lock"
    lock.mkdir()
    (lock / "pid").write_text(f"{dead_pid()}\n")
    (lock / "label").write_text("weekly\n")
    run = locked(tmp_path, "daily", f"echo ran > {tmp_path / 'ran.txt'}")
    assert run.wait(10) == 0
    assert (tmp_path / "ran.txt").exists()
    assert "taking over the lock of the weekly run" in run.stdout.read()


def test_it_gives_up_without_running_when_the_lock_stays_held(tmp_path):
    lock = tmp_path / "run.lock"
    lock.mkdir()
    (lock / "pid").write_text(f"{os.getpid()}\n")   # this test's own process: alive for as long as the run waits
    (lock / "label").write_text("weekly\n")
    run = locked(tmp_path, "daily", f"echo ran > {tmp_path / 'ran.txt'}", VS_LOCK_WAIT="1")
    assert run.wait(10) == 75
    assert not (tmp_path / "ran.txt").exists()
    assert "still holds the lock" in run.stdout.read()
    assert lock.exists()   # the other run's lock is left alone


def test_inside_a_locked_run_a_command_just_runs(tmp_path):
    lock = tmp_path / "run.lock"
    lock.mkdir()
    (lock / "pid").write_text(f"{os.getpid()}\n")
    run = locked(tmp_path, "daily", f"echo ran > {tmp_path / 'ran.txt'}", VS_RUN_LOCK_HELD="1", VS_LOCK_WAIT="1")
    assert run.wait(10) == 0
    assert (tmp_path / "ran.txt").exists()
