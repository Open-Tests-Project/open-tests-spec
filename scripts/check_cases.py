#!/usr/bin/env python3
"""Check each test's schema against its definitions and its cases.

For every test folder that has schema/ and cases/:

- every file in definitions/ and in examples/ must be accepted by the schema;
- every case in cases/definition-cases.json must be accepted or refused by
  the schema as its "schema" field says;
- the schema must not refuse a case that has no problems (a file apps accept);
- when there is cases/draft-cases.json, the cases of a test being written in
  an editor: each must start from a file that is there, use only the steps
  and the issues the file describes, and a whole file it expects must be
  accepted by the schema. The ids it expects from names, and the words it
  expects from typed lists, are worked out again here from the rule in words.
- when there is cases/session-cases.json, the cases of a saved session
  being read: each must be made from a saved session of export/sessions.json
  by changes this script knows, the schema must make of it what the case
  says, and must not accept a file the case says an app refuses. What
  the trials give when scored again, and the values of the sessions table,
  are worked out again here with reference/reference_export.py. For
  decision tasks that reference also says whether the session fits together:
  a file the schema accepts and the reference does not must be refused.
- when there is cases/pairing-order-cases.json, the pairing order a
  participant code gives: each answer is worked out again here from the rule
  in words, and once more with reference/reference_pairing.py.
- when there is cases/touch-cases.json, the cases of touches on a sheet:
  what each touch gives and what the sheet saves are worked out again here
  with reference/reference_touches.py, and a few things that hold for every
  saved sheet are looked at without it.
- when there is reference/reference_definition.py, the problems of every case
  in cases/definition-cases.json are found again with it, and a definition
  must have none;
- when there is cases/answer-cases.json, the cases of answers to choices:
  every choice shown and what the answers give are worked out again with
  reference/reference_choices.py, and so are the sets of points in
  vectors/curve-vectors.json.

A folder that has cases/heart-rate-packet-cases.json, the packets of a
heart-rate sensor, is checked whether it has a schema or not: what each
packet gives, or why it is refused, is worked out again here from the rule
in words, and once more with reference/reference_heart_rate_packet.py.
The same holds for cases/interval-measure-cases.json, the runs of intervals
with their three measures: each is worked out again here from the rule in
words, in fractions that are exact, and once more with
reference/reference_interval_measures.py. And for
cases/interval-mark-cases.json, the runs of intervals with the marks on
those that lie far from their neighbours: the marks and the runs that are
left are worked out again here, in fractions, and once more with
reference/reference_interval_marks.py. And for
cases/pace-mark-cases.json, the runs of intervals with the marks on those
far from the pace around them: worked out again here, another way, and once
more with reference/reference_pace_marks.py. And for
cases/close-mark-cases.json, the runs of intervals with what is left out
between two marks that are close: worked out again here, another way, and
once more with reference/reference_close_marks.py. And for
cases/recording-measure-cases.json, the recordings in several runs with
their measures: each is worked out again here, in fractions, and once more
with reference/reference_recording_measures.py; a recording in one run must
give what the rule for one run gives. And for
cases/beats-against-clock-cases.json, the recordings with how long their
intervals add up to against the clock: each is worked out again here, in
fractions and another way, and once more with
reference/reference_beats_against_clock.py. And for
cases/session-file-cases.json, the saved sessions of sessions/ and the
cases of a session file being read: each is held to the session's schema
and to reference/reference_session.py, the outcomes of every block of a
session that is accepted are worked out again here from its packets,
another way, and a session of sessions/ must name a protocol that is there,
with its settings and the hash of its file.

A folder that has cases/spatiotemporal-index-cases.json, sets of
repetitions of one phrase with the index each gives or why it is refused,
is checked in the same way: each is worked out again here from the rule in
words, in fractions that are exact and with roots of forty digits, and
once more with reference/reference_spatiotemporal_index.py. And for
cases/record-cut-cases.json, recordings with two marks and the record that
lies between them or why it is refused: each is worked out again here, in
fractions and another way, and once more with
reference/reference_record_cut.py.

A folder may hold more than one schema, each for one "format" (a test file,
a study file). A file is checked with the schema of its own "format", and
with the first schema when it has none of them.

    python3 scripts/check_cases.py

Needs the package jsonschema (pip install jsonschema). What an app makes of
each case is checked by the app's own tests, which read the same cases.
"""
import base64
import copy
import decimal
import fractions
import hashlib
import importlib.util
import itertools
import json
import math
import re
import statistics
import sys
import unicodedata
from pathlib import Path

try:
    from jsonschema import Draft202012Validator
    from referencing import Registry, Resource
except ImportError:
    print("This check needs the package jsonschema: pip install jsonschema")
    sys.exit(2)

ROOT = Path(__file__).resolve().parent.parent


def tokens(pointer):
    """The steps of a JSON Pointer (RFC 6901)."""
    if pointer == "":
        return []
    if not pointer.startswith("/"):
        raise ValueError(f"not a JSON Pointer: {pointer}")
    return [step.replace("~1", "/").replace("~0", "~") for step in pointer[1:].split("/")]


def at(document, pointer):
    """The value at a JSON Pointer."""
    for step in tokens(pointer):
        document = document[int(step)] if isinstance(document, list) else document[step]
    return document


def apply(document, change):
    """One change of a case: {"set": pointer, "to": value}, {"remove": pointer},
    {"copy": pointer, "to": pointer}, or {"set": pointer, "toBase64": {"hex":
    bytes, "zeros": count}}, which puts there the base64 of those bytes
    followed by that many zero bytes."""
    if "copy" in change:
        change = {"set": change["to"], "to": copy.deepcopy(at(document, change["copy"]))}
    if "toBase64" in change:
        made = bytes.fromhex(change["toBase64"]["hex"]) + bytes(change["toBase64"]["zeros"])
        change = {"set": change["set"], "to": base64.b64encode(made).decode("ascii")}
    pointer = change["set"] if "set" in change else change["remove"]
    steps = tokens(pointer)
    parent = document
    for step in steps[:-1]:
        parent = parent[int(step)] if isinstance(parent, list) else parent[step]
    last = steps[-1]
    if "set" in change:
        if isinstance(parent, list):
            if int(last) == len(parent):
                parent.append(change["to"])
            else:
                parent[int(last)] = change["to"]
        else:
            parent[last] = change["to"]
    elif isinstance(parent, list):
        del parent[int(last)]
    else:
        del parent[last]


def build(case, definitions):
    """The file a case describes: (document, None), or (None, "not JSON")."""
    if "text" in case:
        try:
            return json.loads(case["text"]), None
        except ValueError:
            return None, "not JSON"
    document = copy.deepcopy(definitions[case["base"]])
    for change in case["changes"]:
        apply(document, change)
    return document, None


def slug(text, longest=56):
    """The id made from a name: lowercase letters without their accents,
    digits, and one hyphen for whatever lies between them. No more once it
    has `longest` characters; a hyphen comes with the character after it, so
    an id that had one fewer gets one more."""
    plain = unicodedata.normalize("NFKD", text.casefold())
    made, gap = "", False
    for character in plain:
        if unicodedata.combining(character):
            continue
        if "a" <= character <= "z" or "0" <= character <= "9":
            made += ("-" if gap and made else "") + character
            gap = False
        else:
            gap = True
        if len(made) >= longest:
            break
    return made


def is_space(character):
    """A tab, a space of any width, or a zero-width space."""
    return character in "\t\u200b" or unicodedata.category(character) == "Zs"


LINE_BREAKS = "\n\x0b\x0c\r\x85\u2028\u2029"


def words_in(text):
    """The words of a typed list: one on each line, or separated by commas or
    semicolons, without the spaces around them."""
    words = []
    for word in re.split("[" + LINE_BREAKS + ",;]", text):
        while word and is_space(word[0]):
            word = word[1:]
        while word and is_space(word[-1]):
            word = word[:-1]
        if word:
            words.append(word)
    return words


PICTURE_REFUSALS = ("notAPicture", "pictureTooLarge", "tooManyPictures")
PICTURE_STARTS = (bytes.fromhex("89504e470d0a1a0a"), bytes.fromhex("ffd8ff"))
LARGEST_PICTURE = 1048576


def picture_step_faults(step):
    """What is wrong with a step that adds or renames a picture, as far as the step alone can say."""
    faults = []
    gives = step.get("gives")
    if gives is not False and not isinstance(gives, str):
        faults.append("a step that adds or renames a picture gives a name or no")
    if "renamePicture" in step:
        if isinstance(gives, str) and gives != slug(step.get("to", "")):
            faults.append(f"\"{step.get('to')}\" gives the name \"{slug(step.get('to', ''))}\", not \"{gives}\"")
        return faults
    given = step.get("file", {})
    try:
        if "base64" in given:
            start, size = base64.b64decode(given["base64"], validate=True), None
        else:
            start, size = bytes.fromhex(given["hex"]), given.get("bytes")
    except (KeyError, ValueError):
        return faults + ["the file of a picture is given in base64, or by its first bytes in hexadecimal"]
    size = len(start) if size is None else size
    if size < len(start):
        faults.append("a file is not shorter than the bytes it begins with")
    # What the first bytes and the size alone decide; the third reason depends on the pictures already there.
    is_picture = any(start.startswith(first) for first in PICTURE_STARTS)
    why = step.get("why")
    expected = "notAPicture" if not is_picture else "pictureTooLarge" if size > LARGEST_PICTURE else None
    if why is not None and why not in PICTURE_REFUSALS:
        faults.append(f"\"{why}\" is not a reason to refuse a picture")
    elif expected and why != expected:
        faults.append(f"the file is refused as {expected}, and the step says {why}")
    elif not expected and why not in (None, "tooManyPictures"):
        faults.append(f"the file is a picture of {size} bytes, and the step says {why}")
    if why is not None and gives is not False:
        faults.append("a file that is refused gives no name")
    if isinstance(gives, str):
        base = slug(step["addPicture"]) or "picture"
        if not (gives == base or (gives.startswith(base + "-") and gives[len(base) + 1:].isdigit())):
            faults.append(f"\"{step['addPicture']}\" gives the name \"{base}\" or that with a number, not \"{gives}\"")
    return faults


def check_drafts(folder, definitions, errors_in):
    """The cases of a test being written in an editor. Returns how many are wrong."""
    path = folder / "cases" / "draft-cases.json"
    if not path.is_file():
        return 0
    drafts = json.loads(path.read_text(encoding="utf-8"))
    wrong, names = 0, set()

    def fault(case, text):
        nonlocal wrong
        wrong += 1
        print(f"{folder.name}: draft \"{case['name']}\": {text}")

    templates = {path.stem for path in (folder / "templates").glob("*.json")}
    for case in drafts["cases"]:
        if case["name"] in names:
            fault(case, "another case has this name")
        names.add(case["name"])
        start = case["start"]
        kinds = [key for key in ("new", "copyOf", "editing") if key in start]
        if len(kinds) != 1:
            fault(case, "the start must be one of new, copyOf, editing")
        elif kinds[0] == "new":
            if start["new"] not in templates:
                fault(case, f"there is no blank test \"{start['new']}\"")
        elif start[kinds[0]] not in definitions:
            fault(case, f"there is no test \"{start[kinds[0]]}\" to start from")
        for step in case.get("steps", []):
            if len([key for key in step if key in drafts["steps"]]) != 1:
                fault(case, f"a step must be one of those described: {json.dumps(step, ensure_ascii=False)[:200]}")
            if "addPicture" in step or "renamePicture" in step:
                for text in picture_step_faults(step):
                    fault(case, text)
        for issue in case["issues"]:
            if issue["code"] not in drafts["issues"]:
                fault(case, f"the issue {issue['code']} is not described")
        if case["ready"] and case["issues"]:
            fault(case, "ready, and with issues")
        for pointer in list(case.get("values", {})) + case.get("absent", []):
            if not pointer.startswith("/"):
                fault(case, f"\"{pointer}\" is not a pointer")
        if "file" in case:
            errors = errors_in(case["file"])
            if errors:
                fault(case, f"the schema refuses its file: {errors[0].message}")
            if case["file"].get("id") != case["id"]:
                fault(case, "its file has another id")
            if not case["ready"]:
                fault(case, "a whole file is expected of a test that is not ready")
    for entry in drafts.get("slugs", []):
        if slug(entry["text"]) != entry["slug"]:
            wrong += 1
            print(f"{folder.name}: the id of \"{entry['text']}\" is given as \"{entry['slug']}\", the rule gives \"{slug(entry['text'])}\"")
    for entry in drafts.get("words", []):
        if words_in(entry["text"]) != entry["words"]:
            wrong += 1
            print(f"{folder.name}: the words of {json.dumps(entry['text'])} are given as {entry['words']}, the rule gives {words_in(entry['text'])}")
    ready = sum(1 for case in drafts["cases"] if case["ready"])
    print(f"{folder.name}: {len(drafts['cases'])} cases of a test being written ({ready} ready to save), "
          f"{len(drafts.get('slugs', []))} ids from names, {len(drafts.get('words', []))} typed lists, {wrong} wrong")
    return wrong


def session_file(case, sessions):
    """The file a session case describes, as a JSON value, or nothing when it is not JSON."""
    if "text" in case:
        try:
            return json.loads(case["text"])
        except ValueError:
            return None
    document = copy.deepcopy(sessions[case["session"] - 1])
    for change in case.get("changes", []):
        if "inBlock" in change:
            for trial in document["trials"]:
                if trial["block"] == change["inBlock"]:
                    trial[change["set"]] = change["to"]
        elif "removeBlock" in change:
            document["trials"] = [trial for trial in document["trials"] if trial["block"] != change["removeBlock"]]
        elif "addTrial" in change:
            wanted = change["addTrial"]
            trial = dict(document["trials"][0])
            trial.update(block=wanted["block"], latencyMs=wanted["latencyMs"], firstLatencyMs=wanted["latencyMs"],
                         errors=0, trial=1 + sum(1 for other in document["trials"] if other["block"] == wanted["block"]))
            document["trials"].append(trial)
        else:
            apply(document, change)
    return [document] if case.get("asList") else document


def no_score(reference, record):
    """Why the trials give no score, in the words a saved session holds."""
    rules = record["scoring"]
    latencies = reference.by_block(record["trials"])
    missing = sorted(block for block in reference.scored_blocks(rules) if block not in latencies)
    if missing:
        return "missingBlock(%d)" % missing[0]
    sifted = reference.kept(latencies, rules)
    pairs = rules["pairs"]
    if (rules.get("pooling") or "perPair") == "pooled":
        failing = [block for pair in pairs for block in pair]
    else:
        failing = None
        for pair in pairs:
            try:
                reference.ratio(sifted[pair[0]], sifted[pair[1]], rules)
            except reference.NoScore:
                failing = pair
                break
    return "noVariance(blocks: [%s])" % ", ".join(str(block) for block in failing)


def same_score(expected, found):
    if found is None or set(expected) != set(found):
        return False
    for key, value in expected.items():
        if key in ("rawD", "d"):
            if abs(value - found[key]) > 1e-9:
                return False
        elif value != found[key]:
            return False
    return True


def check_sessions(folder, by_format):
    """The cases of a saved session being read, when the folder has them."""
    path = folder / "cases" / "session-cases.json"
    if not path.exists():
        return 0
    cases = json.loads(path.read_text(encoding="utf-8"))
    sessions = json.loads((folder / "export" / "sessions.json").read_text(encoding="utf-8"))
    schema = by_format[sessions[0]["format"]]
    sys.dont_write_bytecode = True  # the reference is read here, and nothing is left beside it
    module = importlib.util.spec_from_file_location("reference_export", folder / "reference" / "reference_export.py")
    reference = importlib.util.module_from_spec(module)
    module.loader.exec_module(reference)
    if cases["format"] == "open-tests/decision-session-cases":
        return check_decision_sessions(folder, cases, schema, sessions, reference)

    wrong = 0

    def say(case, text):
        nonlocal wrong
        wrong += 1
        print(f"{folder.name}: session case \"{case['name']}\": {text}")

    names = set()
    for case in cases["cases"]:
        if case["name"] in names:
            say(case, "two cases have this name")
        names.add(case["name"])
        if "text" not in case and not 1 <= case.get("session", 0) <= len(sessions):
            say(case, "there is no such saved session")
            continue
        for change in case.get("changes", []):
            kinds = [key for key in ("inBlock", "removeBlock", "addTrial", "remove", "copy") if key in change]
            if len(kinds) > 1 or (not kinds and set(change) != {"set", "to"}):
                say(case, f"a change this script does not know: {change}")
        document = session_file(case, sessions)
        verdict = "not JSON" if document is None else ("refuses" if list(schema.iter_errors(document)) else "accepts")
        if verdict != case["schema"]:
            say(case, f"the schema {verdict}, the case says {case['schema']}")
        if case["read"] not in ("accepts", "unsupportedFormat", "unreadable"):
            say(case, f"\"{case['read']}\" is not something an app makes of a file")
        if verdict == "accepts" and case["read"] != "accepts":
            say(case, f"the schema accepts the file and the case says an app gives {case['read']}")
        if case["read"] == "unsupportedFormat":
            if (document.get("format"), document.get("formatVersion")) != (case.get("format"), case.get("version")):
                say(case, "the format and the version it names are not those of the file")
            if (case["format"], case["version"]) == (schema.schema["properties"]["format"]["const"], 1):
                say(case, "the file is of this format and this version")
        if case["read"] != "accepts":
            if "rescored" in case or "table" in case or "trialRow" in case:
                say(case, "a file no app reads is not scored and has no row")
            continue
        if "rescored" in case:
            again = reference.score(document)
            expected = case["rescored"]
            if "score" in expected:
                if not same_score(expected["score"], again):
                    say(case, f"the trials give {again}")
            elif again is not None or no_score(reference, document) != expected["scoreError"]:
                say(case, f"the trials give {again or no_score(reference, document)}")
        if "table" in case:
            header, row = reference.session_rows([document])
            values = dict(zip(header, row))
            for column, value in case["table"].items():
                if values.get(column) != value:
                    say(case, f"the column {column} holds \"{values.get(column)}\", the case says \"{value}\"")

        if "trialRow" in case:
            rows = reference.trial_rows([document])
            values = dict(zip(rows[0], rows[case["trialRow"]["row"]]))
            for column, value in case["trialRow"]["values"].items():
                if values.get(column) != value:
                    say(case, f"the trials table's column {column} holds \"{values.get(column)}\", "
                              f"the case says \"{value}\"")

    refused = sum(1 for case in cases["cases"] if case["read"] != "accepts")
    scored = sum(1 for case in cases["cases"] if "rescored" in case)
    print(f"{folder.name}: {len(cases['cases'])} cases of a saved session being read "
          f"({refused} to refuse, {scored} scored again), {wrong} wrong")
    return wrong


def check_decision_sessions(folder, cases, schema, sessions, reference):
    """The cases of a saved decision session being read. The schema looks at each
    field, and the reference at whether the whole fits together: an app reads
    what passes both."""
    wrong = 0

    def say(case, text):
        nonlocal wrong
        wrong += 1
        print(f"{folder.name}: session case \"{case['name']}\": {text}")

    names = set()
    unfit = 0
    for case in cases["cases"]:
        if case["name"] in names:
            say(case, "two cases have this name")
        names.add(case["name"])
        if "text" not in case and not 1 <= case.get("session", 0) <= len(sessions):
            say(case, "there is no such saved session")
            continue
        if any(set(change) not in ({"set", "to"}, {"remove"}) for change in case.get("changes", [])):
            say(case, "a change this script does not know")
            continue
        document = session_file(case, sessions)
        verdict = "not JSON" if document is None else ("refuses" if list(schema.iter_errors(document)) else "accepts")
        if verdict != case["schema"]:
            say(case, f"the schema {verdict}, the case says {case['schema']}")
        if case["read"] not in ("accepts", "unsupportedFormat", "unreadable"):
            say(case, f"\"{case['read']}\" is not something an app makes of a file")
        if verdict == "accepts" or case["read"] == "accepts":
            try:
                reference.check(document)
                fault = None
            except reference.DoesNotFit as problem:
                fault = str(problem)
            if fault and case["read"] == "accepts":
                say(case, f"the reference refuses it: {fault}")
            if not fault and case["read"] != "accepts":
                say(case, f"the schema and the reference accept the file, and the case says an app gives {case['read']}")
            unfit += bool(fault)
        if case["read"] == "unsupportedFormat":
            named = (case.get("format"), case.get("version"))
            if (document.get("format"), document.get("formatVersion")) != named:
                say(case, "the format and the version it names are not those of the file")
            if named == (schema.schema["properties"]["format"]["const"], 1):
                say(case, "the file is of this format and this version")
        if case["read"] != "accepts" and "rows" in case:
            say(case, "a file no app reads has no row")
            continue
        for wanted in case.get("rows", []):
            write = {"sessions": reference.session_rows, "scores": reference.score_rows, "choices": reference.choice_rows}
            rows = write[wanted["table"]]([reference.whole_numbers(document)])
            values = dict(zip(rows[0], rows[wanted["row"]]))
            for column, value in wanted["values"].items():
                if values.get(column) != value:
                    say(case, f"the column {column} of the {wanted['table']} table holds \"{values.get(column)}\", "
                              f"the case says \"{value}\"")

    refused = sum(1 for case in cases["cases"] if case["read"] != "accepts")
    print(f"{folder.name}: {len(cases['cases'])} cases of a saved session being read "
          f"({refused} to refuse, {unfit} of them because they do not fit together), {wrong} wrong")
    return wrong


def check_pairing_orders(folder):
    """The pairing order a participant code gives, when the folder has the cases."""
    path = folder / "cases" / "pairing-order-cases.json"
    if not path.exists():
        return 0
    cases = json.loads(path.read_text(encoding="utf-8"))
    sys.dont_write_bytecode = True
    module = importlib.util.spec_from_file_location("reference_pairing", folder / "reference" / "reference_pairing.py")
    reference = importlib.util.module_from_spec(module)
    module.loader.exec_module(reference)

    def by_the_rule(typed):
        # The rule of spec.md, written a second time and another way.
        # Without the spaces and line breaks around it, as this script knows them.
        code = unicodedata.normalize("NFC", typed)
        while code and (is_space(code[0]) or code[0] in LINE_BREAKS):
            code = code[1:]
        while code and (is_space(code[-1]) or code[-1] in LINE_BREAKS):
            code = code[:-1]
        if code == "":
            return None
        ends_in_digit = re.search(r"[0-9]\Z", code)
        if ends_in_digit:
            return ends_in_digit.group() in "13579"
        return hashlib.sha256(code.encode("utf-8")).hexdigest()[1] in "02468ace"

    wrong, names = 0, set()
    for case in cases["cases"]:
        expected = case["referencePairingFirst"]
        answers = {"the rule": by_the_rule(case["participant"]),
                   "the reference": reference.reference_first(case["participant"])}
        faults = [f"{who} gives {answer}" for who, answer in answers.items() if answer is not expected]
        if case["name"] in names:
            faults.append("two cases have this name")
        names.add(case["name"])
        if faults:
            wrong += 1
            print(f"{folder.name}: pairing order of \"{case['name']}\": the case says {expected}, " + "; ".join(faults))
    first = sum(1 for case in cases["cases"] if case["referencePairingFirst"] is True)
    last = sum(1 for case in cases["cases"] if case["referencePairingFirst"] is False)
    print(f"{folder.name}: {len(cases['cases'])} pairing orders from a participant code "
          f"({first} reference first, {last} last, {len(cases['cases']) - first - last} drawn), {wrong} wrong")
    return wrong


def check_touches(folder):
    """The cases of touches on a sheet, when the folder has them."""
    path = folder / "cases" / "touch-cases.json"
    if not path.exists():
        return 0
    text = path.read_text(encoding="utf-8")
    cases = json.loads(text)
    sys.dont_write_bytecode = True  # the reference is read here, and nothing is left beside it
    module = importlib.util.spec_from_file_location("reference_touches", folder / "reference" / "reference_touches.py")
    reference = importlib.util.module_from_spec(module)
    module.loader.exec_module(reference)
    wrong = 0

    def say(case, text):
        nonlocal wrong
        wrong += 1
        print(f"{folder.name}: touch case \"{case['name']}\": {text}")

    names = set()
    events = 0
    for case in cases["cases"]:
        if case["name"] in names:
            say(case, "another case has the same name")
        names.add(case["name"])
        events += len(case["events"])
        if case["input"] not in ("tap", "draw"):
            say(case, f"the input is \"{case['input']}\"")
            continue
        for number, event in enumerate(case["events"], start=1):
            if event.get("tool", "finger") not in reference.TOOLS:
                say(case, f"event {number} names the tool \"{event['tool']}\"")
            if "interrupted" in event and event["interrupted"] not in reference.KINDS:
                say(case, f"event {number} names the interruption \"{event['interrupted']}\"")
        played = reference.play(case)
        for number, (given, worked) in enumerate(zip(case["events"], played["events"]), start=1):
            for key in ("gives", "goBack"):
                if given.get(key) != worked.get(key):
                    say(case, f"event {number}: {key} is {json.dumps(given.get(key))}, "
                              f"the reference gives {json.dumps(worked.get(key))}")
        saves = case.get("saves", {})
        for key in sorted(set(saves) | set(played["saves"])):
            if saves.get(key) != played["saves"].get(key):
                say(case, f"saves {key} {json.dumps(saves.get(key))}, the reference saves {json.dumps(played['saves'].get(key))}")
        # What holds for every saved sheet, whatever worked it out.
        result = saves.get("result", {})
        circles = len(case["sheet"]["circles"])
        reached = saves.get("reachedMs", [])
        held = {
            "reached": len(reached), "mistakes": len(saves.get("mistakes", [])), "lifts": len(saves.get("liftsMs", [])),
            "interruptions": len(saves.get("interruptions", [])), "completed": len(reached) == circles,
            "misses": sum(1 for tap in saves.get("taps", []) if "target" not in tap),
        }
        for key, value in held.items():
            if result.get(key) != value:
                say(case, f"the result's {key} is {json.dumps(result.get(key))}, what is saved with it gives {json.dumps(value)}")
        if result.get("completed") and result.get("timedOut"):
            say(case, "the sheet is both completed and out of time")
        if ("totalMs" in result) != bool(result.get("completed")) or (result.get("completed") and result["totalMs"] != reached[-1]):
            say(case, "totalMs is not the time of the last circle of a completed sheet")
        if ("firstTargetMs" in result) != bool(reached) or (reached and result["firstTargetMs"] != reached[0]):
            say(case, "firstTargetMs is not the time of the first circle reached")
        if reached != sorted(reached):
            say(case, "the circles were not reached in the order of time")
        if ("pathLength" in result) != (case["input"] == "draw"):
            say(case, "pathLength belongs to a sheet that is drawn on, and only to one")
        if case["input"] == "tap" and (saves.get("path") or saves.get("strokeTools") or saves.get("liftsMs")):
            say(case, "a sheet that is tapped saved a line")
        if case["input"] == "draw" and saves.get("taps"):
            say(case, "a sheet that is drawn on saved taps")
        strokes = [point["stroke"] for point in saves.get("path", [])]
        if strokes != sorted(strokes) or (strokes and sorted(set(strokes)) != list(range(1, len(saves.get("strokeTools", [])) + 1))):
            say(case, "the strokes of the line are not numbered from 1, one for each tool saved")
        limit = case["sheet"].get("timeLimitSeconds")
        end = reached[-1] if result.get("completed") else limit * 1000 if result.get("timedOut") and limit else None
        for interruption in saves.get("interruptions", []):
            if not (0 <= interruption["fromMs"] < interruption["toMs"]) or (end is not None and interruption["toMs"] > end):
                say(case, "an interruption does not lie inside the sheet's time")

    # The file is the one the reference writes: nothing in it was put in by hand.
    cases["cases"] = [reference.play(case) for case in cases["cases"]]
    if json.dumps(cases, indent=1, ensure_ascii=False) + "\n" != text:
        wrong += 1
        print(f"{folder.name}: cases/touch-cases.json is not as reference/reference_touches.py writes it")
    drawn = sum(1 for case in cases["cases"] if case["input"] == "draw")
    print(f"{folder.name}: {len(cases['cases'])} cases of touches on a sheet ({drawn} drawn, "
          f"{len(cases['cases']) - drawn} tapped, {events} events), {wrong} wrong")
    return wrong


def check_heart_rate_packets(folder):
    """The packets of a heart-rate sensor, when the folder has the cases."""
    path = folder / "cases" / "heart-rate-packet-cases.json"
    if not path.exists():
        return 0
    text = path.read_text(encoding="utf-8")
    cases = json.loads(text)
    sys.dont_write_bytecode = True
    module = importlib.util.spec_from_file_location(
        "reference_heart_rate_packet", folder / "reference" / "reference_heart_rate_packet.py")
    reference = importlib.util.module_from_spec(module)
    module.loader.exec_module(reference)

    def by_the_rule(written):
        # The rule of spec.md, written a second time and another way: the
        # bytes are taken off the front one after the other.
        left = [int(pair, 16) for pair in written.split(" ")] if written else []
        if not left:
            return {"refused": "empty"}
        flags = left.pop(0)
        bit = [flags >> place & 1 == 1 for place in range(8)]
        if bit[5] or bit[6] or bit[7]:
            return {"refused": "reserved-flags"}

        def number(count):
            # Low byte first; None when the packet ends before it is complete.
            if len(left) < count:
                return None
            taken = [left.pop(0) for _ in range(count)]
            return sum(byte * 256 ** place for place, byte in enumerate(taken))

        heart_rate = number(2 if bit[0] else 1)
        if heart_rate is None:
            return {"refused": "cut-short"}
        energy = None
        if bit[3]:
            energy = number(2)
            if energy is None:
                return {"refused": "cut-short"}
        intervals = []
        if bit[4]:
            while left:
                interval = number(2)
                if interval is None:
                    return {"refused": "cut-short"}
                intervals.append(interval)
        elif left:
            return {"refused": "unexpected-bytes"}
        contact = ("detected" if bit[1] else "not-detected") if bit[2] else "not-supported"
        return {"gives": {"heartRate": heart_rate, "contact": contact, "energyExpended": energy,
                          "intervals": intervals,
                          "intervalsMs": [interval * 1000 / 1024 for interval in intervals]}}

    wrong, names, refused = 0, set(), 0
    for case in cases["cases"]:
        faults = []
        if case["name"] in names:
            faults.append("two cases have this name")
        names.add(case["name"])
        if not re.fullmatch(r"(?:[0-9A-F]{2}(?: [0-9A-F]{2})*)?", case["bytes"]):
            faults.append("the bytes are not written as two capital hexadecimal digits each, one space apart")
        else:
            said = {key: case[key] for key in ("gives", "refused") if key in case}
            if len(said) != 1 or set(case) != {"name", "bytes"} | set(said):
                faults.append("a case has its name, its bytes and either what it gives or why it is refused")
            if "refused" in said and said["refused"] not in reference.REASONS:
                faults.append(f"the reason \"{said['refused']}\" is not one of the rule's")
            for who, answer in (("the rule", by_the_rule(case["bytes"])),
                                ("the reference", reference.read_packet(reference.from_hex(case["bytes"])))):
                if answer != said:
                    faults.append(f"{who} gives {json.dumps(answer)}")
        refused += "refused" in case
        if faults:
            wrong += 1
            print(f"{folder.name}: heart-rate packet \"{case['name']}\": " + "; ".join(faults))

    # Every reason and every word for the contact has a case.
    for reason in reference.REASONS:
        if not any(case.get("refused") == reason for case in cases["cases"]):
            wrong += 1
            print(f"{folder.name}: no heart-rate packet is refused as \"{reason}\"")
    for contact in reference.CONTACTS:
        if not any(case.get("gives", {}).get("contact") == contact for case in cases["cases"]):
            wrong += 1
            print(f"{folder.name}: no heart-rate packet gives the contact \"{contact}\"")

    # The file is the one the reference writes: nothing in it was put in by hand.
    cases["cases"] = [reference.read(case) for case in cases["cases"]]
    if json.dumps(cases, indent=1, ensure_ascii=False) + "\n" != text:
        wrong += 1
        print(f"{folder.name}: cases/heart-rate-packet-cases.json is not as reference/reference_heart_rate_packet.py writes it")
    print(f"{folder.name}: {len(cases['cases'])} heart-rate packets "
          f"({len(cases['cases']) - refused} read, {refused} refused), {wrong} wrong")
    return wrong


def reference_module(folder, name):
    """A script of the folder's reference/, or nothing when it is not there."""
    path = folder / "reference" / f"{name}.py"
    if not path.is_file():
        return None
    sys.dont_write_bytecode = True  # the reference is read here, and nothing is left beside it
    module = importlib.util.spec_from_file_location(name, path)
    reference = importlib.util.module_from_spec(module)
    module.loader.exec_module(reference)
    return reference


def check_interval_measures(folder):
    """The three measures of a run of intervals, when the folder has the cases."""
    path = folder / "cases" / "interval-measure-cases.json"
    if not path.exists():
        return 0
    text = path.read_text(encoding="utf-8")
    cases = json.loads(text)
    reference = reference_module(folder, "reference_interval_measures")
    measures = ("sdnnMs", "rmssdMs", "pnn50")
    largest = 65535  # two bytes, said here and not taken from the reference
    if (not isinstance(cases, dict) or cases.get("format") != "open-tests/interval-measure-cases"
            or type(cases.get("formatVersion")) is not int or cases["formatVersion"] != 1
            or not isinstance(cases.get("cases"), list)):
        print(f"{folder.name}: cases/interval-measure-cases.json is not a file of runs of intervals, "
              "format \"open-tests/interval-measure-cases\", version 1")
        return 1

    def root(fraction):
        # The square root of an exact fraction, to forty digits before it is
        # made a number of the usual kind.
        with decimal.localcontext() as context:
            context.prec = 40
            return float((decimal.Decimal(fraction.numerator) / decimal.Decimal(fraction.denominator)).sqrt())

    def by_the_rule(intervals):
        # The rule of spec.md, written a second time and another way: every
        # interval is made milliseconds first, as an exact fraction, and the
        # 50 ms are compared in milliseconds.
        in_ms = [fractions.Fraction(interval * 1000, 1024) for interval in intervals]
        differences = [after - before for before, after in zip(in_ms, in_ms[1:])]
        over = len([difference for difference in differences if abs(difference) > 50])
        if len(in_ms) < 2:
            return {"sdnnMs": None, "rmssdMs": None, "differencesOver50": over, "pnn50": None}
        mean = sum(in_ms) / len(in_ms)
        return {
            "sdnnMs": root(sum((interval - mean) ** 2 for interval in in_ms) / (len(in_ms) - 1)),
            "rmssdMs": root(sum(difference ** 2 for difference in differences) / len(differences)),
            "differencesOver50": over,
            "pnn50": float(fractions.Fraction(over * 100, len(in_ms))),
        }

    def apart(written, found):
        # Where what is written is not what is found: the count and a measure
        # that is none exactly, a measure to one part in a thousand million.
        if set(written) != set(found):
            return "it does not have the four answers"
        for key in found:
            if key in measures and type(found[key]) is float:
                # "not near" and not "far": a value that is not a number at
                # all is near nothing.
                try:
                    near = (type(written[key]) in (int, float)
                            and abs(written[key] - found[key]) <= 1e-9 * abs(found[key]))
                except OverflowError:
                    near = False
                if not near:
                    return f"{key} is {json.dumps(written[key])}, worked out {found[key]}"
            elif type(written[key]) is not type(found[key]) or written[key] != found[key]:
                return f"{key} is {json.dumps(written[key])}, worked out {json.dumps(found[key])}"
        return None

    wrong, names, none, counted = 0, set(), 0, 0
    for case in cases["cases"]:
        faults = []
        if case["name"] in names:
            faults.append("two cases have this name")
        names.add(case["name"])
        intervals = case.get("intervals")
        if set(case) != {"name", "intervals", "gives"} or not isinstance(case["gives"], dict):
            faults.append("a case has its name, its intervals and what they give")
        elif not isinstance(intervals, list) or not all(
                type(interval) is int and 0 <= interval <= largest for interval in intervals):
            faults.append("an interval is a whole number from 0 to 65535, as a sensor sends it")
        else:
            for who, answer in (("the rule", by_the_rule(intervals)), ("the reference", reference.measure(intervals))):
                fault = apart(case["gives"], answer)
                if fault:
                    faults.append(f"by {who} {fault}")
            none += case["gives"].get("pnn50") is None
            counted += bool(case["gives"].get("differencesOver50"))
        if faults:
            wrong += 1
            print(f"{folder.name}: run of intervals \"{case['name']}\": " + "; ".join(faults))

    # A run too short to measure and a difference that is counted both have a case.
    if not none:
        wrong += 1
        print(f"{folder.name}: no run of intervals is too short to be measured")
    if not counted:
        wrong += 1
        print(f"{folder.name}: no run of intervals has a difference over 50 ms")

    # The file is the one the reference writes: nothing in it was put in by hand.
    try:
        cases["cases"] = [reference.answer(case) for case in cases["cases"]]
        as_written = json.dumps(cases, indent=1, ensure_ascii=False) + "\n" == text
    except (KeyError, TypeError):
        as_written = False
    if not as_written:
        wrong += 1
        print(f"{folder.name}: cases/interval-measure-cases.json is not as reference/reference_interval_measures.py writes it")
    print(f"{folder.name}: {len(cases['cases'])} runs of intervals "
          f"({len(cases['cases']) - none} measured, {none} too short), {wrong} wrong")
    return wrong


def marks_in_fractions(intervals, share):
    """The rule on faults of spec.md, written a second time and another way.

    The neighbours are found by how far their place is from the interval's,
    the middle is an exact fraction, and so is the share of it.
    """
    marked = []
    for place, interval in enumerate(intervals):
        neighbours = [other for there, other in enumerate(intervals) if abs(there - place) <= 2]
        middle = fractions.Fraction(statistics.median(fractions.Fraction(other) for other in neighbours))
        marked.append(abs(interval - middle) > fractions.Fraction(share, 100) * middle)
    return marked


def far_from_pace_in_fractions(intervals, share, spreads):
    """The rule on the pace of spec.md, written a second time and another way.

    The neighbours are found by how far their place is from the interval's.
    The middle of the pace is an exact fraction. The two ends of the spread
    are found without putting the neighbours in order: the one at a place
    is the smallest that has more than that many neighbours no longer than
    it.
    """
    def at_place(values, place):
        return min(value for value in values if sum(1 for other in values if other <= value) > place)

    far = []
    for place, interval in enumerate(intervals):
        pace = [other for there, other in enumerate(intervals) if abs(there - place) <= 10]
        middle = fractions.Fraction(statistics.median(fractions.Fraction(other) for other in pace))
        around = [other for there, other in enumerate(intervals) if abs(there - place) <= 45]
        spread = at_place(around, 3 * len(around) // 4) - at_place(around, len(around) // 4)
        apart = abs(interval - middle)
        far.append(apart > fractions.Fraction(share, 100) * middle and apart > spreads * spread)
    return far


def check_interval_marks(folder):
    """The marks on the intervals far from their neighbours, when the folder has the cases."""
    path = folder / "cases" / "interval-mark-cases.json"
    if not path.exists():
        return 0
    text = path.read_text(encoding="utf-8")
    cases = json.loads(text)
    reference = reference_module(folder, "reference_interval_marks")
    largest = 65535  # two bytes, said here and not taken from the reference
    if (not isinstance(cases, dict) or cases.get("format") != "open-tests/interval-mark-cases"
            or type(cases.get("formatVersion")) is not int or cases["formatVersion"] != 1
            or not isinstance(cases.get("cases"), list)):
        print(f"{folder.name}: cases/interval-mark-cases.json is not a file of runs of intervals with their marks, "
              "format \"open-tests/interval-mark-cases\", version 1")
        return 1

    def by_the_rule(intervals, share):
        marked = marks_in_fractions(intervals, share)
        # The runs: the intervals are grouped by whether they are marked, and
        # the groups that are not are kept.
        places = range(len(intervals))
        runs = [[intervals[place] for place in group]
                for is_marked, group in itertools.groupby(places, key=lambda place: marked[place]) if not is_marked]
        return {
            "marked": marked,
            "markedCount": len([mark for mark in marked if mark]),
            "markedPercent": float(fractions.Fraction(marked.count(True) * 100, len(intervals))) if intervals else None,
            "runs": runs,
        }

    def apart(written, found):
        # Where what is written is not what is found: the marks, their number
        # and the runs exactly, the percentage to one part in a thousand million.
        if set(written) != set(found):
            return "it does not have the four answers"
        for key in ("marked", "markedCount", "runs"):
            same = written[key] == found[key] and type(written[key]) is type(found[key])
            if key == "marked":
                same = same and all(type(mark) is bool for mark in written[key])
            if key == "runs":
                same = same and all(type(interval) is int for run in written[key] for interval in run)
            if not same:
                return f"{key} is {json.dumps(written[key])}, worked out {json.dumps(found[key])}"
        percent, worked_out = written["markedPercent"], found["markedPercent"]
        if worked_out is None:
            near = percent is None
        else:
            near = type(percent) in (int, float) and abs(percent - worked_out) <= 1e-9 * abs(worked_out)
        if not near:
            return f"markedPercent is {json.dumps(percent)}, worked out {json.dumps(worked_out)}"
        return None

    wrong, names = 0, set()
    seen = {"no interval": 0, "a share of its own": 0, "two marks one after the other": 0,
            "a mark at an end of the run": 0, "nothing marked": 0}
    for case in cases["cases"]:
        faults = []
        if case.get("name") in names:
            faults.append("two cases have this name")
        names.add(case.get("name"))
        intervals, share = case.get("intervals"), case.get("share", 25)
        if set(case) - {"share"} != {"name", "intervals", "gives"} or not isinstance(case["gives"], dict):
            faults.append("a case has its name, its intervals, what they give and, where it is not 25, its share")
        elif not isinstance(intervals, list) or not all(
                type(interval) is int and 0 <= interval <= largest for interval in intervals):
            faults.append("an interval is a whole number from 0 to 65535, as a sensor sends it")
        elif type(share) is not int or share < 1:
            faults.append("a share is a whole number of percent, 1 or more")
        else:
            for who, answer in (("the rule", by_the_rule(intervals, share)), ("the reference", reference.judge(intervals, share))):
                fault = apart(case["gives"], answer)
                if fault:
                    faults.append(f"by {who} {fault}")
            marked = by_the_rule(intervals, share)["marked"]
            seen["no interval"] += not intervals
            seen["a share of its own"] += "share" in case
            seen["two marks one after the other"] += any(one and next_one for one, next_one in zip(marked, marked[1:]))
            seen["a mark at an end of the run"] += bool(marked) and (marked[0] or marked[-1])
            seen["nothing marked"] += bool(marked) and not any(marked)
        if faults:
            wrong += 1
            print(f"{folder.name}: marks on a run of intervals \"{case.get('name')}\": " + "; ".join(faults))

    # What the rule says in words has a case each.
    for what, times in seen.items():
        if not times:
            wrong += 1
            print(f"{folder.name}: no run of intervals with marks has {what}")

    # A share that is not a whole number of percent from 1 is refused by the reference.
    for share in (0, -25, 25.0, "25", True, None):
        try:
            reference.marks([1024, 1024, 1024], share)
        except ValueError:
            continue
        wrong += 1
        print(f"{folder.name}: reference/reference_interval_marks.py takes a share of {share!r}")

    # The file is the one the reference writes: nothing in it was put in by hand.
    try:
        cases["cases"] = [reference.answer(case) for case in cases["cases"]]
        as_written = reference.written(cases) == text
    except (KeyError, TypeError, ValueError):
        as_written = False
    if not as_written:
        wrong += 1
        print(f"{folder.name}: cases/interval-mark-cases.json is not as reference/reference_interval_marks.py writes it")
    marked_in_all = sum(case["gives"]["markedCount"] for case in cases["cases"]
                        if isinstance(case.get("gives"), dict) and type(case["gives"].get("markedCount")) is int)
    print(f"{folder.name}: {len(cases['cases'])} runs of intervals with their marks "
          f"({marked_in_all} intervals marked in all), {wrong} wrong")
    return wrong


def check_pace_marks(folder):
    """The marks on the intervals far from the pace around them, when the folder has the cases."""
    path = folder / "cases" / "pace-mark-cases.json"
    if not path.exists():
        return 0
    text = path.read_text(encoding="utf-8")
    cases = json.loads(text)
    reference = reference_module(folder, "reference_pace_marks")
    marks_reference = reference_module(folder, "reference_interval_marks")
    largest = 65535  # two bytes, said here and not taken from the reference
    if (not isinstance(cases, dict) or cases.get("format") != "open-tests/pace-mark-cases"
            or type(cases.get("formatVersion")) is not int or cases["formatVersion"] != 1
            or not isinstance(cases.get("cases"), list)):
        print(f"{folder.name}: cases/pace-mark-cases.json is not a file of runs of intervals with their marks, "
              "format \"open-tests/pace-mark-cases\", version 1")
        return 1

    def by_the_rule(intervals, share, spreads):
        far = far_from_pace_in_fractions(intervals, share, spreads)
        marked = [near or pace for near, pace in zip(marks_in_fractions(intervals, share), far)]
        places = range(len(intervals))
        runs = [[intervals[place] for place in group]
                for is_marked, group in itertools.groupby(places, key=lambda place: marked[place]) if not is_marked]
        return {
            "farFromPace": far,
            "marked": marked,
            "markedCount": marked.count(True),
            "markedPercent": float(fractions.Fraction(marked.count(True) * 100, len(intervals))) if intervals else None,
            "runs": runs,
        }

    def apart(written, found):
        if set(written) != set(found):
            return "it does not have the five answers"
        for key in ("farFromPace", "marked", "markedCount", "runs"):
            same = written[key] == found[key] and type(written[key]) is type(found[key])
            if key in ("farFromPace", "marked"):
                same = same and all(type(mark) is bool for mark in written[key])
            if key == "runs":
                same = same and all(type(interval) is int for run in written[key] for interval in run)
            if not same:
                return f"{key} is {json.dumps(written[key])}, worked out {json.dumps(found[key])}"
        percent, worked_out = written["markedPercent"], found["markedPercent"]
        if worked_out is None:
            near = percent is None
        else:
            near = type(percent) in (int, float) and abs(percent - worked_out) <= 1e-9 * abs(worked_out)
        if not near:
            return f"markedPercent is {json.dumps(percent)}, worked out {json.dumps(worked_out)}"
        return None

    wrong, names = 0, set()
    seen = dict.fromkeys((
        "no interval", "a share of its own", "spreads of their own", "nothing marked",
        "an interval this rule marks and the rule on faults does not",
        "an interval the rule on faults marks and this rule does not",
        "an interval both rules mark",
        "an interval more than the share from the pace and within the spreads",
        "a mark of this rule at the beginning of a run", "a mark of this rule at the end of a run",
        "more than 91 intervals", "a pace whose middle ends in a half",
    ), False)
    for case in cases["cases"]:
        faults = []
        if case.get("name") in names:
            faults.append("two cases have this name")
        names.add(case.get("name"))
        intervals, share, spreads = case.get("intervals"), case.get("share", 25), case.get("spreads", 2)
        if set(case) - {"share", "spreads"} != {"name", "intervals", "gives"} or not isinstance(case["gives"], dict):
            faults.append("a case has its name, its intervals, what they give and, where they are not 25 and 2, "
                          "its share and its spreads")
        elif not isinstance(intervals, list) or not all(
                type(interval) is int and 0 <= interval <= largest for interval in intervals):
            faults.append("an interval is a whole number from 0 to 65535, as a sensor sends it")
        elif type(share) is not int or share < 1:
            faults.append("a share is a whole number of percent, 1 or more")
        elif type(spreads) is not int or spreads < 1:
            faults.append("the spreads are a whole number, 1 or more")
        else:
            found = by_the_rule(intervals, share, spreads)
            for who, answer in (("the rule", found), ("the reference", reference.judge(intervals, share, spreads))):
                fault = apart(case["gives"], answer)
                if fault:
                    faults.append(f"by {who} {fault}")
            far, near = found["farFromPace"], marks_in_fractions(intervals, share)
            by_share_alone = far_from_pace_in_fractions(intervals, share, 0)
            halves = any(len(pace) % 2 == 0 and sorted(pace)[len(pace) // 2 - 1] % 2 != sorted(pace)[len(pace) // 2] % 2
                         for pace in (intervals[max(0, place - 10):place + 11] for place in range(len(intervals))))
            seen["no interval"] |= not intervals
            seen["a share of its own"] |= "share" in case
            seen["spreads of their own"] |= "spreads" in case
            seen["nothing marked"] |= bool(intervals) and not any(found["marked"])
            seen["an interval this rule marks and the rule on faults does not"] |= any(
                pace and not five for pace, five in zip(far, near))
            seen["an interval the rule on faults marks and this rule does not"] |= any(
                five and not pace for pace, five in zip(far, near))
            seen["an interval both rules mark"] |= any(pace and five for pace, five in zip(far, near))
            seen["an interval more than the share from the pace and within the spreads"] |= any(
                alone and not pace for alone, pace in zip(by_share_alone, far))
            seen["a mark of this rule at the beginning of a run"] |= bool(far) and far[0]
            seen["a mark of this rule at the end of a run"] |= bool(far) and far[-1]
            seen["more than 91 intervals"] |= len(intervals) > 91
            seen["a pace whose middle ends in a half"] |= halves
        if faults:
            wrong += 1
            print(f"{folder.name}: marks by the pace on a run of intervals \"{case.get('name')}\": " + "; ".join(faults))

    for what, is_seen in seen.items():
        if not is_seen:
            wrong += 1
            print(f"{folder.name}: no run of intervals with marks by the pace has {what}")

    # A share or a number of spreads that is not a whole number from 1 is refused by the reference.
    for share, spreads in ((0, 2), (25.0, 2), ("25", 2), (None, 2), (25, 0), (25, -2), (25, 2.0), (25, "2"), (25, True), (25, None)):
        try:
            reference.far_from_pace([1024, 1024, 1024], share, spreads)
        except ValueError:
            continue
        wrong += 1
        print(f"{folder.name}: reference/reference_pace_marks.py takes the share {share!r} with the spreads {spreads!r}")

    # The file is the one the reference writes: nothing in it was put in by hand.
    try:
        cases["cases"] = [reference.answer(case) for case in cases["cases"]]
        as_written = marks_reference.written(cases) == text
    except (KeyError, TypeError, ValueError):
        as_written = False
    if not as_written:
        wrong += 1
        print(f"{folder.name}: cases/pace-mark-cases.json is not as reference/reference_pace_marks.py writes it")
    by_pace_alone = sum(
        sum(1 for pace, five in zip(case["gives"]["farFromPace"], marks_reference.marks(case["intervals"], case.get("share", 25)))
            if pace and not five)
        for case in cases["cases"] if isinstance(case.get("gives"), dict) and isinstance(case["gives"].get("farFromPace"), list))
    print(f"{folder.name}: {len(cases['cases'])} runs of intervals with their marks by the pace "
          f"({by_pace_alone} intervals marked by the pace alone in all), {wrong} wrong")
    return wrong


def check_close_marks(folder):
    """What is left out between two marks that are close, when the folder has the cases."""
    path = folder / "cases" / "close-mark-cases.json"
    if not path.exists():
        return 0
    text = path.read_text(encoding="utf-8")
    cases = json.loads(text)
    reference = reference_module(folder, "reference_close_marks")
    marks_reference = reference_module(folder, "reference_interval_marks")
    pace_reference = reference_module(folder, "reference_pace_marks")
    largest = 65535  # two bytes, said here and not taken from the reference
    if (not isinstance(cases, dict) or cases.get("format") != "open-tests/close-mark-cases"
            or type(cases.get("formatVersion")) is not int or cases["formatVersion"] != 2
            or not isinstance(cases.get("cases"), list)):
        print(f"{folder.name}: cases/close-mark-cases.json is not a file of runs of intervals with what is left out, "
              "format \"open-tests/close-mark-cases\", version 2")
        return 1

    def by_the_rule(intervals, share, spreads, nearer_than):
        # The rule of spec.md, written a second time and another way: every
        # interval that is not marked looks for the nearest mark before it
        # and the nearest after it, and is left out when it has both and
        # fewer than the number lie between the two. The marks are those of
        # the rule on faults and of the rule on the pace.
        marked = [near or far for near, far in zip(marks_in_fractions(intervals, share),
                                                   far_from_pace_in_fractions(intervals, share, spreads))]
        where = [place for place, is_marked in enumerate(marked) if is_marked]
        out = []
        for place, is_marked in enumerate(marked):
            before = [mark for mark in where if mark < place]
            after = [mark for mark in where if mark > place]
            between = bool(before) and bool(after) and min(after) - max(before) - 1 < nearer_than
            out.append(is_marked or between)
        places = range(len(intervals))
        runs = [[intervals[place] for place in group]
                for is_out, group in itertools.groupby(places, key=lambda place: out[place]) if not is_out]
        return {
            "marked": marked,
            "markedCount": marked.count(True),
            "leftOut": out,
            "leftOutCount": out.count(True),
            "leftOutPercent": float(fractions.Fraction(out.count(True) * 100, len(intervals))) if intervals else None,
            "runs": runs,
        }

    def apart(written, found):
        if set(written) != set(found):
            return "it does not have the six answers"
        for key in ("marked", "markedCount", "leftOut", "leftOutCount", "runs"):
            same = written[key] == found[key] and type(written[key]) is type(found[key])
            if key in ("marked", "leftOut"):
                same = same and all(type(mark) is bool for mark in written[key])
            if key == "runs":
                same = same and all(type(interval) is int for run in written[key] for interval in run)
            if not same:
                return f"{key} is {json.dumps(written[key])}, worked out {json.dumps(found[key])}"
        percent, worked_out = written["leftOutPercent"], found["leftOutPercent"]
        if worked_out is None:
            near = percent is None
        else:
            near = type(percent) in (int, float) and abs(percent - worked_out) <= 1e-9 * abs(worked_out)
        if not near:
            return f"leftOutPercent is {json.dumps(percent)}, worked out {json.dumps(worked_out)}"
        return None

    def gaps(marked):
        # How many intervals lie between each mark and the next.
        where = [place for place, is_marked in enumerate(marked) if is_marked]
        return [after - before - 1 for before, after in zip(where, where[1:])]

    wrong, names = 0, set()
    seen = dict.fromkeys((
        "no interval", "a share of its own", "spreads of their own", "a number of its own", "nothing marked",
        "a mark of the rule on the pace alone with an interval left out beside it",
        "marks and nothing else left out", "two marks side by side",
        "six intervals between two marks, left out by the rule's own seven",
        "seven intervals between two marks, kept by the rule's own seven",
        "three marks with everything between the first and the last left out",
        "an interval the rule on faults kept that is left out",
    ), False)
    for case in cases["cases"]:
        faults = []
        if case.get("name") in names:
            faults.append("two cases have this name")
        names.add(case.get("name"))
        intervals, share, nearer_than = case.get("intervals"), case.get("share", 25), case.get("nearerThan", 7)
        spreads = case.get("spreads", 2)
        if (set(case) - {"share", "spreads", "nearerThan"} != {"name", "intervals", "gives"}
                or not isinstance(case["gives"], dict)):
            faults.append("a case has its name, its intervals, what they give and, where they are not 25, 2 and 7, "
                          "its share, its spreads and its number")
        elif not isinstance(intervals, list) or not all(
                type(interval) is int and 0 <= interval <= largest for interval in intervals):
            faults.append("an interval is a whole number from 0 to 65535, as a sensor sends it")
        elif type(share) is not int or share < 1:
            faults.append("a share is a whole number of percent, 1 or more")
        elif type(spreads) is not int or spreads < 1:
            faults.append("the spreads are a whole number, 1 or more")
        elif type(nearer_than) is not int or nearer_than < 1:
            faults.append("the number is a whole number of intervals, 1 or more")
        else:
            found = by_the_rule(intervals, share, spreads, nearer_than)
            for who, answer in (("the rule", found),
                                ("the reference", reference.judge(intervals, share, spreads, nearer_than))):
                fault = apart(case["gives"], answer)
                if fault:
                    faults.append(f"by {who} {fault}")
            # The marks are those of the two rules that mark, whatever is left out besides.
            if found["marked"] != pace_reference.marks(intervals, share, spreads):
                faults.append("the marks are not those of reference/reference_pace_marks.py")
            five = marks_reference.marks(intervals, share)
            by_pace_alone = [place for place, is_marked in enumerate(found["marked"]) if is_marked and not five[place]]
            marked, out, between = found["marked"], found["leftOut"], gaps(found["marked"])
            own = "nearerThan" not in case
            seen["no interval"] |= not intervals
            seen["a share of its own"] |= "share" in case
            seen["spreads of their own"] |= "spreads" in case
            seen["a mark of the rule on the pace alone with an interval left out beside it"] |= any(
                (place > 0 and out[place - 1] and not marked[place - 1])
                or (place + 1 < len(out) and out[place + 1] and not marked[place + 1]) for place in by_pace_alone)
            seen["a number of its own"] |= not own
            seen["nothing marked"] |= bool(marked) and not any(marked)
            seen["marks and nothing else left out"] |= any(marked) and out == marked
            seen["two marks side by side"] |= 0 in between
            seen["six intervals between two marks, left out by the rule's own seven"] |= own and 6 in between
            seen["seven intervals between two marks, kept by the rule's own seven"] |= own and 7 in between
            seen["three marks with everything between the first and the last left out"] |= (
                len(between) >= 2 and all(0 < gap < nearer_than for gap in between))
            seen["an interval the rule on faults kept that is left out"] |= out != marked
        if faults:
            wrong += 1
            print(f"{folder.name}: what is left out of a run of intervals \"{case.get('name')}\": " + "; ".join(faults))

    for what, is_seen in seen.items():
        if not is_seen:
            wrong += 1
            print(f"{folder.name}: no run of intervals with what is left out has {what}")

    # A number that is not a whole number of intervals from 1 is refused by the reference.
    for nearer_than in (0, -7, 7.0, "7", True, None):
        try:
            reference.left_out([True, False, True], nearer_than)
        except ValueError:
            continue
        wrong += 1
        print(f"{folder.name}: reference/reference_close_marks.py takes the number {nearer_than!r}")

    # The file is the one the reference writes: nothing in it was put in by hand.
    try:
        cases["cases"] = [reference.answer(case) for case in cases["cases"]]
        as_written = marks_reference.written(cases) == text
    except (KeyError, TypeError, ValueError):
        as_written = False
    if not as_written:
        wrong += 1
        print(f"{folder.name}: cases/close-mark-cases.json is not as reference/reference_close_marks.py writes it")
    between_in_all = sum(case["gives"]["leftOutCount"] - case["gives"]["markedCount"] for case in cases["cases"]
                         if isinstance(case.get("gives"), dict) and type(case["gives"].get("leftOutCount")) is int
                         and type(case["gives"].get("markedCount")) is int)
    print(f"{folder.name}: {len(cases['cases'])} runs of intervals with what is left out "
          f"({between_in_all} intervals left out between two marks in all), {wrong} wrong")
    return wrong


def check_recording_measures(folder):
    """The measures of a recording in several runs, when the folder has the cases."""
    path = folder / "cases" / "recording-measure-cases.json"
    if not path.exists():
        return 0
    text = path.read_text(encoding="utf-8")
    cases = json.loads(text)
    reference = reference_module(folder, "reference_recording_measures")
    one_run = reference_module(folder, "reference_interval_measures")
    measures = ("sdnnMs", "rmssdMs", "pnn50")
    largest = 65535  # two bytes, said here and not taken from the reference
    if (not isinstance(cases, dict) or cases.get("format") != "open-tests/recording-measure-cases"
            or type(cases.get("formatVersion")) is not int or cases["formatVersion"] != 1
            or not isinstance(cases.get("cases"), list)):
        print(f"{folder.name}: cases/recording-measure-cases.json is not a file of recordings in runs, "
              "format \"open-tests/recording-measure-cases\", version 1")
        return 1

    def root(fraction):
        with decimal.localcontext() as context:
            context.prec = 40
            return float((decimal.Decimal(fraction.numerator) / decimal.Decimal(fraction.denominator)).sqrt())

    def by_the_rule(runs, divided_by="the differences and one"):
        # The rule of spec.md, written a second time and another way: the
        # recording is one row of intervals in milliseconds, as exact
        # fractions, each with a word on whether a run starts at it; a
        # difference is taken to every interval at which none starts. What
        # pNN50 is divided by comes from the counts of intervals and runs.
        row = [(fractions.Fraction(interval * 1000, 1024), at == 0)
               for run in runs for at, interval in enumerate(run)]
        in_ms = [interval for interval, _ in row]
        differences = [row[at][0] - row[at - 1][0] for at in range(len(row)) if not row[at][1]]
        starts = len([1 for _, starts_a_run in row if starts_a_run])
        over = len([difference for difference in differences if abs(difference) > 50])
        divisor = {"the intervals": len(row), "the differences": len(row) - starts,
                   "the differences and one": len(row) - starts + 1}[divided_by]
        return {
            "sdnnMs": root(statistics.variance(in_ms)) if len(in_ms) >= 2 else None,
            "rmssdMs": root(sum(difference ** 2 for difference in differences) / len(differences)) if differences else None,
            "differencesOver50": over,
            "pnn50": float(fractions.Fraction(over * 100, divisor)) if differences else None,
            "intervals": len(row),
            "differences": len(differences),
            "runs": starts,
        }

    def apart(written, found):
        if set(written) != set(found):
            return "it does not have the seven answers"
        for key in found:
            if key in measures and type(found[key]) is float:
                try:
                    near = (type(written[key]) in (int, float)
                            and abs(written[key] - found[key]) <= 1e-9 * abs(found[key]))
                except OverflowError:
                    near = False
                if not near:
                    return f"{key} is {json.dumps(written[key])}, worked out {found[key]}"
            elif type(written[key]) is not type(found[key]) or written[key] != found[key]:
                return f"{key} is {json.dumps(written[key])}, worked out {json.dumps(found[key])}"
        return None

    wrong, names = 0, set()
    shown = dict.fromkeys((
        "a recording with no interval",
        "a recording in one run",
        "a recording with an SDNN and no difference",
        "a difference over 50 ms that would be counted across a break",
        "a pNN50 that would be another if it were divided by the intervals",
        "a pNN50 that would be another if it were divided by the differences",
        "a run of no interval among the others",
    ), False)
    for case in cases["cases"]:
        faults = []
        if case["name"] in names:
            faults.append("two cases have this name")
        names.add(case["name"])
        runs = case.get("runs")
        if set(case) != {"name", "runs", "gives"} or not isinstance(case["gives"], dict):
            faults.append("a case has its name, its runs and what they give")
        elif not isinstance(runs, list) or not all(isinstance(run, list) and all(
                type(interval) is int and 0 <= interval <= largest for interval in run) for run in runs):
            faults.append("a run is a list of whole numbers from 0 to 65535, as a sensor sends them")
        else:
            found = by_the_rule(runs)
            for who, answer in (("the rule", found), ("the reference", reference.measure(runs))):
                fault = apart(case["gives"], answer)
                if fault:
                    faults.append(f"by {who} {fault}")
            # The order of the runs changes nothing.
            if apart(found, reference.measure(runs[::-1])):
                faults.append("the runs in the other order give another answer by the reference")
            held = [run for run in runs if run]
            if len(held) == 1:
                # One run gives what the rule for one run gives.
                alone = one_run.measure(held[0])
                if apart({key: case["gives"].get(key) for key in alone}, alone):
                    faults.append("it is one run, and reference/reference_interval_measures.py gives that run another answer")
                shown["a recording in one run"] = True
            joined = by_the_rule([[interval for run in runs for interval in run]])
            shown["a recording with no interval"] |= found["intervals"] == 0
            shown["a recording with an SDNN and no difference"] |= found["sdnnMs"] is not None and found["rmssdMs"] is None
            shown["a difference over 50 ms that would be counted across a break"] |= (
                joined["differencesOver50"] > found["differencesOver50"])
            shown["a run of no interval among the others"] |= len(held) < len(runs) and bool(held)
            if found["pnn50"]:
                for other in ("the intervals", "the differences"):
                    shown[f"a pNN50 that would be another if it were divided by {other}"] |= (
                        by_the_rule(runs, other)["pnn50"] != found["pnn50"])
        if faults:
            wrong += 1
            print(f"{folder.name}: recording \"{case['name']}\": " + "; ".join(faults))

    for what, is_shown in shown.items():
        if not is_shown:
            wrong += 1
            print(f"{folder.name}: no case of the recordings in runs "
                  + ("is " if what.startswith("a recording") else "has ") + what)

    # Every run of cases/interval-measure-cases.json, taken as a recording in
    # one run, gives what is written for it there.
    alone_path = folder / "cases" / "interval-measure-cases.json"
    if alone_path.exists():
        for case in json.loads(alone_path.read_text(encoding="utf-8")).get("cases", []):
            try:
                answer = reference.measure([case["intervals"]])
                fault = apart(case["gives"], {key: answer[key] for key in case["gives"]})
            except (KeyError, TypeError):
                fault = "it could not be measured"
            if fault:
                wrong += 1
                print(f"{folder.name}: run of intervals \"{case.get('name')}\" as a recording in one run: {fault}")

    # The file is the one the reference writes: nothing in it was put in by hand.
    try:
        cases["cases"] = [reference.answer(case) for case in cases["cases"]]
        as_written = reference.written(cases) == text
    except (KeyError, TypeError):
        as_written = False
    if not as_written:
        wrong += 1
        print(f"{folder.name}: cases/recording-measure-cases.json is not as reference/reference_recording_measures.py writes it")
    several = sum(1 for case in cases["cases"]
                  if isinstance(case.get("gives"), dict) and type(case["gives"].get("runs")) is int and case["gives"]["runs"] > 1)
    print(f"{folder.name}: {len(cases['cases'])} recordings with their measures "
          f"({several} in more than one run), {wrong} wrong")
    return wrong


MEASURED = ("k", "ed50Days", "area")  # they go through exp, ln and a sum: one part in a thousand million


def check_beats_against_clock(folder):
    """The beats against the clock, when the folder has the cases."""
    path = folder / "cases" / "beats-against-clock-cases.json"
    if not path.exists():
        return 0
    text = path.read_text(encoding="utf-8")
    cases = json.loads(text)
    reference = reference_module(folder, "reference_beats_against_clock")
    largest = 65535  # two bytes, said here and not taken from the reference
    if (not isinstance(cases, dict) or cases.get("format") != "open-tests/beats-against-clock-cases"
            or type(cases.get("formatVersion")) is not int or cases["formatVersion"] != 1
            or not isinstance(cases.get("cases"), list)):
        print(f"{folder.name}: cases/beats-against-clock-cases.json is not a file of recordings with their beats "
              "against the clock, format \"open-tests/beats-against-clock-cases\", version 1")
        return 1

    def by_the_rule(connections):
        """Another way than the reference's: every interval of a connection in one row, with where each
        packet's intervals end, and the two figures as differences between two places in it."""
        clock, units, counted = fractions.Fraction(0), 0, 0
        for packets in connections:
            so_far, ends, arrivals = 0, [], []
            for packet in packets:
                if len(packet["intervals"]) == 0:
                    continue
                so_far += sum(packet["intervals"])
                ends.append(so_far)
                arrivals.append(fractions.Fraction(packet["atMs"]))
            if len(ends) >= 2:
                counted += 1
                clock += arrivals[-1] - arrivals[0]
                units += ends[-1] - ends[0]
        if not counted:
            return {"clockMs": None, "beatsMs": None}
        return {"clockMs": clock, "beatsMs": fractions.Fraction(units * 1000, 1024)}

    def apart(written, found):
        if set(written) != {"clockMs", "beatsMs"}:
            return "it does not have the two answers"
        for key in ("clockMs", "beatsMs"):
            value, worked_out = written[key], found[key]
            if worked_out is None:
                near = value is None
            else:
                near = (type(value) in (int, float)
                        and abs(fractions.Fraction(value) - fractions.Fraction(worked_out))
                        <= fractions.Fraction(1, 10 ** 9) * abs(fractions.Fraction(worked_out)))
            if not near:
                return f"{key} is {json.dumps(value)}, worked out {None if worked_out is None else float(worked_out)}"
        return None

    def well_formed(connections):
        if not isinstance(connections, list):
            return False
        for packets in connections:
            if not isinstance(packets, list):
                return False
            before = None
            for packet in packets:
                if not isinstance(packet, dict) or set(packet) != {"atMs", "intervals"}:
                    return False
                arrived, intervals = packet["atMs"], packet["intervals"]
                if type(arrived) not in (int, float) or not math.isfinite(arrived):
                    return False
                if before is not None and arrived < before:
                    return False
                before = arrived
                if not isinstance(intervals, list) or not all(
                        type(interval) is int and 0 <= interval <= largest for interval in intervals):
                    return False
        return True

    wrong, names = 0, set()
    seen = dict.fromkeys((
        "no connection", "a connection with no packet", "a connection with one packet that holds an interval",
        "a connection whose packets hold no interval",
        "a packet with no interval before the first that holds one",
        "a packet with no interval after the last that holds one",
        "a packet with no interval between two that hold one",
        "a first packet with more than one interval", "a later packet with more than one interval",
        "two connections that have a figure", "a connection that has no figure beside one that has",
        "a time that is not a whole number", "two packets at the same time",
        "beats that add up to the clock", "beats that add up to less than the clock",
        "beats that add up to more than the clock", "an interval of 0", "the longest interval",
    ), False)
    for case in cases["cases"]:
        faults = []
        if case.get("name") in names:
            faults.append("two cases have this name")
        names.add(case.get("name"))
        connections = case.get("connections")
        if set(case) != {"name", "connections", "gives"} or not isinstance(case["gives"], dict):
            faults.append("a case has its name, its connections and what they give")
        elif not well_formed(connections):
            faults.append("a connection is its packets in the order they came, each with when it arrived, a number "
                          "of milliseconds not before the one before it, and its intervals, whole numbers from 0 to 65535")
        else:
            found = by_the_rule(connections)
            for who, answer in (("the rule", found), ("the reference", reference.judge(connections))):
                fault = apart(case["gives"], answer)
                if fault:
                    faults.append(f"by {who} {fault}")
            holding = [[bool(packet["intervals"]) for packet in packets] for packets in connections]
            with_figure = sum(1 for held in holding if held.count(True) >= 2)
            seen["no connection"] |= not connections
            seen["a connection with no packet"] |= any(not packets for packets in connections)
            seen["a connection with one packet that holds an interval"] |= any(held.count(True) == 1 for held in holding)
            seen["a connection whose packets hold no interval"] |= any(held and not any(held) for held in holding)
            seen["a packet with no interval before the first that holds one"] |= any(
                any(held) and not held[0] for held in holding)
            seen["a packet with no interval after the last that holds one"] |= any(
                any(held) and not held[-1] for held in holding)
            seen["a packet with no interval between two that hold one"] |= any(
                not held[place] and any(held[:place]) and any(held[place:])
                for held in holding for place in range(len(held)))
            firsts = [next((packet for packet in packets if packet["intervals"]), None) for packets in connections]
            seen["a first packet with more than one interval"] |= any(
                first is not None and len(first["intervals"]) > 1 for first in firsts)
            seen["a later packet with more than one interval"] |= any(
                len(packet["intervals"]) > 1 and packet is not first
                for packets, first in zip(connections, firsts) for packet in packets)
            seen["two connections that have a figure"] |= with_figure >= 2
            seen["a connection that has no figure beside one that has"] |= 1 <= with_figure < len(connections)
            seen["a time that is not a whole number"] |= any(
                packet["atMs"] != int(packet["atMs"]) for packets in connections for packet in packets)
            seen["two packets at the same time"] |= any(
                one["atMs"] == other["atMs"] for packets in connections for one, other in zip(packets, packets[1:]))
            if found["clockMs"] is not None:
                seen["beats that add up to the clock"] |= found["beatsMs"] == found["clockMs"]
                seen["beats that add up to less than the clock"] |= found["beatsMs"] < found["clockMs"]
                seen["beats that add up to more than the clock"] |= found["beatsMs"] > found["clockMs"]
            every = [interval for packets in connections for packet in packets for interval in packet["intervals"]]
            seen["an interval of 0"] |= 0 in every
            seen["the longest interval"] |= largest in every
        if faults:
            wrong += 1
            print(f"{folder.name}: the beats against the clock of \"{case.get('name')}\": " + "; ".join(faults))

    for what, is_seen in seen.items():
        if not is_seen:
            wrong += 1
            print(f"{folder.name}: no recording with its beats against the clock has {what}")

    # What is not a recording is refused by the reference.
    for connections in ([[{"atMs": 1000, "intervals": [1024]}, {"atMs": 999, "intervals": [1024]}]],
                        [[{"atMs": "0", "intervals": [1024]}]], [[{"atMs": None, "intervals": [1024]}]],
                        [[{"atMs": True, "intervals": [1024]}]], [[{"atMs": float("nan"), "intervals": [1024]}]],
                        [[{"atMs": float("inf"), "intervals": [1024]}]],
                        [[{"atMs": 0, "intervals": [1024.0]}]], [[{"atMs": 0, "intervals": [-1]}]],
                        [[{"atMs": 0, "intervals": [65536]}]], [[{"atMs": 0, "intervals": [True]}]],
                        [[{"atMs": 0, "intervals": ["1024"]}]]):
        try:
            reference.judge(connections)
        except ValueError:
            continue
        wrong += 1
        print(f"{folder.name}: reference/reference_beats_against_clock.py takes {connections!r}")

    # The file is the one the reference writes: nothing in it was put in by hand.
    try:
        cases["cases"] = [reference.answer(case) for case in cases["cases"]]
        as_written = reference.written(cases) == text
    except (KeyError, TypeError, ValueError):
        as_written = False
    if not as_written:
        wrong += 1
        print(f"{folder.name}: cases/beats-against-clock-cases.json is not as reference/reference_beats_against_clock.py writes it")
    with_figure = sum(1 for case in cases["cases"]
                      if isinstance(case.get("gives"), dict) and case["gives"].get("clockMs") is not None)
    print(f"{folder.name}: {len(cases['cases'])} recordings with their beats against the clock "
          f"({with_figure} with a figure), {wrong} wrong")
    return wrong


def check_spatiotemporal_index(folder):
    """The spatiotemporal index of a set of records, when the folder has the cases."""
    path = folder / "cases" / "spatiotemporal-index-cases.json"
    if not path.exists():
        return 0
    text = path.read_text(encoding="utf-8")
    cases = json.loads(text)
    reference = reference_module(folder, "reference_spatiotemporal_index")
    # Said here and not taken from the reference.
    reasons = ("settings", "points", "first-point", "step", "order", "divisor", "records",
               "too-few-records", "record", "short-record", "value", "flat-record")
    near_enough = decimal.Decimal(1) / 10 ** 9
    if (not isinstance(cases, dict) or cases.get("format") != "open-tests/spatiotemporal-index-cases"
            or type(cases.get("formatVersion")) is not int or cases["formatVersion"] != 1
            or not isinstance(cases.get("cases"), list)):
        print(f"{folder.name}: cases/spatiotemporal-index-cases.json is not a file of sets of records, "
              "format \"open-tests/spatiotemporal-index-cases\", version 1")
        return 1

    def a_count(value, least, most):
        # A whole number however it is written: as an exact fraction it has 1 under the line.
        return (type(value) is int or (type(value) is float and math.isfinite(value)
                                       and fractions.Fraction(value).denominator == 1)) and least <= value <= most

    def refused_by_the_rule(settings, records):
        # The refusals of spec.md in the order the words give them.
        if not isinstance(settings, dict) or sorted(settings) != ["divisor", "firstPoint", "order", "points", "step"]:
            return "settings"
        if not a_count(settings["points"], 2, 10000):
            return "points"
        if not a_count(settings["firstPoint"], 1, settings["points"]):
            return "first-point"
        if not a_count(settings["step"], 1, settings["points"]):
            return "step"
        if settings["order"] != "time-first" and settings["order"] != "size-first":
            return "order"
        if settings["divisor"] != "one-less" and settings["divisor"] != "count":
            return "divisor"
        if not isinstance(records, list):
            return "records"
        if len(records) <= 1:
            return "too-few-records"
        for record in records:
            if not isinstance(record, list):
                return "record"
            if len(record) <= 1:
                return "short-record"
            if any(type(value) not in (int, float) or abs(value) > 1000000 or math.isnan(value) for value in record):
                return "value"
            if all(value == record[0] for value in record) or lost_on_its_points(settings, record):
                return "flat-record"
        return None

    def on_points_exactly(record, points):
        # A record stretched, as exact fractions. The number of points is
        # taken as the whole number it is, however it was written.
        points = fractions.Fraction(points).numerator
        exact = [fractions.Fraction(value) for value in record]
        on_points = []
        for place in range(points):
            along = fractions.Fraction(place * (len(exact) - 1), points - 1)
            before = along.numerator // along.denominator
            share = along - before
            on_points.append(exact[before] if share == 0
                             else exact[before] * (1 - share) + exact[before + 1] * share)
        return exact, on_points

    def lost_on_its_points(settings, record):
        # With the time first, a record that keeps less than a thousandth of
        # its height on its points. In exact fractions, and on the values as
        # they came: the reference looks at them moved and sized.
        if settings["order"] != "time-first":
            return False
        exact, on_points = on_points_exactly(record, settings["points"])
        return (max(on_points) - min(on_points)) * 1000 < max(exact) - min(exact)

    def index_by_the_rule(settings, records):
        # The rule of spec.md a second time and another way. The stretch, the
        # mean and the sum of squares of a record are exact fractions, and the
        # sum of squares is the squares added less the square of the sum, which
        # fractions can afford. A root has forty digits. The deviation across
        # the records is taken from the differences between every two of them
        # and never from their mean. With the size first, a record is stretched
        # as it came and the mean and the spread it had before are used after.
        points, count = fractions.Fraction(settings["points"]).numerator, len(records)
        first_point, step = (fractions.Fraction(settings[name]).numerator for name in ("firstPoint", "step"))
        less = 1 if settings["divisor"] == "one-less" else 0
        with decimal.localcontext() as context:
            context.prec = 40

            def in_digits(fraction):
                return decimal.Decimal(fraction.numerator) / decimal.Decimal(fraction.denominator)

            def mean_and_spread(values):
                total = sum(values)
                squares = sum(value * value for value in values) - total * total / len(values)
                return total / len(values), in_digits(squares / (len(values) - less)).sqrt()

            taken = [place for place in range(points) if place + 1 >= first_point
                     and (place + 1 - first_point) % step == 0]
            columns = []
            for record in records:
                exact, on_points = on_points_exactly(record, points)
                mean, own = mean_and_spread(on_points if settings["order"] == "time-first" else exact)
                columns.append([in_digits(on_points[place] - mean) / own for place in taken])
            deviations = []
            for place in range(len(taken)):
                apart_squared = sum((columns[one][place] - columns[other][place]) ** 2
                                    for one in range(count) for other in range(one + 1, count))
                deviations.append((apart_squared / (count * (count - less))).sqrt())
            return {"records": count, "deviations": deviations, "index": sum(deviations)}

    def near(written, found, times=1):
        return ((type(written) is int or (type(written) is float and math.isfinite(written)))
                and abs(decimal.Decimal(written) - found) <= near_enough * times)

    def apart(written, found):
        # Where what is written is not what is found: the count exactly, a
        # deviation to a thousand-millionth, and the index to as much for
        # each deviation it adds.
        if not isinstance(written, dict) or set(written) != {"records", "deviations", "index"}:
            return "it does not have the three answers"
        if type(written["records"]) is not int or written["records"] != found["records"]:
            return f"records is {json.dumps(written['records'])}, worked out {found['records']}"
        if not isinstance(written["deviations"], list) or len(written["deviations"]) != len(found["deviations"]):
            return f"there are not {len(found['deviations'])} deviations"
        for place, (value, worked_out) in enumerate(zip(written["deviations"], found["deviations"])):
            if not near(value, decimal.Decimal(worked_out)):
                return f"deviation {place + 1} is {json.dumps(value)}, worked out {float(worked_out)}"
        if not near(written["index"], decimal.Decimal(found["index"]), len(found["deviations"])):
            return f"index is {json.dumps(written['index'])}, worked out {float(found['index'])}"
        return None

    # What the cases have to show besides every reason and every setting.
    shown = dict.fromkeys((
        "a record that is flat only once it is stretched, refused with the time first",
        "the same records with the size first, which are not refused",
        "values that are large and close together",
        "values too small for their squares to be written",
        "a number of points, a first point and a step written with a fraction of nothing, and taken",
    ), False)
    lost_with_time_first = []
    wrong, names, refused, seen, settled, nothing = 0, set(), 0, set(), set(), 0
    for case in cases["cases"]:
        faults = []
        if not isinstance(case, dict) or not isinstance(case.get("name"), str):
            wrong += 1
            print(f"{folder.name}: a set of records has no name")
            continue
        if case["name"] in names:
            faults.append("two cases have this name")
        names.add(case["name"])
        if set(case) not in ({"name", "settings", "records", "gives"}, {"name", "settings", "records", "refused"}):
            faults.append("a case has its name, its settings, its records and what they give or why they are refused")
        else:
            reason = refused_by_the_rule(case["settings"], case["records"])
            by_reference = reference.refusal(case["settings"], case["records"])
            if by_reference != reason:
                faults.append(f"the rule says {json.dumps(reason)} and the reference {json.dumps(by_reference)}")
            elif reason:
                refused += 1
                seen.add(reason)
                if case.get("refused") != reason:
                    faults.append(f"it is refused as {json.dumps(reason)}, and the case says {json.dumps(case.get('refused'))}")
                elif reason == "flat-record" and not any(min(record) == max(record) for record in case["records"]):
                    shown["a record that is flat only once it is stretched, refused with the time first"] = True
                    lost_with_time_first.append(case["records"])
            elif "gives" not in case:
                faults.append("it is not refused")
            else:
                every = [value for record in case["records"] for value in record]
                shown["values that are large and close together"] |= (
                    min(map(abs, every)) >= 100000 and max(every) - min(every) <= 0.001)
                shown["values too small for their squares to be written"] |= 0 < max(map(abs, every)) <= 1e-200
                shown["a number of points, a first point and a step written with a fraction of nothing, and taken"] |= all(
                    type(case["settings"][name]) is float for name in ("points", "firstPoint", "step"))
                for who, answer in (("the rule", index_by_the_rule(case["settings"], case["records"])),
                                    ("the reference", reference.index(case["settings"], case["records"]))):
                    fault = apart(case["gives"], answer)
                    if fault:
                        faults.append(f"by {who} {fault}")
                if not faults:
                    settled.add((case["settings"]["order"], case["settings"]["divisor"]))
                    settled.add(tuple(case["settings"][key] for key in ("points", "firstPoint", "step")))
                    nothing += case["gives"]["index"] <= 1e-9
        if faults:
            wrong += 1
            print(f"{folder.name}: set of records \"{case['name']}\": " + "; ".join(faults))

    # Every reason has a case, and so has every way the settings can be turned.
    for reason in reasons:
        if reason not in seen:
            wrong += 1
            print(f"{folder.name}: no set of records is refused as \"{reason}\"")
    for order in ("time-first", "size-first"):
        for divisor in ("one-less", "count"):
            if (order, divisor) not in settled:
                wrong += 1
                print(f"{folder.name}: no set of records has the order \"{order}\" with the divisor \"{divisor}\"")
    if (1000, 20, 20) not in settled:
        wrong += 1
        print(f"{folder.name}: no set of records has the usual 1000 points, every twentieth from the twentieth")
    if not nothing:
        wrong += 1
        print(f"{folder.name}: no set of records has records that do not differ")
    shown["the same records with the size first, which are not refused"] = any(
        "gives" in case and case["settings"]["order"] == "size-first" and case["records"] in lost_with_time_first
        for case in cases["cases"] if isinstance(case, dict) and isinstance(case.get("settings"), dict))
    for what, seen_once in shown.items():
        if not seen_once:
            wrong += 1
            print(f"{folder.name}: no set of records has {what}")

    # The file is the one the reference writes: nothing in it was put in by hand.
    try:
        cases["cases"] = [reference.answer(case) for case in cases["cases"]]
        as_written = json.dumps(cases, indent=1, ensure_ascii=False) + "\n" == text
    except (KeyError, TypeError):
        as_written = False
    if not as_written:
        wrong += 1
        print(f"{folder.name}: cases/spatiotemporal-index-cases.json is not as "
              "reference/reference_spatiotemporal_index.py writes it")
    print(f"{folder.name}: {len(cases['cases'])} sets of records "
          f"({len(cases['cases']) - refused} with an index, {refused} refused), {wrong} wrong")
    return wrong


def check_record_cuts(folder):
    """The record between two marks, when the folder has the cases."""
    path = folder / "cases" / "record-cut-cases.json"
    if not path.exists():
        return 0
    text = path.read_text(encoding="utf-8")
    cases = json.loads(text)
    reference = reference_module(folder, "reference_record_cut")
    # Said here and not taken from the reference.
    reasons = ("settings", "values", "longest-gap", "samples", "too-few-samples", "sample", "time", "value",
               "order", "marks", "no-length", "outside", "gap", "too-close")
    a_day, a_million = 86400000, 1000000
    near_enough = fractions.Fraction(1, 10 ** 9)
    if (not isinstance(cases, dict) or cases.get("format") != "open-tests/record-cut-cases"
            or type(cases.get("formatVersion")) is not int or cases["formatVersion"] != 1
            or not isinstance(cases.get("cases"), list)):
        print(f"{folder.name}: cases/record-cut-cases.json is not a file of recordings with two marks, "
              "format \"open-tests/record-cut-cases\", version 1")
        return 1

    def a_number(value):
        return type(value) is int or (type(value) is float and math.isfinite(value))

    def between(value, least, most):
        return a_number(value) and least <= value <= most

    def refused_by_the_rule(settings, samples, start, end):
        # The refusals of spec.md in the order the words give them.
        if not isinstance(settings, dict) or sorted(settings) != ["longestGapMs", "values"]:
            return "settings"
        # A whole number however it is written: 5.0 is 5, and 5.5 is none.
        if not a_number(settings["values"]) or settings["values"] % 1 != 0 or settings["values"] < 2 or settings["values"] > 10000:
            return "values"
        if not between(settings["longestGapMs"], 0, a_day) or settings["longestGapMs"] == 0:
            return "longest-gap"
        if not isinstance(samples, list):
            return "samples"
        if len(samples) <= 1:
            return "too-few-samples"
        for place, sample in enumerate(samples):
            if not isinstance(sample, list) or len(sample) != 2:
                return "sample"
            if not between(sample[0], 0, a_day):
                return "time"
            if not between(sample[1], -a_million, a_million):
                return "value"
            if place and not samples[place - 1][0] < sample[0]:
                return "order"
        if not between(start, 0, a_day) or not between(end, 0, a_day):
            return "marks"
        if not start < end:
            return "no-length"
        if samples[0][0] > start or samples[-1][0] < end:
            return "outside"
        # A gap is looked for another way than the reference's: among the
        # samples from the last one at or before the first mark to the first
        # one at or after the second.
        first = max(place for place, sample in enumerate(samples) if sample[0] <= start)
        last = min(place for place, sample in enumerate(samples) if sample[0] >= end)
        steps = [fractions.Fraction(samples[place + 1][0]) - fractions.Fraction(samples[place][0])
                 for place in range(first, last)]
        if any(step > fractions.Fraction(settings["longestGapMs"]) for step in steps):
            return "gap"
        # And two of them closer than a hundred-thousandth of the record's length.
        if any(step * 100000 < fractions.Fraction(end) - fractions.Fraction(start) for step in steps):
            return "too-close"
        return None

    def cut_by_the_rule(settings, samples, start, end):
        # The rule of spec.md a second time and another way: every time and
        # value is an exact fraction, the two samples around a time are found
        # by walking along the recording, and a value is the two samples'
        # values weighed by how near each is.
        exact = [(fractions.Fraction(time), fractions.Fraction(value)) for time, value in samples]
        start, end = fractions.Fraction(start), fractions.Fraction(end)
        # The number of values is taken as the whole number it is, however it was written.
        values = fractions.Fraction(settings["values"]).numerator
        record, after = [], 1
        for place in range(values):
            at = start + (end - start) * fractions.Fraction(place, values - 1)
            while exact[after][0] < at:
                after += 1
            (early, low), (late, high) = exact[after - 1], exact[after]
            record.append((low * (late - at) + high * (at - early)) / (late - early))
        return {"values": record, "durationMs": end - start,
                "samples": len([time for time, _ in exact if not (time < start or time > end)])}

    def near(written, found, size):
        # To a thousand-millionth of a size, and of 1 where the size is smaller.
        return a_number(written) and abs(fractions.Fraction(written) - found) <= near_enough * max(1, size)

    def apart(written, found, size):
        # Where what is written is not what is found: the count exactly, a
        # value to a thousand-millionth of the size of the recording's
        # values, the duration to a thousand-millionth of itself.
        if not isinstance(written, dict) or set(written) != {"values", "durationMs", "samples"}:
            return "it does not have the three answers"
        if type(written["samples"]) is not int or written["samples"] != found["samples"]:
            return f"samples is {json.dumps(written['samples'])}, worked out {found['samples']}"
        if not isinstance(written["values"], list) or len(written["values"]) != len(found["values"]):
            return f"there are not {len(found['values'])} values"
        for place, (value, worked_out) in enumerate(zip(written["values"], found["values"])):
            if not near(value, fractions.Fraction(worked_out), size):
                return f"value {place + 1} is {json.dumps(value)}, worked out {float(worked_out)}"
        if not near(written["durationMs"], fractions.Fraction(found["durationMs"]), fractions.Fraction(found["durationMs"])):
            return f"durationMs is {json.dumps(written['durationMs'])}, worked out {float(found['durationMs'])}"
        return None

    parts = {"name", "settings", "samples", "startMs", "endMs"}
    # What the cases have to show besides every reason.
    shown = dict.fromkeys((
        "the usual 1000 values and 50 ms",
        "a record between two samples with none inside it",
        "a second mark on the last sample, with the last value that sample's own",
        "a record late in a day with values in the hundreds of thousands",
        "a number of values written with a fraction of nothing, and taken",
    ), False)
    wrong, names, refused, seen = 0, set(), 0, set()
    for case in cases["cases"]:
        faults = []
        if not isinstance(case, dict) or not isinstance(case.get("name"), str):
            wrong += 1
            print(f"{folder.name}: a recording with two marks has no name")
            continue
        if case["name"] in names:
            faults.append("two cases have this name")
        names.add(case["name"])
        if set(case) not in (parts | {"gives"}, parts | {"refused"}):
            faults.append("a case has its name, its settings, its samples, its two marks "
                          "and what they give or why they are refused")
        else:
            asked = (case["settings"], case["samples"], case["startMs"], case["endMs"])
            reason = refused_by_the_rule(*asked)
            by_reference = reference.refusal(*asked)
            if by_reference != reason:
                faults.append(f"the rule says {json.dumps(reason)} and the reference {json.dumps(by_reference)}")
            elif reason:
                refused += 1
                seen.add(reason)
                if case.get("refused") != reason:
                    faults.append(f"it is refused as {json.dumps(reason)}, and the case says {json.dumps(case.get('refused'))}")
            elif "gives" not in case:
                faults.append("it is not refused")
            else:
                size = max(abs(fractions.Fraction(sample[1])) for sample in case["samples"])
                for who, answer in (("the rule", cut_by_the_rule(*asked)), ("the reference", reference.cut(*asked))):
                    fault = apart(case["gives"], answer, size)
                    if fault:
                        faults.append(f"by {who} {fault}")
                if not faults:
                    last = case["samples"][-1]
                    shown["the usual 1000 values and 50 ms"] |= case["settings"] == {"values": 1000, "longestGapMs": 50}
                    shown["a record between two samples with none inside it"] |= case["gives"]["samples"] == 0
                    shown["a second mark on the last sample, with the last value that sample's own"] |= (
                        case["endMs"] == last[0] and case["gives"]["values"][-1] == last[1]
                        and last[1] != case["samples"][-2][1])
                    shown["a record late in a day with values in the hundreds of thousands"] |= (
                        case["startMs"] >= 43200000 and size >= 100000)
                    shown["a number of values written with a fraction of nothing, and taken"] |= (
                        type(case["settings"]["values"]) is float)
        if faults:
            wrong += 1
            print(f"{folder.name}: recording with two marks \"{case['name']}\": " + "; ".join(faults))

    # Every reason has a case, and so have the usual settings and a record no sample lies in.
    for reason in reasons:
        if reason not in seen:
            wrong += 1
            print(f"{folder.name}: no recording with two marks is refused as \"{reason}\"")
    for what, seen_once in shown.items():
        if not seen_once:
            wrong += 1
            print(f"{folder.name}: no recording with two marks has {what}")

    # The file is the one the reference writes: nothing in it was put in by hand.
    try:
        cases["cases"] = [reference.answer(case) for case in cases["cases"]]
        as_written = json.dumps(cases, indent=1, ensure_ascii=False) + "\n" == text
    except (KeyError, TypeError):
        as_written = False
    if not as_written:
        wrong += 1
        print(f"{folder.name}: cases/record-cut-cases.json is not as reference/reference_record_cut.py writes it")
    print(f"{folder.name}: {len(cases['cases'])} recordings with two marks "
          f"({len(cases['cases']) - refused} with a record, {refused} refused), {wrong} wrong")
    return wrong


def check_lip_openings(folder):
    """The opening of the lips in one picture, when the folder has the cases."""
    path = folder / "cases" / "lip-opening-cases.json"
    if not path.exists():
        return 0
    text = path.read_text(encoding="utf-8")
    cases = json.loads(text)
    reference = reference_module(folder, "reference_lip_opening")
    # Said here and not taken from the reference.
    reasons = ("settings", "depth", "picture", "size", "point", "no-size")
    near_enough = fractions.Fraction(1, 10 ** 9)
    if (not isinstance(cases, dict) or cases.get("format") != "open-tests/lip-opening-cases"
            or type(cases.get("formatVersion")) is not int or cases["formatVersion"] != 1
            or not isinstance(cases.get("cases"), list)):
        print(f"{folder.name}: cases/lip-opening-cases.json is not a file of pictures with four points, "
              "format \"open-tests/lip-opening-cases\", version 1")
        return 1

    def a_number(value):
        return type(value) is int or (type(value) is float and math.isfinite(value))

    def squared(settings, picture, one, other):
        # How far apart two points are, in picture elements and squared, as an
        # exact fraction: no root is taken here.
        (x, y, z), (u, v, w) = ([fractions.Fraction(number) for number in picture[name]] for name in (one, other))
        width, height = fractions.Fraction(picture["width"]), fractions.Fraction(picture["height"])
        across, down = (x - u) * width, (y - v) * height
        deep = (z - w) * width if settings["depth"] == "counted" else 0
        return across ** 2 + down ** 2 + deep ** 2

    def refused_by_the_rule(settings, picture):
        # The refusals of spec.md in the order the words give them.
        if not isinstance(settings, dict) or sorted(settings) != ["depth"]:
            return "settings"
        if not isinstance(settings["depth"], str) or settings["depth"] not in ("left-out", "counted"):
            return "depth"
        if not isinstance(picture, dict) or sorted(picture) != ["height", "left", "lower", "right", "upper", "width"]:
            return "picture"
        # A whole number however it is written: 1280.0 is 1280.
        if not a_number(picture["width"]) or picture["width"] != math.floor(picture["width"]) or picture["width"] < 1 or picture["width"] > 100000:
            return "size"
        if not a_number(picture["height"]) or picture["height"] != math.floor(picture["height"]) or picture["height"] < 1 or picture["height"] > 100000:
            return "size"
        for name in ("upper", "lower", "left", "right"):
            point = picture[name]
            if not isinstance(point, list) or len(point) != 3:
                return "point"
            if any(not a_number(number) or abs(number) > 10 for number in point):
                return "point"
        # Shorter than one picture element: its square is less than 1.
        if squared(settings, picture, "left", "right") < 1:
            return "no-size"
        return None

    def root(number):
        # The root of an exact fraction to thirty digits after the point, by whole numbers alone.
        return fractions.Fraction(math.isqrt(number.numerator * 10 ** 60 // number.denominator), 10 ** 30)

    def opening_by_the_rule(settings, picture):
        # The rule of spec.md a second time and another way: the two distances
        # squared are exact fractions, the opening is the root of one over the
        # other, and no root is divided by a root.
        lips, face = squared(settings, picture, "upper", "lower"), squared(settings, picture, "left", "right")
        return {"opening": root(lips / face), "lips": root(lips), "face": root(face)}

    def apart(written, found):
        # Where what is written is not what is found: each number to a
        # thousand-millionth, or to a thousand-millionth of itself where that is more.
        if not isinstance(written, dict) or set(written) != {"opening", "lips", "face"}:
            return "it does not have the three answers"
        for name in ("opening", "lips", "face"):
            worked_out = fractions.Fraction(found[name])
            if not a_number(written[name]) or abs(fractions.Fraction(written[name]) - worked_out) > near_enough * max(1, worked_out):
                return f"{name} is {json.dumps(written[name])}, worked out {float(worked_out)}"
        return None

    parts = {"name", "settings", "picture"}
    # What the cases have to show besides every reason.
    shown = dict.fromkeys((
        "closed lips, with an opening of 0",
        "an opening above 1",
        "a face that measures one picture element and no less",
        "a point outside the picture",
        "a width and a height written with a fraction of nothing, and taken",
    ), False)
    # A picture's openings by the depth, to see that the setting is shown to move the answer.
    by_depth = {}
    sides = set()
    wrong, names, refused, seen = 0, set(), 0, set()
    for case in cases["cases"]:
        faults = []
        if not isinstance(case, dict) or not isinstance(case.get("name"), str):
            wrong += 1
            print(f"{folder.name}: a picture with four points has no name")
            continue
        if case["name"] in names:
            faults.append("two cases have this name")
        names.add(case["name"])
        if set(case) not in (parts | {"gives"}, parts | {"refused"}):
            faults.append("a case has its name, its settings, its picture and what it gives or why it is refused")
        else:
            asked = (case["settings"], case["picture"])
            reason = refused_by_the_rule(*asked)
            by_reference = reference.refusal(*asked)
            if by_reference != reason:
                faults.append(f"the rule says {json.dumps(reason)} and the reference {json.dumps(by_reference)}")
            elif reason:
                refused += 1
                seen.add(reason)
                if case.get("refused") != reason:
                    faults.append(f"it is refused as {json.dumps(reason)}, and the case says {json.dumps(case.get('refused'))}")
            elif "gives" not in case:
                faults.append("it is not refused")
            else:
                for who, answer in (("the rule", opening_by_the_rule(*asked)), ("the reference", reference.opening(*asked))):
                    fault = apart(case["gives"], answer)
                    if fault:
                        faults.append(f"by {who} {fault}")
                if not faults:
                    picture, gives = case["picture"], case["gives"]
                    shown["closed lips, with an opening of 0"] |= gives["opening"] == 0
                    shown["an opening above 1"] |= gives["opening"] > 1
                    shown["a face that measures one picture element and no less"] |= gives["face"] == 1
                    shown["a point outside the picture"] |= any(
                        not 0 <= number <= 1 for name in ("upper", "lower", "left", "right") for number in picture[name][:2])
                    shown["a width and a height written with a fraction of nothing, and taken"] |= (
                        type(picture["width"]) is float and type(picture["height"]) is float)
                    by_depth.setdefault(json.dumps(picture, sort_keys=True), {})[case["settings"]["depth"]] = gives["opening"]
                    sides.add("wider" if picture["width"] > picture["height"] else
                              "higher" if picture["width"] < picture["height"] else "square")
        if faults:
            wrong += 1
            print(f"{folder.name}: picture with four points \"{case['name']}\": " + "; ".join(faults))

    # Every reason has a case, and so has what the cases have to show.
    for reason in reasons:
        if reason not in seen:
            wrong += 1
            print(f"{folder.name}: no picture with four points is refused as \"{reason}\"")
    shown["the same picture with the depth left out and counted, and a smaller and a larger opening for it"] = (
        any(len(both) == 2 and both["counted"] < both["left-out"] for both in by_depth.values())
        and any(len(both) == 2 and both["counted"] > both["left-out"] for both in by_depth.values()))
    shown["a picture wider than high, one higher than wide and a square one"] = sides == {"wider", "higher", "square"}
    for what, seen_once in shown.items():
        if not seen_once:
            wrong += 1
            print(f"{folder.name}: no picture with four points has {what}")

    # The file is the one the reference writes: nothing in it was put in by hand.
    try:
        cases["cases"] = [reference.answer(case) for case in cases["cases"]]
        as_written = json.dumps(cases, indent=1, ensure_ascii=False) + "\n" == text
    except (KeyError, TypeError):
        as_written = False
    if not as_written:
        wrong += 1
        print(f"{folder.name}: cases/lip-opening-cases.json is not as reference/reference_lip_opening.py writes it")
    print(f"{folder.name}: {len(cases['cases'])} pictures with four points "
          f"({len(cases['cases']) - refused} with an opening, {refused} refused), {wrong} wrong")
    return wrong


def difference(expected, found, where=""):
    """The first place where two JSON values differ, or nothing."""
    if isinstance(expected, dict) and isinstance(found, dict):
        for key in list(expected) + [key for key in found if key not in expected]:
            if key not in expected or key not in found:
                return f"{where}/{key} is only in {'what is worked out' if key in found else 'the file'}"
            if key in MEASURED and all(type(side[key]) in (int, float) for side in (expected, found)):
                if abs(expected[key] - found[key]) > 1e-9 * abs(found[key]):
                    return f"{where}/{key} is {expected[key]}, worked out {found[key]}"
            else:
                inside = difference(expected[key], found[key], f"{where}/{key}")
                if inside:
                    return inside
        return None
    if isinstance(expected, list) and isinstance(found, list):
        if len(expected) != len(found):
            return f"{where} has {len(expected)} entries, worked out {len(found)}"
        for index, pair in enumerate(zip(expected, found)):
            inside = difference(*pair, f"{where}/{index}")
            if inside:
                return inside
        return None
    if type(expected) is bool or type(found) is bool:
        same = expected is found
    else:
        same = expected == found
    return None if same else f"{where} is {json.dumps(expected)}, worked out {json.dumps(found)}"


def check_answers(folder, definitions):
    """The cases of answers to choices and the sets of points, when the folder has them."""
    path = folder / "cases" / "answer-cases.json"
    if not path.exists():
        return 0
    reference = reference_module(folder, "reference_choices")
    cases = json.loads(path.read_text(encoding="utf-8"))["cases"]
    vectors = json.loads((folder / "vectors" / "curve-vectors.json").read_text(encoding="utf-8"))["vectors"]
    wrong, names, count = 0, set(), 0

    def say(entry, text):
        nonlocal wrong
        wrong += 1
        print(f"{folder.name}: \"{entry['name']}\": {text}")

    for case in cases:
        if case["name"] in names:
            say(case, "another case has the same name")
        names.add(case["name"])
        found = difference(case["gives"], reference.play(case, definitions))
        if found:
            say(case, found)
        # What holds for every session, whatever worked it out.
        choices, results = case["gives"]["choices"], case["gives"]["results"]
        count += len(choices)
        answered = [choice["answer"] for choice in choices if "answer" in choice]
        if [answer[0].upper() for answer in answered] != list(case["answers"].replace(" ", "")):
            say(case, "the answers of the choices are not those of the case")
        if len(answered) < len(choices) - 1 or ("answer" not in choices[-1]) != (len(answered) < len(choices)):
            say(case, "only the last choice shown can be without an answer")
        if [choice["number"] for choice in choices] != list(range(1, len(choices) + 1)):
            say(case, "the choices are not numbered from 1")
        for choice in choices:
            if not 1 <= choice["soonerShown"] < choice["later"] or abs(choice["soonerShown"] - choice["sooner"]) > 0.5:
                say(case, f"choice {choice['number']} shows {choice['soonerShown']} for {choice['sooner']}")
        for result in results:
            if "order" in result and sorted(result["order"]) != list(range(1, len(result["order"]) + 1)):
                say(case, "the order does not hold every place once")
            for score in result["groups"] + [result["composite"]] if "groups" in result else [result]:
                if ("k" in score) == ("reason" in score):
                    say(case, "a score has a rate, or a reason why not, and never both")
            if "points" in result and (None in result["points"]) != ("reason" in result):
                say(case, "a part lacks its scores when it lacks a point, and only then")
    for vector in vectors:
        if vector["name"] in names:
            say(vector, "another case or set of points has the same name")
        names.add(vector["name"])
        found = difference(vector["gives"], reference.curve(vector["values"], vector["days"]))
        if found:
            say(vector, found)
    print(f"{folder.name}: {len(cases)} cases of answers ({count} choices), {len(vectors)} sets of points, {wrong} wrong")
    return wrong


def check_session_files(folder):
    """The saved sessions of sessions/ and the cases of a session file being read, when the folder has them."""
    path = folder / "cases" / "session-file-cases.json"
    if not path.exists():
        return 0
    cases = json.loads(path.read_text(encoding="utf-8"))
    _, by_format = validators(folder)
    validator = by_format["open-tests/biofeedback-session"]
    reference = reference_module(folder, "reference_session")
    close_marks = reference_module(folder, "reference_close_marks")
    measures = reference_module(folder, "reference_recording_measures")
    clock = reference_module(folder, "reference_beats_against_clock")
    protocols = {}
    for file in sorted((folder / "definitions").glob("*.json")) + sorted((folder / "examples").glob("*.json")):
        protocols[json.loads(file.read_text(encoding="utf-8"))["id"]] = file

    def intervals_of(raw):
        # The packet rule of spec.md, a second time and only for what is
        # asked here: the intervals of a packet, or None for one that is
        # refused.
        if not raw or raw[0] & 0xE0:
            return None
        before = (2 if raw[0] & 1 else 1) + (2 if raw[0] & 8 else 0)
        if len(raw) - 1 < before:
            return None
        tail = raw[1 + before:]
        if not raw[0] & 16:
            return None if tail else []
        if len(tail) % 2:
            return None
        return [tail[at] | tail[at + 1] << 8 for at in range(0, len(tail), 2)]

    def by_the_rule(session, block):
        # What spec.md says a block's outcomes are, a second time and
        # another way: the block's packets are put in groups by the
        # connection they came by, and each group is cut where a packet is
        # refused. The rules themselves are the references', each of which
        # is held to its own cases above.
        numbers = session["settings"]["faults"]
        mine = [packet for packet in session["packets"] if block["startedAtMs"] <= packet["atMs"] < block["endedAtMs"]]
        runs, spans, refused = [], [], 0
        for _, group in itertools.groupby(mine, key=lambda packet: packet["connection"]):
            run, span = [], []
            for packet in group:
                intervals = intervals_of(bytes.fromhex(packet["bytes"]))
                if intervals is None:
                    refused += 1
                    runs.append(run)
                    run = []
                else:
                    run = run + intervals
                    span.append({"atMs": packet["atMs"], "intervals": intervals})
            runs.append(run)
            spans.append(span)
        judged = [close_marks.judge(run, numbers["share"], numbers["spreads"], numbers["nearerThan"]) for run in runs]
        return {"packets": len(mine), "refused": refused, "received": sum(len(run) for run in runs),
                "markedCount": sum(one["markedCount"] for one in judged),
                "leftOutCount": sum(one["leftOutCount"] for one in judged),
                "measures": measures.measure([kept for one in judged for kept in one["runs"]]),
                "clock": clock.judge(spans)}

    def outcomes_apart(session):
        for block in session["blocks"]:
            name = reference.apart(block["outcomes"], by_the_rule(session, block))
            if name:
                return f"in the block {block['id']}, {name} is not what the rule gives"
        return None

    shown = dict.fromkeys((
        "a block with a connection lost and made again",
        "a block with a packet that is refused",
        "a block with an interval left out",
        "a block that was stopped",
        "a session with fewer blocks than its protocol",
        "a packet that belongs to no block",
        "a packet that arrives as a block begins",
        "a packet that arrives as a block ends",
        "a packet with no interval",
        "a block with no packet",
    ), False)

    def look(session):
        blocks = session["blocks"]
        for block in blocks:
            mine = [packet for packet in session["packets"] if block["startedAtMs"] <= packet["atMs"] < block["endedAtMs"]]
            outcomes = block["outcomes"]
            shown["a block with a connection lost and made again"] |= len({packet["connection"] for packet in mine}) > 1
            shown["a block with a packet that is refused"] |= outcomes["refused"] > 0
            shown["a block with an interval left out"] |= outcomes["leftOutCount"] > 0
            shown["a block that was stopped"] |= block["ended"] == "stopped"
            shown["a block with no packet"] |= not mine
            shown["a packet with no interval"] |= any(intervals_of(bytes.fromhex(packet["bytes"])) == [] for packet in mine)
        shown["a session with fewer blocks than its protocol"] |= len(blocks) < len(session["settings"]["blocks"])
        for packet in session["packets"]:
            shown["a packet that belongs to no block"] |= not any(
                block["startedAtMs"] <= packet["atMs"] < block["endedAtMs"] for block in blocks)
            shown["a packet that arrives as a block begins"] |= any(packet["atMs"] == block["startedAtMs"] for block in blocks)
            shown["a packet that arrives as a block ends"] |= any(packet["atMs"] == block["endedAtMs"] for block in blocks)

    wrong = 0
    sessions = {}
    for file in sorted((folder / "sessions").glob("*.json")):
        session = json.loads(file.read_text(encoding="utf-8"))
        sessions[file.stem] = session
        faults = [f"the schema refuses it: {error.message}" for error in list(validator.iter_errors(session))[:1]]
        if not faults:
            if reference.problems(session):
                faults.append(f"the reference finds {reference.problems(session)}")
            fault = outcomes_apart(session)
            if fault:
                faults.append(fault)
            protocol = protocols.get(session["protocol"]["id"])
            if protocol is None:
                faults.append("its protocol is not among the definitions and the examples")
            else:
                asked = json.loads(protocol.read_text(encoding="utf-8"))
                if session["protocol"]["fileSHA256"] != hashlib.sha256(protocol.read_bytes()).hexdigest():
                    faults.append(f"fileSHA256 is not that of {protocol.parent.name}/{protocol.name}")
                if session["protocol"]["version"] != asked["version"] or any(
                        session["settings"][name] != asked.get(name)
                        for name in ("condition", "bodyPosition", "sessionsPrescribed", "faults", "blocks")):
                    faults.append(f"its settings are not those of {protocol.parent.name}/{protocol.name}")
            look(session)
        for fault in faults:
            wrong += 1
            print(f"{folder.name}: sessions/{file.name}: {fault}")

    names = set()
    for case in cases["cases"]:
        faults = []
        if case["name"] in names:
            faults.append("two cases have this name")
        names.add(case["name"])
        for problem in case["problems"]:
            if problem["code"] not in cases["codes"]:
                faults.append(f"it uses the code {problem['code']}, which is not described")
        document, unreadable = build(case, sessions)
        verdict = unreadable or ("refuses" if list(validator.iter_errors(document)) else "accepts")
        if verdict != case["schema"]:
            faults.append(f"the schema {verdict}, the case says {case['schema']}")
        found = [{"code": "unreadable"}] if unreadable else reference.problems(document)
        if sorted(map(json.dumps, found)) != sorted(map(json.dumps, case["problems"])):
            faults.append(f"the reference finds {found}")
        if verdict != "accepts" and not case["problems"]:
            faults.append("it has no problems, and the schema does not accept it")
        if not case["problems"] and not faults:
            # A session that is accepted says what its packets give.
            fault = outcomes_apart(document)
            if fault:
                faults.append(fault)
            look(document)
        for fault in faults:
            wrong += 1
            print(f"{folder.name}: \"{case['name']}\": {fault}")

    for what, seen in shown.items():
        if not seen:
            wrong += 1
            print(f"{folder.name}: no session that is accepted has {what}")
    for code in cases["codes"]:
        if not any(problem["code"] == code for case in cases["cases"] for problem in case["problems"]):
            wrong += 1
            print(f"{folder.name}: no case of a session file has the problem {code}")

    refused = sum(1 for case in cases["cases"] if case["problems"])
    print(f"{folder.name}: {len(sessions)} saved sessions, {len(cases['cases'])} cases of a session file being read "
          f"({refused} to refuse, {len(cases['cases']) - refused} to accept), {wrong} wrong")
    return wrong


def validators(folder):
    """The folder's schemas: the first one, and each by the "format" it is for.
    One schema may point to another by its file name."""
    schemas = {path.name: json.loads(path.read_text(encoding="utf-8"))
               for path in sorted((folder / "schema").glob("*.schema.json"))}
    registry = Registry().with_resources(
        (name, Resource.from_contents(schema)) for name, schema in schemas.items())
    first, by_format = None, {}
    for schema in schemas.values():
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema, registry=registry)
        first = first or validator
        by_format[schema.get("properties", {}).get("format", {}).get("const")] = validator
    return first, by_format


def check(folder):
    first, by_format = validators(folder)

    def errors_in(document):
        wanted = document.get("format") if isinstance(document, dict) else None
        validator = by_format.get(wanted, first) if isinstance(wanted, str) else first
        return list(validator.iter_errors(document))

    wrong = 0

    # What a case can start from: a definition, by its id, or an example,
    # by its place ("examples/coffee-tea").
    definitions = {}
    for path in sorted((folder / "definitions").glob("*.json")) + sorted((folder / "examples").glob("*.json")):
        document = json.loads(path.read_text(encoding="utf-8"))
        if path.parent.name == "definitions":
            definitions[document["id"]] = document
        else:
            definitions[f"examples/{path.stem}"] = document
        errors = errors_in(document)
        if errors:
            wrong += 1
            print(f"{folder.name}: the schema refuses {path.parent.name}/{path.name}: {errors[0].message}")

    finder = reference_module(folder, "reference_definition")
    if finder:
        for name, document in definitions.items():
            if finder.problems(document):
                wrong += 1
                print(f"{folder.name}: the reference finds {finder.problems(document)} in {name}")

    cases = json.loads((folder / "cases" / "definition-cases.json").read_text(encoding="utf-8"))
    names = set()
    for case in cases["cases"]:
        if case["name"] in names:
            wrong += 1
            print(f"{folder.name}: two cases are named \"{case['name']}\"")
        names.add(case["name"])
        for problem in case["problems"]:
            if problem["code"] not in cases["codes"]:
                wrong += 1
                print(f"{folder.name}: \"{case['name']}\" uses the code {problem['code']}, which is not described")
        document, unreadable = build(case, definitions)
        if unreadable:
            verdict = unreadable
        else:
            verdict = "refuses" if errors_in(document) else "accepts"
        if verdict != case["schema"]:
            wrong += 1
            print(f"{folder.name}: \"{case['name']}\": the schema {verdict}, the case says {case['schema']}")
        if finder:
            found = [{"code": "unreadable"}] if unreadable else finder.problems(document)
            if sorted(map(json.dumps, found)) != sorted(map(json.dumps, case["problems"])):
                wrong += 1
                print(f"{folder.name}: \"{case['name']}\": the reference finds {found}")
        if verdict != "accepts" and not case["problems"]:
            wrong += 1
            print(f"{folder.name}: \"{case['name']}\" has no problems, and the schema does not accept it")

    refused = sum(1 for case in cases["cases"] if case["problems"])
    print(f"{folder.name}: {len(definitions)} definitions and examples, {len(cases['cases'])} cases "
          f"({refused} to refuse, {len(cases['cases']) - refused} to accept), {wrong} wrong")
    return (wrong + check_drafts(folder, definitions, errors_in) + check_sessions(folder, by_format)
            + check_touches(folder) + check_answers(folder, definitions) + check_pairing_orders(folder))


def main():
    wrong = 0
    found = 0
    for folder in sorted(ROOT.iterdir()):
        if (folder / "schema").is_dir() and (folder / "cases").is_dir():
            found += 1
            wrong += check(folder)
        if folder.is_dir():
            wrong += check_heart_rate_packets(folder)
            wrong += check_interval_measures(folder)
            wrong += check_interval_marks(folder)
            wrong += check_pace_marks(folder)
            wrong += check_close_marks(folder)
            wrong += check_recording_measures(folder)
            wrong += check_beats_against_clock(folder)
            wrong += check_session_files(folder)
            wrong += check_lip_openings(folder)
            wrong += check_record_cuts(folder)
            wrong += check_spatiotemporal_index(folder)
    if not found:
        print("No test folder has both schema/ and cases/.")
        return 1
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
