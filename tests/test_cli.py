import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "phase1_diagnostics.py"


def run(env_extra, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("IBKR_")}
    env.update(env_extra)
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, env=env, cwd=ROOT)


def test_dry_run_passes_for_paper():
    r = run({}, "--dry-run")
    assert r.returncode == 0 and "DRY RUN" in r.stdout


def test_live_port_is_refused_with_exit_2():
    r = run({"IBKR_PORT": "7496"}, "--dry-run")  # safety-scan: allow
    assert r.returncode == 2 and "REFUSED" in r.stdout


def test_wrong_environment_is_refused():
    assert run({"IBKR_ENVIRONMENT": "LIVE"}, "--dry-run").returncode == 2


def test_reserved_client_id_is_refused():
    assert run({}, "--dry-run", "--client-id", "21").returncode == 2


def test_bad_config_exit_2():
    assert run({"IBKR_PORT": "abc"}, "--dry-run").returncode == 2
