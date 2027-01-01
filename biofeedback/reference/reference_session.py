#!/usr/bin/env python3
"""Reference reading of a saved biofeedback session.

It is written apart from any app, from the description in spec.md ("The
session file"). It works out again what each block's packets give, with the
references of the rules, and finds everything that does not hold together
in a session file. The codes, and what each one means, are listed in
cases/session-file-cases.json.

    python3 reference_session.py FILE

A draft, as the format is.
"""
import importlib.util
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reference_beats_against_clock as clock_rule   # noqa: E402
import reference_close_marks as close_rule           # noqa: E402
import reference_heart_rate_packet as packet_rule    # noqa: E402
import reference_recording_measures as recording_rule  # noqa: E402


def beside(name):
    """A module of this folder, read from its file. Other tests have a reference_definition of their own, and
    Python keeps one module to a name: this one is kept under a name no other has."""
    spec = importlib.util.spec_from_file_location(f"biofeedback_{name}", Path(__file__).resolve().with_name(f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


protocol_rule = beside("reference_definition")

FORMAT = "open-tests/biofeedback-session"
MEASURES = ("sdnnMs", "rmssdMs", "pnn50", "clockMs", "beatsMs")  # the ones that are not counts
UUID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")
MOMENT = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{3}Z")
SHA256 = re.compile(r"[0-9a-f]{64}")
EVENTS = ("hidden", "shown", "screen-kept", "screen-not-kept")
SESSIONS = (1, 1000)
AS_CLOSE_AS = 1e-9  # of the number itself: two ways of adding the same numbers up differ by less


class Unreadable(Exception):
    pass


def need(condition):
    if not condition:
        raise Unreadable


def of_kind(value, kind):
    need(isinstance(value, kind) and not isinstance(value, bool))
    return value


def time(value):
    need(isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0)
    return value


def whole(value):
    need(isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value == value // 1)
    return int(value)


def field(table, name):
    need(isinstance(table, dict) and name in table)
    return table[name]


def written_as(value, pattern):
    need(isinstance(value, str) and pattern.fullmatch(value) is not None)
    return value


def text_or_none(value):
    need(value is None or isinstance(value, str))
    return value


def bytes_of(text):
    of_kind(text, str)
    parts = text.split(" ") if text else []
    need(all(len(part) == 2 and all(digit in "0123456789ABCDEF" for digit in part) for part in parts))
    return bytes(int(part, 16) for part in parts)


def as_a_protocol(session):
    """The settings of a session as the protocol file they were copied from, for the protocol's own check."""
    settings = field(session, "settings")
    protocol = field(session, "protocol")
    return {"format": protocol_rule.FORMAT, "formatVersion": 1,
            "id": field(protocol, "id"), "version": field(protocol, "version"),
            "name": {"en": "the protocol of a session"}, "license": "", "sources": [],
            "condition": field(settings, "condition"), "bodyPosition": field(settings, "bodyPosition"),
            "sessionsPrescribed": field(settings, "sessionsPrescribed"),
            "faults": field(settings, "faults"), "blocks": field(settings, "blocks")}


def read(session):
    """What the check needs of a session, or Unreadable when a field is missing or of the wrong kind."""
    need(isinstance(session, dict))
    written_as(field(session, "id"), UUID)
    written_as(field(session, "startedAt"), MOMENT)
    written_as(field(session, "finishedAt"), MOMENT)
    written_as(field(field(session, "protocol"), "fileSHA256"), SHA256)
    for name in ("name", "manufacturer", "model", "firmware"):
        text_or_none(field(field(session, "sensor"), name))
    environment = field(session, "environment")
    need(of_kind(field(environment, "app"), str) != "" and of_kind(field(environment, "appVersion"), str) != "")
    text_or_none(field(environment, "userAgent"))
    for row in of_kind(field(session, "connections"), list):
        battery = row.get("batteryPercent") if isinstance(row, dict) else None
        need(battery is None or 0 <= whole(battery) <= 100)
    connections = [{"number": whole(field(row, "number")), "connectedAtMs": time(field(row, "connectedAtMs")),
                    "lostAtMs": None if field(row, "lostAtMs") is None else time(row["lostAtMs"])}
                   for row in of_kind(field(session, "connections"), list)]
    packets = [{"atMs": time(field(row, "atMs")), "connection": whole(field(row, "connection")),
                "bytes": bytes_of(field(row, "bytes"))}
               for row in of_kind(field(session, "packets"), list)]
    blocks = []
    for row in of_kind(field(session, "blocks"), list):
        outcomes = of_kind(field(row, "outcomes"), dict)
        need(isinstance(field(outcomes, "measures"), dict) and isinstance(field(outcomes, "clock"), dict))
        phases = [{"breath": whole(field(phase, "breath")), "phase": of_kind(field(phase, "phase"), str),
                   "drawnAtMs": time(field(phase, "drawnAtMs"))}
                  for phase in of_kind(row.get("phases", []), list)]
        blocks.append({"id": of_kind(field(row, "id"), str), "kind": of_kind(field(row, "kind"), str),
                       "startedAtMs": time(field(row, "startedAtMs")), "endedAtMs": time(field(row, "endedAtMs")),
                       "ended": of_kind(field(row, "ended"), str), "phases": phases, "outcomes": outcomes})
    need(blocks and all(block["ended"] in ("finished", "stopped") and block["id"] != "" for block in blocks))
    need(all(packet["connection"] >= 1 for packet in packets))
    need(all(phase["phase"] in ("in", "out") for block in blocks for phase in block["phases"]))
    for event in of_kind(field(session, "events"), list):
        time(field(event, "atMs"))
        need(field(event, "kind") in EVENTS)
    faults = field(field(session, "settings"), "faults")
    return {"participant": of_kind(field(session, "participant"), str), "sessionNumber": whole(field(session, "sessionNumber")),
            "connections": connections, "packets": packets, "blocks": blocks,
            "asked": field(field(session, "settings"), "blocks"),
            "numbers": {name: field(faults, name) for name in ("share", "spreads", "nearerThan")}}


def of_block(packets, block, numbers):
    """What the rules give for the packets that arrived while a block ran: from its start, and before its end."""
    runs, spans, count, refused = [[]], [[]], 0, 0
    connection = None
    for packet in packets:
        if not block["startedAtMs"] <= packet["atMs"] < block["endedAtMs"]:
            continue
        count += 1
        if connection is not None and packet["connection"] != connection:
            # The connection was lost and made again: what comes after does not follow what came before.
            runs.append([])
            spans.append([])
        connection = packet["connection"]
        answer = packet_rule.read_packet(packet["bytes"])
        if "refused" in answer:
            # It may have brought beats: the run ends. It holds no interval for the clock.
            refused += 1
            runs.append([])
            continue
        intervals = answer["gives"]["intervals"]
        runs[-1] += intervals
        spans[-1].append({"atMs": packet["atMs"], "intervals": intervals})

    kept, marked, left_out = [], 0, 0
    for run in runs:
        judged = close_rule.judge(run, numbers["share"], numbers["spreads"], numbers["nearerThan"])
        kept += judged["runs"]
        marked += judged["markedCount"]
        left_out += judged["leftOutCount"]
    return {"packets": count, "refused": refused, "received": sum(len(run) for run in runs),
            "markedCount": marked, "leftOutCount": left_out,
            "measures": recording_rule.measure(kept), "clock": clock_rule.judge(spans)}


def outcomes(session):
    """The outcomes of every block of a session, worked out from its packets."""
    held = read(session)
    return [of_block(held["packets"], block, held["numbers"]) for block in held["blocks"]]


def same(written, found):
    """Whether a written answer is the one worked out: a count exactly, a measure as close as two sums can be."""
    if type(found) is float:
        return (isinstance(written, (int, float)) and not isinstance(written, bool)
                and abs(written - found) <= AS_CLOSE_AS * abs(found))
    if found is None:
        return written is None
    # A count: a whole number, which may be written with a fraction of zero.
    return isinstance(written, (int, float)) and not isinstance(written, bool) and written == found


def apart(written, found):
    """The first answer of a block's outcomes that is not the one worked out, or None."""
    flat = lambda answers: {**{name: value for name, value in answers.items() if name not in ("measures", "clock")},  # noqa: E731
                            **answers["measures"], **answers["clock"]}
    written, found = flat(written), flat(found)
    for name, value in found.items():
        if name not in written or not same(written[name], value):
            return name
    return None


def problems(session):
    """Everything that does not hold together in a session file, each with its code; none when it is accepted."""
    if not isinstance(session, dict) or "format" not in session or "formatVersion" not in session:
        return [{"code": "unreadable"}]
    version = session["formatVersion"]
    if not isinstance(session["format"], str) or not isinstance(version, (int, float)) or isinstance(version, bool):
        return [{"code": "unreadable"}]
    if session["format"] != FORMAT:
        return [{"code": "notABiofeedbackSession", "format": session["format"]}]
    if version != 1:
        return [{"code": "unsupportedVersion", "version": version}]
    try:
        held = read(session)
        in_the_settings = protocol_rule.problems(as_a_protocol(session))
    except Unreadable:
        return [{"code": "unreadable"}]
    if in_the_settings:
        return [{"code": "settingsRefused", "problems": in_the_settings}]

    found = []
    if protocol_rule.blank(held["participant"]):
        found.append({"code": "missingParticipant"})
    if not SESSIONS[0] <= held["sessionNumber"] <= SESSIONS[1]:
        found.append({"code": "sessionNumberOutOfRange", "sessionNumber": held["sessionNumber"]})
    # The connections are numbered from 1, and one is lost before the next is made.
    ended = 0
    for place, connection in enumerate(held["connections"]):
        lost = connection["lostAtMs"]
        last = place == len(held["connections"]) - 1
        if (connection["number"] != place + 1 or connection["connectedAtMs"] < ended
                or (lost is None and not last) or (lost is not None and lost < connection["connectedAtMs"])):
            found.append({"code": "connectionsOutOfOrder", "connection": connection["number"]})
            break
        ended = lost if lost is not None else ended
    by_number = {connection["number"]: connection for connection in held["connections"]}

    before = 0
    for place, packet in enumerate(held["packets"]):
        if packet["atMs"] < before:
            found.append({"code": "packetsOutOfOrder", "packet": place})
            break
        before = packet["atMs"]
    for place, packet in enumerate(held["packets"]):
        connection = by_number.get(packet["connection"])
        if connection is None:
            found.append({"code": "unknownConnection", "packet": place})
            break
        if packet["atMs"] < connection["connectedAtMs"] or (
                connection["lostAtMs"] is not None and packet["atMs"] > connection["lostAtMs"]):
            found.append({"code": "packetOutsideItsConnection", "packet": place})
            break

    # The blocks that were run are the protocol's first ones, in its order,
    # one after the other, and none follows one that was stopped.
    asked = [(block["id"], block["kind"]) for block in held["asked"]]
    run = [(block["id"], block["kind"]) for block in held["blocks"]]
    if run != asked[:len(run)]:
        found.append({"code": "blocksNotOfTheProtocol"})
    ended, stopped = 0, False
    for block in held["blocks"]:
        if stopped:
            found.append({"code": "blockAfterAStoppedOne", "block": block["id"]})
            break
        if block["startedAtMs"] < ended or block["endedAtMs"] < block["startedAtMs"]:
            found.append({"code": "blockTimesOutOfOrder", "block": block["id"]})
            break
        ended, stopped = block["endedAtMs"], block["ended"] == "stopped"

    for block in held["blocks"]:
        phases = block["phases"]
        if block["kind"] != "paced":
            if phases:
                found.append({"code": "phasesInARest", "block": block["id"]})
            continue
        # The breaths are counted from 1, a breath in comes before its breath out, and each phase is later in
        # the block than the one before, drawn after it and inside the block. A phase that was not drawn, the
        # page being out of sight, is not written: a phase may be missing, and none is there twice.
        turns = [(phase["breath"], ("in", "out").index(phase["phase"])) for phase in phases]
        in_order = all(breath >= 1 for breath, _ in turns) and all(earlier < later for earlier, later in zip(turns, turns[1:]))
        in_time = all(block["startedAtMs"] <= phase["drawnAtMs"] <= block["endedAtMs"] for phase in phases) and all(
            earlier["drawnAtMs"] <= later["drawnAtMs"] for earlier, later in zip(phases, phases[1:]))
        if not in_order or not in_time:
            found.append({"code": "phasesOutOfOrder", "block": block["id"]})

    if not found:
        for block in held["blocks"]:
            answer = apart(block["outcomes"], of_block(held["packets"], block, held["numbers"]))
            if answer:
                found.append({"code": "outcomesNotAsWorkedOut", "block": block["id"], "answer": answer})
    return found


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    try:
        with open(argv[1], encoding="utf-8") as file:
            session = json.load(file)
        found = problems(session)
    except ValueError:
        found = [{"code": "unreadable"}]
    for problem in found:
        print(json.dumps(problem, ensure_ascii=False))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
