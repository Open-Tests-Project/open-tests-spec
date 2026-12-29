#!/usr/bin/env python3
"""Reference implementation of the pairing order `byParticipant`.

It is written apart from any app, from the description in spec.md ("Sides
and pairing order"): which pairing a session shows first, worked out from
the participant code alone, so that a participant has the same order in
every session and anyone can work it out again from the saved data.
cases/pairing-order-cases.json holds codes with their order.

    python3 reference_pairing.py P-01
"""
import hashlib
import sys
import unicodedata

# What spec.md calls a line break; a space is a tab, a space separator or a
# zero-width space. Python's own strip() draws the line elsewhere.
LINE_BREAKS = "\n\x0b\x0c\r\x85\u2028\u2029"


def around(character):
    """Whether this is one of the spaces and line breaks a code is saved without."""
    return character in "\t\u200b" + LINE_BREAKS or unicodedata.category(character) == "Zs"


def as_saved(typed):
    """A code as an app saves it: without the spaces and line breaks around it."""
    start, end = 0, len(typed)
    while start < end and around(typed[start]):
        start += 1
    while end > start and around(typed[end - 1]):
        end -= 1
    return typed[start:end]


def reference_first(participant):
    """Whether the reference pairing comes first: True or False, or None for
    an empty code, where the order is drawn as with `random`.

    The code is taken as it is saved, without the spaces and line breaks
    around it, in Unicode's normalization form C. A code whose last code
    point is one of the digits 0 to 9 has the reference pairing first when
    that digit is odd, so codes numbered one after the other take turns. Any
    other code is decided by the SHA-256 of its UTF-8 bytes: an even first
    byte puts the reference pairing first.
    """
    code = unicodedata.normalize("NFC", as_saved(participant))
    if not code:
        return None
    if code[-1] in "0123456789":
        return int(code[-1]) % 2 == 1
    return hashlib.sha256(code.encode("utf-8")).digest()[0] % 2 == 0


def main(argv):
    if len(argv) != 2:
        sys.exit("usage: reference_pairing.py <participant code>")
    print({True: "referenceFirst", False: "referenceLast", None: "random"}[reference_first(argv[1])])


if __name__ == "__main__":
    main(sys.argv)
