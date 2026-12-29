#!/usr/bin/env python3
"""The R package's copies of this repository's files are those files.

The package in r/ must hold what it reads and what its tests compare with
inside its own folder, so it has copies of the three example exports and
of their tables. r/copies.json lists them, each with where it comes from
in this repository and where it is in r/.

    python3 scripts/check_r.py
    python3 scripts/check_r.py --update

Without --update it says which copies are not the files they come from,
byte for byte, and ends with exit code 1 if any is not. With --update it
writes the copies again. A copy is never edited: the file it comes from
is, and then the copy is written again and the package's tests are run.

Needs nothing beyond Python 3.
"""
import json
import sys
from pathlib import Path

HOME = Path(__file__).resolve().parent.parent
LIST = HOME / "r" / "copies.json"


def main(argv):
    if argv[1:] not in ([], ["--update"]):
        print(__doc__)
        return 2
    update = argv[1:] == ["--update"]
    copies = json.loads(LIST.read_text(encoding="utf-8"))["copies"]
    wrong = 0
    for copy in copies:
        source, here = HOME / copy["from"], HOME / "r" / copy["to"]
        if not source.is_file():
            print(f"gone       {copy['from']}")
            wrong += 1
        elif not here.is_file() or here.read_bytes() != source.read_bytes():
            if update:
                here.parent.mkdir(parents=True, exist_ok=True)
                here.write_bytes(source.read_bytes())
                print(f"written    r/{copy['to']}")
            else:
                print(f"{'different' if here.is_file() else 'missing  '}  r/{copy['to']}  (from {copy['from']})")
                wrong += 1
    if wrong:
        print("The copies in r/ must be the files they come from: python3 scripts/check_r.py --update, "
              "then run the package's tests.")
        return 1
    print(f"{len(copies)} copies in r/ are the files they come from")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
