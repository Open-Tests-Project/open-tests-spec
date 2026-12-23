#!/usr/bin/env python3
"""Say whether the files here are still the same as the copies in the apps.

Until an app reads its files from this repository, it keeps its own copy of
each one. sources.json lists, for every shared file, the app and the path it
was taken from. This script compares the two, byte for byte. A file that
was written here and has no copy in such an app is listed under
"writtenHere".

    python3 scripts/check_sources.py
    python3 scripts/check_sources.py --iat-ios ../iat-ios --tmt-ios ../tmt-ios

Without arguments each app is looked for in the folder sources.json names,
next to this repository. Exit code 1 when a file differs or is missing.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main(argv):
    sources = json.loads((ROOT / "sources.json").read_text(encoding="utf-8"))
    folders = {name: ROOT / app["folder"] for name, app in sources["apps"].items()}
    args = argv[1:]
    while args:
        flag = args.pop(0)
        name = flag[2:]
        if not flag.startswith("--") or name not in folders or not args:
            print(__doc__)
            return 2
        folders[name] = Path(args.pop(0)).resolve()

    listed = set()
    counts = {"same": 0, "differs": 0, "missing": 0}
    for entry in sources["files"]:
        listed.add(entry["path"])
        here = ROOT / entry["path"]
        there = folders[entry["app"]] / entry["from"]
        if not here.is_file() or not there.is_file():
            state = "missing"
            which = here if not here.is_file() else there
            print(f"missing  {entry['path']}  (no file at {which})")
        elif here.read_bytes() == there.read_bytes():
            state = "same"
        else:
            state = "differs"
            print(f"differs  {entry['path']}  from {entry['app']}: {entry['from']}")
        counts[state] += 1

    # A shared file that sources.json does not list has no copy to compare with.
    written_here = set(sources.get("writtenHere", []))
    for relative in sorted(written_here):
        if not (ROOT / relative).is_file():
            counts["missing"] += 1
            print(f"missing  {relative}  (listed as written here)")
    listed |= written_here
    unlisted = []
    for folder in sources["folders"]:
        for path in sorted((ROOT / folder).rglob("*")):
            relative = path.relative_to(ROOT).as_posix()
            if path.is_file() and relative not in listed and path.name != ".DS_Store":
                unlisted.append(relative)
    for relative in unlisted:
        print(f"unlisted {relative}  (not in sources.json)")

    print(f"{counts['same']} the same, {counts['differs']} differ, "
          f"{counts['missing']} missing, {len(unlisted)} not listed, {len(written_here)} written here")
    return 0 if counts["differs"] == counts["missing"] == len(unlisted) == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
