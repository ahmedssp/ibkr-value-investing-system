import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load_scanner():
    spec = importlib.util.spec_from_file_location("safety_scan", ROOT / "scripts" / "safety_scan.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_no_order_calls_or_live_ports_in_project_code(capsys):
    scan = _load_scanner()
    for folder in ("src", "scripts", "tests"):
        assert scan.main([str(ROOT / folder)]) == 0, capsys.readouterr().out


def test_scanner_detects_a_violation(tmp_path):
    scan = _load_scanner()
    (tmp_path / "bad.py").write_text("app.placeOrder(1, c, o)\n")  # safety-scan: allow
    assert scan.main([str(tmp_path)]) == 1
