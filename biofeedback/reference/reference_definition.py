#!/usr/bin/env python3
"""Reference check of a biofeedback protocol file.

It is written apart from any app, from the description in spec.md ("The
protocol file"), and finds everything an app has to find wrong in a
protocol file. The codes, and what each one means, are listed in
cases/definition-cases.json.

    python3 reference_definition.py FILE

A draft, as the format is.
"""
import json
import sys
import unicodedata

FORMAT = "open-tests/biofeedback-protocol"
CONDITIONS = ("pacer-only",)
BODY_POSITIONS = ("sitting", "reclining", "lying", "standing")
KINDS = ("rest", "paced")
WAYS_GIVEN = ("sight",)
SECONDS = (10, 3600)          # of a block
BREATH_MS = (1000, 30000)     # of a breath in, and of a breath out
SESSIONS = (1, 1000)
MOST_BLOCKS = 100
FAULT_NUMBERS = {"share": (1, 100), "spreads": (1, 100), "nearerThan": (1, 1000)}


class Unreadable(Exception):
    pass


def is_space(character):
    return character in "\t\u200b" or unicodedata.category(character) == "Zs"


def blank(text):
    """Nothing but spaces."""
    return all(is_space(character) for character in text)


def same_name(name):
    """What two ids are compared by: an accented letter stored as one character or as a letter and its accent is the same."""
    return unicodedata.normalize("NFC", name)


def need(condition):
    if not condition:
        raise Unreadable


def text(value):
    need(isinstance(value, str))
    return value


def table(value):
    need(isinstance(value, dict))
    return value


def rows(value):
    need(isinstance(value, list))
    return value


def whole(value):
    """A whole number; 300.0 is one too."""
    need(isinstance(value, (int, float)) and not isinstance(value, bool) and value == value // 1)
    return int(value)


def field(document, name):
    need(name in document)
    return document[name]


def read_block(value):
    table(value)
    block = {"id": text(field(value, "id")), "kind": text(field(value, "kind")), "seconds": whole(field(value, "seconds")),
             "pacer": None}
    if value.get("label") is not None:
        text(value["label"])
    block["misplaced"] = None
    if block["kind"] == "paced":
        if value.get("pacer") is None:
            block["misplaced"] = "pacedWithoutPacer"
            return block
        pacer = table(value["pacer"])
        block["pacer"] = {"inMs": whole(field(pacer, "inMs")), "outMs": whole(field(pacer, "outMs")),
                          "given": text(field(pacer, "given"))}
    elif block["kind"] == "rest" and "pacer" in value:
        block["misplaced"] = "restWithPacer"
    return block


def read(document):
    """What the check needs of a file, or Unreadable when a field is missing or of the wrong kind."""
    table(document)
    names = table(field(document, "name"))
    for name in names.values():
        text(name)
    text(field(document, "license"))
    for source in rows(field(document, "sources")):
        text(source)
    faults = table(field(document, "faults"))
    prescribed = document.get("sessionsPrescribed")
    return {
        "id": text(field(document, "id")),
        "version": text(field(document, "version")),
        "names": names,
        "condition": text(field(document, "condition")),
        "bodyPosition": text(field(document, "bodyPosition")),
        "sessionsPrescribed": None if prescribed is None else whole(prescribed),
        "faults": {number: whole(field(faults, number)) for number in FAULT_NUMBERS},
        "blocks": [read_block(block) for block in rows(field(document, "blocks"))],
    }


def within(value, limits):
    return limits[0] <= value <= limits[1]


def block_problems(block):
    found, name = [], block["id"]
    if block["kind"] not in KINDS:
        return [{"code": "unknownKind", "block": name, "kind": block["kind"]}]
    if not within(block["seconds"], SECONDS):
        found.append({"code": "secondsOutOfRange", "block": name, "seconds": block["seconds"]})
    if block["misplaced"]:
        found.append({"code": block["misplaced"], "block": name})
    pacer = block["pacer"]
    if pacer is None:
        return found
    if pacer["given"] not in WAYS_GIVEN:
        found.append({"code": "unknownWayGiven", "block": name, "given": pacer["given"]})
    timed = True
    for part in ("inMs", "outMs"):
        if not within(pacer[part], BREATH_MS):
            found.append({"code": "breathOutOfRange", "block": name, "part": part, "ms": pacer[part]})
            timed = False
    if timed and within(block["seconds"], SECONDS) and block["seconds"] * 1000 < pacer["inMs"] + pacer["outMs"]:
        found.append({"code": "shorterThanABreath", "block": name})
    return found


def problems(document):
    """Everything wrong with a protocol file, each with its code; none when an app accepts it."""
    if not isinstance(document, dict) or "format" not in document or "formatVersion" not in document:
        return [{"code": "unreadable"}]
    version = document["formatVersion"]
    if not isinstance(document["format"], str) or not isinstance(version, (int, float)) or isinstance(version, bool):
        return [{"code": "unreadable"}]
    if document["format"] != FORMAT:
        return [{"code": "notABiofeedbackProtocol", "format": document["format"]}]
    if version != 1:
        return [{"code": "unsupportedVersion", "version": version}]
    try:
        protocol = read(document)
    except Unreadable:
        return [{"code": "unreadable"}]

    found = []
    if blank(protocol["id"]):
        found.append({"code": "missingID"})
    if blank(protocol["version"]):
        found.append({"code": "missingVersion"})
    if not protocol["names"]:
        found.append({"code": "missingName"})
    for language, name in protocol["names"].items():
        if blank(name):
            found.append({"code": "missingName", "language": language})
    if protocol["condition"] not in CONDITIONS:
        found.append({"code": "unknownCondition", "condition": protocol["condition"]})
    if protocol["bodyPosition"] not in BODY_POSITIONS:
        found.append({"code": "unknownBodyPosition", "bodyPosition": protocol["bodyPosition"]})
    if protocol["sessionsPrescribed"] is not None and not within(protocol["sessionsPrescribed"], SESSIONS):
        found.append({"code": "sessionsOutOfRange", "sessions": protocol["sessionsPrescribed"]})
    for number, limits in FAULT_NUMBERS.items():
        if not within(protocol["faults"][number], limits):
            found.append({"code": "faultNumberOutOfRange", "number": number, "value": protocol["faults"][number]})

    if not protocol["blocks"]:
        found.append({"code": "noBlocks"})
    if len(protocol["blocks"]) > MOST_BLOCKS:
        found.append({"code": "tooManyBlocks", "blocks": len(protocol["blocks"])})
    seen = set()
    for block in protocol["blocks"]:
        if blank(block["id"]):
            found.append({"code": "missingBlockID"})
        elif same_name(block["id"]) in seen:
            found.append({"code": "repeatedBlock", "block": block["id"]})
        seen.add(same_name(block["id"]))
        found += block_problems(block)
    return found


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    try:
        with open(argv[1], encoding="utf-8") as file:
            document = json.load(file)
        found = problems(document)
    except ValueError:
        found = [{"code": "unreadable"}]
    for problem in found:
        print(json.dumps(problem, ensure_ascii=False))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
