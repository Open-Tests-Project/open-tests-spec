#!/usr/bin/env python3
"""Reference implementation of the beats against the clock.

It is written apart from any app, from the description in spec.md ("The
beats against the clock"). No rule looks for a packet that was lost while
the connection held. One figure is kept beside every recording instead: how
long the intervals add up to, against how long the clock says it was. It
takes the packets that hold an interval, from the first of a connection to
the last; the clock is the time between the arrival of those two, and the
beats are the intervals of all of them but the first. A recording of
several connections adds up the clocks and adds up the beats.
cases/beats-against-clock-cases.json holds recordings and what this
reference makes of them.

    python3 reference_beats_against_clock.py beats-against-clock-cases.json

prints the file with "gives" worked out again for every case, which is how a
new case gets its answer.

Its home is the folder biofeedback/reference/ of the shared repository.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reference_interval_marks as marks_rule  # noqa: E402

UNITS_A_SECOND = 1024
LARGEST_INTERVAL = 65535  # two bytes


def checked(connections):
    """The connections as given, or a ValueError that says what is wrong with them."""
    for packets in connections:
        before = None
        for packet in packets:
            arrived = packet["atMs"]
            if type(arrived) not in (int, float) or not math.isfinite(arrived):
                raise ValueError("a packet arrived at a number of milliseconds")
            if before is not None and arrived < before:
                raise ValueError("a packet does not arrive before the one before it")
            before = arrived
            for interval in packet["intervals"]:
                if type(interval) is not int or not 0 <= interval <= LARGEST_INTERVAL:
                    raise ValueError("an interval is a whole number from 0 to 65535, as a sensor sends it")
    return connections


def of_connection(packets):
    """The clock in milliseconds and the beats in units, or None when two packets do not hold an interval."""
    with_beats = [packet for packet in packets if packet["intervals"]]
    if len(with_beats) < 2:
        return None
    clock = with_beats[-1]["atMs"] - with_beats[0]["atMs"]
    units = sum(sum(packet["intervals"]) for packet in with_beats[1:])
    return clock, units


def judge(connections):
    """What a recording gives: its connections in their order, each its packets in theirs."""
    figures = [figure for figure in map(of_connection, checked(connections)) if figure is not None]
    if not figures:
        return {"clockMs": None, "beatsMs": None}
    clock, units = 0, 0
    for of_one, units_of_one in figures:
        clock += of_one
        units += units_of_one
    return {"clockMs": clock, "beatsMs": units * 1000 / UNITS_A_SECOND}


def answer(case):
    """A case with its answer worked out again."""
    return {"name": case["name"], "connections": case["connections"], "gives": judge(case["connections"])}


def written(cases):
    """The file of cases as it is kept: one packet on one line."""
    def rows(value, depth):
        inside = " " * (depth + 1)
        if isinstance(value, dict) and "atMs" not in value:
            parts = [f"{inside}{json.dumps(key)}: {rows(item, depth + 1)}" for key, item in value.items()]
            return "{\n" + ",\n".join(parts) + "\n" + " " * depth + "}"
        if isinstance(value, list) and any(isinstance(item, (dict, list, str)) for item in value):
            return "[\n" + ",\n".join(inside + rows(item, depth + 1) for item in value) + "\n" + " " * depth + "]"
        return json.dumps(value, ensure_ascii=False)
    return rows(cases, 0) + "\n"


def main(arguments):
    if len(arguments) != 2:
        print(__doc__)
        return 2
    with open(arguments[1], encoding="utf-8") as file:
        cases = json.load(file)
    cases["cases"] = [answer(case) for case in cases["cases"]]
    sys.stdout.write(written(cases))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
