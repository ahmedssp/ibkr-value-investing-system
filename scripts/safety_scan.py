#!/usr/bin/env python3
"""Scan a project for order-sending calls and live-trading ports.

Exit code 1 if any finding. A line containing 'safety-scan: allow' is ignored
(use it in tests that assert these names are absent).
"""
import re, sys
from pathlib import Path

PATTERNS = [
    (r"\bplaceOrder\b", "order placement call"),  # safety-scan: allow
    (r"\bcancelOrder\b", "order cancellation call"),  # safety-scan: allow
    (r"\breqGlobalCancel\b", "global cancel call"),  # safety-scan: allow
    (r"\bexerciseOptions\b", "option exercise call"),  # safety-scan: allow
    (r"\b(?:7496|4001)\b", "live-trading port (7496 TWS live / 4001 Gateway live)"),  # safety-scan: allow
]
SKIP_DIRS = {".git", "__pycache__", "venv", ".venv", "node_modules", "output"}
EXTS = {".py", ".bat", ".ps1", ".sh", ".yaml", ".yml", ".json", ".env", ".cfg", ".ini", ".toml"}

def main(argv):
    if len(argv) != 1:
        print("usage: safety_scan.py <project_dir>")
        return 2
    root = Path(argv[0])
    if not root.is_dir():
        print(f"not a directory: {root}")
        return 2
    findings = 0
    scanned = 0
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in EXTS:
            continue
        if SKIP_DIRS & set(path.relative_to(root).parts):
            continue
        scanned += 1
        for n, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if "safety-scan: allow" in line:
                continue
            for pattern, label in PATTERNS:
                if re.search(pattern, line):
                    findings += 1
                    print(f"{path.relative_to(root)}:{n}: {label}: {line.strip()[:120]}")
    print(f"scanned {scanned} files, {findings} finding(s)")
    return 1 if findings else 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
