#!/usr/bin/env python3
"""Check a test's saved sessions and the tables they must give.

For every test folder with export/sessions.json and reference/reference_export.py:

- the reference, given the saved sessions, must write every table of
  export/ (sessions.csv is the table "sessions", and so on) byte for byte;
- when the folder's schema/ has a schema for the sessions' format, every
  saved session must be valid by it.

    python3 scripts/check_export.py

The second check needs the Python package jsonschema.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def session_schema(folder, records):
    """The folder's schema for the format of these sessions, with a validator, or nothing."""
    formats = {record.get("format") for record in records}
    schemas = {path.name: json.loads(path.read_text(encoding="utf-8"))
               for path in sorted((folder / "schema").glob("*.schema.json"))}
    for name, schema in schemas.items():
        if {schema.get("properties", {}).get("format", {}).get("const")} == formats:
            try:
                from jsonschema import Draft202012Validator
                from referencing import Registry, Resource
            except ImportError:
                sys.exit("This check needs the Python package jsonschema (pip install jsonschema).")
            registry = Registry().with_resources(
                (other, Resource.from_contents(contents)) for other, contents in schemas.items())
            Draft202012Validator.check_schema(schema)
            return name, Draft202012Validator(schema, registry=registry)
    return None, None


def main():
    wrong = 0
    found = 0
    for folder in sorted(ROOT.iterdir()):
        reference = folder / "reference" / "reference_export.py"
        sessions = folder / "export" / "sessions.json"
        if not (reference.is_file() and sessions.is_file()):
            continue
        found += 1
        for expected_file in sorted((folder / "export").glob("*.csv")):
            table = expected_file.stem
            made = subprocess.run([sys.executable, str(reference), table, str(sessions)], capture_output=True)
            expected = expected_file.read_bytes()
            if made.returncode != 0 or made.stdout != expected:
                wrong += 1
                print(f"{folder.name}: the reference does not write export/{table}.csv")
                if made.stderr:
                    print("  " + made.stderr.decode("utf-8", "replace").strip())
            else:
                print(f"{folder.name}: export/{table}.csv is what the reference writes ({expected.count(10) - 1} rows)")
        records = json.loads(sessions.read_text(encoding="utf-8"))
        name, validator = session_schema(folder, records)
        if validator:
            errors = [f"session {index + 1}: {error.message[:160]}"
                      for index, record in enumerate(records) for error in validator.iter_errors(record)]
            wrong += len(errors)
            for error in errors[:10]:
                print(f"{folder.name}: {error}")
            if not errors:
                print(f"{folder.name}: the {len(records)} saved sessions are valid by schema/{name}")
    if not found:
        print("No test folder has export/sessions.json and reference/reference_export.py.")
        return 1
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
