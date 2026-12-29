#!/usr/bin/env python3
"""Reference implementation of how a heart-rate packet is read.

It is written apart from any app, from the description in spec.md ("The
heart-rate packet"), and turns the bytes a heart-rate sensor sends into the
heart rate, the contact with the skin, the energy spent and the times
between beats, or into the reason the packet is refused. Every
implementation must give the same, number for number:
cases/heart-rate-packet-cases.json holds packets and what this reference
makes of them.

    python3 reference_heart_rate_packet.py heart-rate-packet-cases.json

prints the file with "gives" or "refused" worked out again for every case,
which is how a new case gets its answer.

Its home is the folder biofeedback/reference/ of the shared repository.
"""
import json
import sys

TWO_BYTE_RATE = 1
CONTACT_NOW = 2
CONTACT_KNOWN = 4
ENERGY = 8
INTERVALS = 16
NOT_IN_USE = 32 | 64 | 128

REASONS = ("empty", "reserved-flags", "cut-short", "unexpected-bytes")
CONTACTS = ("not-supported", "not-detected", "detected")


def from_hex(text):
    """The bytes of a packet written as in the cases: "10 3C 00 04"."""
    return bytes(int(pair, 16) for pair in text.split())


def interval_ms(value):
    """An interval of 1/1024 of a second in milliseconds, exactly."""
    return value * 125 / 128


def read_packet(packet):
    """{"gives": {...}} for a packet that can be read, {"refused": reason} for one that cannot."""
    if len(packet) == 0:
        return {"refused": "empty"}
    flags = packet[0]
    if flags & NOT_IN_USE:
        return {"refused": "reserved-flags"}

    at = 1
    rate_bytes = 2 if flags & TWO_BYTE_RATE else 1
    if at + rate_bytes > len(packet):
        return {"refused": "cut-short"}
    heart_rate = int.from_bytes(packet[at:at + rate_bytes], "little")
    at += rate_bytes

    if not flags & CONTACT_KNOWN:
        contact = "not-supported"
    elif flags & CONTACT_NOW:
        contact = "detected"
    else:
        contact = "not-detected"

    energy = None
    if flags & ENERGY:
        if at + 2 > len(packet):
            return {"refused": "cut-short"}
        energy = int.from_bytes(packet[at:at + 2], "little")
        at += 2

    left = len(packet) - at
    intervals = []
    if flags & INTERVALS:
        if left % 2:
            return {"refused": "cut-short"}
        intervals = [int.from_bytes(packet[here:here + 2], "little") for here in range(at, len(packet), 2)]
    elif left:
        return {"refused": "unexpected-bytes"}

    return {"gives": {
        "heartRate": heart_rate,
        "contact": contact,
        "energyExpended": energy,
        "intervals": intervals,
        "intervalsMs": [interval_ms(value) for value in intervals],
    }}


def read(case):
    """A case with its answer worked out again."""
    answered = {"name": case["name"], "bytes": case["bytes"]}
    answered.update(read_packet(from_hex(case["bytes"])))
    return answered


def main(arguments):
    if len(arguments) != 2:
        print(__doc__)
        return 2
    with open(arguments[1], encoding="utf-8") as file:
        cases = json.load(file)
    cases["cases"] = [read(case) for case in cases["cases"]]
    print(json.dumps(cases, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
