#!/usr/bin/env python3
"""Check what an app hands over when a researcher exports saved sessions.

Two things are checked:

- the cases of <test>/export/selection-cases.json: each is a selection and
  the sessions of export/sessions.json it holds, by their places, counted
  from 0. The rule is worked out again here;
- zips. Without arguments, every zip in a test's export/ folder; with
  arguments, the zips named, such as one an app has just made:

      python3 scripts/check_zip.py some/iat-export-20270119-0905.zip

  A zip must be one any reader opens (see "What the zip must be" below),
  its first file must say truthfully what the export is, and its tables
  must be what the reference writes from the sessions it holds.

Needs nothing beyond Python 3.11.
"""
import hashlib
import json
import re
import struct
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# The format of the export's first file, the folder of the test, the prefix
# of the names, the parts a selection may have, and the tables in order.
KINDS = {
    "open-tests/iat-export": ("iat", "iat", ("tests", "timePoints", "from", "before"),
                              ("trials.csv", "sessions.csv", "sessions.json", "codebook.csv")),
    "open-tests/trail-export": ("trail-making", "tmt", ("tests", "timePoints", "from", "before"),
                                ("sessions.csv", "targets.csv", "sessions.json")),
    "open-tests/decision-export": ("decision-tasks", "decision-tasks", ("tests", "timePoints", "from", "before"),
                                   ("sessions.csv", "scores.csv", "choices.csv", "sessions.json")),
}
PREFIXES = "|".join(prefix for _, prefix, _, _ in KINDS.values())
INSTANT = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z")


def instant(text):
    """An instant as a saved session writes it: ISO 8601, UTC, with or without a fraction."""
    if not isinstance(text, str) or not INSTANT.fullmatch(text):
        raise ValueError(f"{text!r} is not an instant such as 2027-01-15T08:00:00.000Z")
    return datetime.fromisoformat(text[:-1] + "+00:00")


def selection_faults(selection, parts):
    """What is wrong with a selection as it is written."""
    if not isinstance(selection, dict):
        return ["a selection is an object"]
    faults = [f"a selection has no part \"{part}\" here" for part in selection if part not in parts]
    for part in ("tests", "timePoints"):
        value = selection.get(part)
        if part in selection and not (isinstance(value, list) and all(isinstance(item, str) for item in value)
                                      and len(set(value)) == len(value)):
            faults.append(f"\"{part}\" is a list of texts, each once")
    for part in ("from", "before"):
        if part in selection:
            try:
                instant(selection[part])
            except ValueError as error:
                faults.append(str(error))
    return faults


def holds(selection, session):
    """Whether a selection holds a saved session. A part left out limits nothing."""
    if "tests" in selection and session["test"]["id"] not in selection["tests"]:
        return False
    if "timePoints" in selection and (session.get("timePoint") or "") not in selection["timePoints"]:
        return False
    started = instant(session["startedAt"])
    if "from" in selection and started < instant(selection["from"]):
        return False
    if "before" in selection and started >= instant(selection["before"]):
        return False
    return True


def check_selections(folder, parts):
    path = folder / "export" / "selection-cases.json"
    if not path.is_file():
        return 0
    sessions = json.loads((folder / "export" / "sessions.json").read_text(encoding="utf-8"))
    document = json.loads(path.read_text(encoding="utf-8"))
    wrong = []
    names = [case.get("name") for case in document["cases"]]
    if len(set(names)) != len(names):
        wrong.append("two cases have the same name")
    for case in document["cases"]:
        faults = selection_faults(case.get("selection"), parts)
        if not faults:
            expected = [place for place, session in enumerate(sessions) if holds(case["selection"], session)]
            if case.get("sessions") != expected:
                faults.append(f"the selection holds {expected}, and the case says {case.get('sessions')}")
        wrong += [f"\"{case.get('name')}\": {fault}" for fault in faults]
    for text in wrong:
        print(f"{folder.name}: selection {text}")
    if not wrong:
        print(f"{folder.name}: {len(document['cases'])} selections of the {len(sessions)} saved sessions, 0 wrong")
    return len(wrong)


def zip_faults(path):
    """What is wrong with one zip, as a list of sentences."""
    data = path.read_bytes()
    try:
        archive = zipfile.ZipFile(path)
    except zipfile.BadZipFile as error:
        return [f"not a zip: {error}"]
    faults = []
    say = faults.append
    entries = archive.infolist()

    # What the zip must be: one any reader opens, with nothing to guess.
    if data[:4] != b"PK\x03\x04":
        say("something stands before the first file")
    if b"PK\x06\x07" in data[-200:] or any(entry.file_size >= 2 ** 32 - 1 for entry in entries):
        say("it uses the zip64 extension")
    if archive.comment or data[-22:-18] != b"PK\x05\x06":
        say("something follows the list of files, or the zip has a comment")
    if archive.testzip() is not None:
        say(f"the checksum of {archive.testzip()} does not fit its bytes")
    names = [entry.filename for entry in entries]
    if len(set(names)) != len(names):
        say("a name is there twice")
    for entry in entries:
        name = entry.filename
        local = struct.unpack("<4s5H3L2H", data[entry.header_offset:entry.header_offset + 30])
        if not name.isascii() or "/" in name or "\\" in name or not name:
            say(f"{name!r}: a name is plain ASCII with no folder")
        if entry.flag_bits or local[2]:
            say(f"{name}: flags are set (encryption, sizes after the data or another option)")
        if entry.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
            say(f"{name}: neither stored nor deflated")
        if entry.extra or local[10] or entry.comment:
            say(f"{name}: an extra field or a comment")
        if (local[6], local[7], local[8]) != (entry.CRC, entry.compress_size, entry.file_size):
            say(f"{name}: the checksum and sizes before the file are not those of the list")
    if faults:
        return faults

    # What the export says of itself.
    first = re.fullmatch(rf"({PREFIXES})-export-(\d{{8}}-\d{{4}})\.json", names[0]) if names else None
    if not first:
        return ["the first file is not <prefix>-export-<stamp>.json"]
    prefix, stamp = first.groups()
    try:
        about = json.loads(archive.read(names[0]).decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        return [f"{names[0]} is not JSON in UTF-8: {error}"]
    if not isinstance(about, dict) or about.get("format") not in KINDS:
        return [f"{names[0]}: \"format\" is not one of {', '.join(KINDS)}"]
    folder, expected_prefix, parts, tables = KINDS[about["format"]]
    expected = [f"{prefix}-export-{stamp}.json"] + [f"{prefix}-{table[:-len(Path(table).suffix)]}-{stamp}{Path(table).suffix}"
                                                    for table in tables]
    if prefix != expected_prefix or names != expected:
        say(f"the files are {names}, not {expected}")
    if re.fullmatch(rf"({PREFIXES})-export-\d{{8}}-\d{{4}}\.zip", path.name) and path.name != f"{prefix}-export-{stamp}.zip":
        say(f"the zip is named {path.name} and holds an export stamped {stamp}")
    when = (int(stamp[0:4]), int(stamp[4:6]), int(stamp[6:8]), int(stamp[9:11]), int(stamp[11:13]))
    if any(entry.date_time[:5] != when for entry in entries):
        say("a file's time is not the minute of the stamp")
    if about.get("formatVersion") != 1:
        say("\"formatVersion\" is not 1")
    for member in ("app", "appVersion", "appBuild"):
        if not isinstance(about.get(member), str) or not about[member]:
            say(f"\"{member}\" is missing")
    if about.get("stamp") != stamp:
        say("\"stamp\" is not the stamp of the names")
    try:
        instant(about.get("exportedAt"))
    except ValueError as error:
        say(f"\"exportedAt\": {error}")
    selection = about.get("selection")
    faults += [f"\"selection\": {fault}" for fault in selection_faults(selection, parts)]
    listed = about.get("files")
    if not isinstance(listed, list) or [item.get("name") if isinstance(item, dict) else None for item in listed] != names[1:]:
        say("\"files\" does not list the other files, in their order")
    else:
        for item in listed:
            content = archive.read(item["name"])
            if item.get("bytes") != len(content) or item.get("sha256") != hashlib.sha256(content).hexdigest():
                say(f"\"files\": the size or the SHA-256 of {item['name']} is not that of the file")
    if faults or names != expected:
        return faults

    # What it holds: the sessions it says, and the tables those sessions give.
    sessions_name = next(name for name in names if name.endswith(".json") and "-sessions-" in name)
    try:
        sessions = json.loads(archive.read(sessions_name).decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        return [f"{sessions_name} is not JSON in UTF-8: {error}"]
    if not isinstance(sessions, list) or not sessions:
        return [f"{sessions_name} is not a list of sessions with at least one"]
    count, saved = about.get("sessions"), about.get("savedSessions")
    if count != len(sessions):
        say(f"\"sessions\" is {count}, and {sessions_name} holds {len(sessions)}")
    if not isinstance(saved, int) or isinstance(saved, bool) or saved < len(sessions):
        say("\"savedSessions\" is not a count of at least the sessions held")
    try:
        started = [instant(session["startedAt"]) for session in sessions]
        if started != sorted(started):
            say("the sessions are not oldest first")
        outside = [place for place, session in enumerate(sessions) if not holds(selection, session)]
        if outside:
            say(f"the selection does not hold the sessions at {outside}")
    except (KeyError, TypeError, ValueError) as error:
        say(f"a session cannot be read: {error}")
    reference = ROOT / folder / "reference" / "reference_export.py"
    with tempfile.TemporaryDirectory() as scratch:
        given = Path(scratch) / "sessions.json"
        given.write_bytes(archive.read(sessions_name))
        for name, table in zip(names[1:], tables):
            if not table.endswith(".csv"):
                continue
            made = subprocess.run([sys.executable, str(reference), table[:-4], str(given)], capture_output=True)
            if made.returncode != 0 or made.stdout != archive.read(name):
                say(f"{name} is not the table the reference writes from {sessions_name}")
    return faults


def main(arguments):
    wrong = 0
    if arguments:
        zips = [Path(argument) for argument in arguments]
    else:
        zips = sorted(path for folder in ROOT.iterdir() for path in (folder / "export").glob("*.zip"))
        for folder, _, parts, _ in sorted(KINDS.values()):
            wrong += check_selections(ROOT / folder, parts)
    for path in zips:
        faults = zip_faults(path)
        wrong += len(faults)
        shown = path.relative_to(ROOT) if path.is_relative_to(ROOT) else path
        for fault in faults:
            print(f"{shown}: {fault}")
        if not faults:
            with zipfile.ZipFile(path) as archive:
                about = json.loads(archive.read(archive.namelist()[0]))
            print(f"{shown}: a zip any reader opens, {about['sessions']} of {about['savedSessions']} sessions, "
                  f"{len(archive.namelist()) - 1} files as the export says, the tables as the reference writes them")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
