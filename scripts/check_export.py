#!/usr/bin/env python3
"""Check that a test's reference exporter writes its example tables.

For every test folder with export/sessions.json and reference/reference_export.py:
the reference, given the saved sessions, must write export/sessions.csv and
export/targets.csv byte for byte.

    python3 scripts/check_export.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    wrong = 0
    found = 0
    for folder in sorted(ROOT.iterdir()):
        reference = folder / "reference" / "reference_export.py"
        sessions = folder / "export" / "sessions.json"
        if not (reference.is_file() and sessions.is_file()):
            continue
        found += 1
        for table in ("sessions", "targets"):
            made = subprocess.run([sys.executable, str(reference), table, str(sessions)], capture_output=True)
            expected = (folder / "export" / f"{table}.csv").read_bytes()
            if made.returncode != 0 or made.stdout != expected:
                wrong += 1
                print(f"{folder.name}: the reference does not write export/{table}.csv")
            else:
                print(f"{folder.name}: export/{table}.csv is what the reference writes ({expected.count(10) - 1} rows)")
    if not found:
        print("No test folder has export/sessions.json and reference/reference_export.py.")
        return 1
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
