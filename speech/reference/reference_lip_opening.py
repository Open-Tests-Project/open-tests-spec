#!/usr/bin/env python3
"""Reference implementation of the opening of the lips in one picture.

It is written apart from any app, from the description in spec.md ("The
opening of the lips in one picture"). A picture is its width and height in
picture elements and four points of a face, as a program that follows faces
gives them: one on the upper lip, one on the lower lip, and two that do not
move when a person speaks, which are the measure of the face. The opening
is how far apart the two lip points are, in measures of the face.
cases/lip-opening-cases.json holds pictures and what this reference makes
of them, or why it refuses them; an implementation gives the same to within
a thousand-millionth, or a thousand-millionth of the number itself where
that is more.

    python3 reference_lip_opening.py lip-opening-cases.json

prints the file with "gives" or "refused" worked out again for every case,
which is how a new case gets its answer.

Its home is the folder speech/reference/ of the shared repository.
"""
import json
import math
import sys

SETTINGS = ("depth",)
DEPTHS = ("left-out", "counted")
PARTS = ("width", "height", "upper", "lower", "left", "right")
POINTS = ("upper", "lower", "left", "right")
LARGEST = 100000  # no picture is wider or higher than this, in picture elements
FURTHEST = 10     # no number of a point is further from zero than this
SMALLEST = 1      # a measure of the face shorter than this, in picture elements, is none


def whole(value):
    """Whether a value is a whole number, however it is written: 10 and 10.0
    are the same number. True and false are not numbers."""
    return type(value) is int or (type(value) is float and value.is_integer())


def a_point(value):
    """Whether a value is a point: three numbers; true and false are not numbers."""
    return (isinstance(value, list) and len(value) == 3
            and all(type(one) in (int, float) and -FURTHEST <= one <= FURTHEST for one in value))


def refusal(settings, picture):
    """Why the settings or the picture are refused, or None when they are not."""
    if not isinstance(settings, dict) or set(settings) != set(SETTINGS):
        return "settings"
    if settings["depth"] not in DEPTHS:
        return "depth"
    if not isinstance(picture, dict) or set(picture) != set(PARTS):
        return "picture"
    for side in ("width", "height"):
        if not whole(picture[side]) or not 1 <= picture[side] <= LARGEST:
            return "size"
    for name in POINTS:
        if not a_point(picture[name]):
            return "point"
    if apart(settings, picture, "left", "right") < SMALLEST:
        return "no-size"
    return None


def apart(settings, picture, one, other):
    """How far apart two points of a picture are, in picture elements.

    One number is taken from the other before anything is multiplied: two
    points that are close keep the digits of what lies between them. The
    depth is in the measure of the width, as the one across is.
    """
    here, there = picture[one], picture[other]
    across = (here[0] - there[0]) * picture["width"]
    down = (here[1] - there[1]) * picture["height"]
    deep = (here[2] - there[2]) * picture["width"] if settings["depth"] == "counted" else 0.0
    return math.hypot(across, down, deep)


def opening(settings, picture):
    """What a picture gives. It is to be called when nothing is refused."""
    lips = apart(settings, picture, "upper", "lower")
    face = apart(settings, picture, "left", "right")
    return {"opening": lips / face, "lips": lips, "face": face}


def answer(case):
    """A case with its answer worked out again."""
    worked = {"name": case["name"], "settings": case["settings"], "picture": case["picture"]}
    reason = refusal(case["settings"], case["picture"])
    if reason:
        worked["refused"] = reason
    else:
        worked["gives"] = opening(case["settings"], case["picture"])
    return worked


def main(arguments):
    if len(arguments) != 2:
        print(__doc__)
        return 2
    with open(arguments[1], encoding="utf-8") as file:
        cases = json.load(file)
    cases["cases"] = [answer(case) for case in cases["cases"]]
    print(json.dumps(cases, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
