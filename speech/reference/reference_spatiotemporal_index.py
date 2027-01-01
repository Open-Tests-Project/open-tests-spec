#!/usr/bin/env python3
"""Reference implementation of the spatiotemporal index of a set of records.

It is written apart from any app, from the description in spec.md ("The
index of a set of records"). A record is one repetition of the same phrase,
as the values of one movement or of the loudness of the voice, already cut
from its start to its end. Every record is stretched to the same number of
points and made to have a mean of 0 and a spread of 1; the index is the sum
of how much the records differ from one another at points spread evenly
along them. cases/spatiotemporal-index-cases.json holds sets of records and
what this reference makes of them, or why it refuses them; an
implementation gives every deviation to within a thousand-millionth, and
the index to within as much for each deviation it adds.

    python3 reference_spatiotemporal_index.py spatiotemporal-index-cases.json

prints the file with "gives" or "refused" worked out again for every case,
which is how a new case gets its answer.

Its home is the folder speech/reference/ of the shared repository.
"""
import json
import math
import sys

SETTINGS = ("points", "firstPoint", "step", "order", "divisor")
MOST_POINTS = 10000
ORDERS = ("time-first", "size-first")
DIVISORS = ("one-less", "count")
FARTHEST = 1000000  # no value is further from zero than this
KEPT = 1000         # a record keeps one part in this many of its height on its points, or it is flat


def whole(value):
    """Whether a value is a whole number, however it is written: 10 and 10.0
    are the same number. True and false are not numbers."""
    return type(value) is int or (type(value) is float and value.is_integer())


def refusal(settings, records):
    """Why the settings or the records are refused, or None when they are not."""
    if not isinstance(settings, dict) or set(settings) != set(SETTINGS):
        return "settings"
    if not whole(settings["points"]) or not 2 <= settings["points"] <= MOST_POINTS:
        return "points"
    if not whole(settings["firstPoint"]) or not 1 <= settings["firstPoint"] <= settings["points"]:
        return "first-point"
    if not whole(settings["step"]) or not 1 <= settings["step"] <= settings["points"]:
        return "step"
    if settings["order"] not in ORDERS:
        return "order"
    if settings["divisor"] not in DIVISORS:
        return "divisor"
    if not isinstance(records, list):
        return "records"
    if len(records) < 2:
        return "too-few-records"
    for record in records:
        if not isinstance(record, list):
            return "record"
        if len(record) < 2:
            return "short-record"
        for value in record:
            if type(value) not in (int, float) or not -FARTHEST <= value <= FARTHEST:
                return "value"
        if min(record) == max(record):
            return "flat-record"
        if settings["order"] == "time-first":
            # Stretched first, the record is sized by what its points hold:
            # they have to hold enough of it.
            steady = steadied(record)
            if height(stretched(steady, int(settings["points"]))) * KEPT < height(steady):
                return "flat-record"
    return None


def height(values):
    """The largest of some values less the smallest."""
    return max(values) - min(values)


def steadied(values):
    """The values less the first of them, in shares of the largest that leaves.

    It moves and sizes a record, and the rule brings every record to one
    place and one size anyway: nothing the rule gives is changed by it. It
    is done for the arithmetic. Values that are large and close together,
    such as 999999.1 and 999999.2, keep every digit of what lies between
    them only when one is taken from the other before anything else; and
    values as small as a number can be written have squares that cannot be
    written at all. After this the values lie from -1 to 1, the first is 0
    and one of them is 1 or -1. It is to be called on values that are not
    all the same.
    """
    apart = [value - values[0] for value in values]
    most = max(abs(value) for value in apart)
    return [value / most for value in apart]


def stretched(record, points):
    """A record on a number of points, the first and the last where they were.

    Point j of P, counted from 0, lies at j × (n − 1) / (P − 1) along a
    record of n values counted from 0. The whole part of that says which
    value it follows, and it is taken in whole numbers, so that no rounding
    decides between one value and the next.
    """
    last = len(record) - 1
    on_points = []
    for point in range(points):
        before, rest = divmod(point * last, points - 1)
        if rest == 0:
            on_points.append(float(record[before]))
        else:
            on_points.append(record[before] + (record[before + 1] - record[before]) * (rest / (points - 1)))
    return on_points


def spread(values, divisor):
    """The standard deviation of some values, divided as the setting says."""
    mean = math.fsum(values) / len(values)
    by = len(values) - 1 if divisor == "one-less" else len(values)
    return math.sqrt(math.fsum((value - mean) ** 2 for value in values) / by)


def sized(values, divisor):
    """The values with their mean taken away, in spreads of their own."""
    steady = steadied(values)
    mean = math.fsum(steady) / len(steady)
    own = spread(steady, divisor)
    return [(value - mean) / own for value in steady]


def index(settings, records):
    """What a set of records gives. It is to be called when nothing is refused."""
    points, divisor = int(settings["points"]), settings["divisor"]
    if settings["order"] == "time-first":
        # Steadied before the stretch as well: a point between two values is
        # worked out from their difference.
        made = [sized(stretched(steadied(record), points), divisor) for record in records]
    else:
        made = [stretched(sized(record, divisor), points) for record in records]
    # The points are counted from 1 here, as in the words of the rule.
    places = range(int(settings["firstPoint"]), points + 1, int(settings["step"]))
    deviations = [spread([record[place - 1] for record in made], divisor) for place in places]
    return {"records": len(records), "deviations": deviations, "index": math.fsum(deviations)}


def answer(case):
    """A case with its answer worked out again."""
    worked = {"name": case["name"], "settings": case["settings"], "records": case["records"]}
    reason = refusal(case["settings"], case["records"])
    if reason:
        worked["refused"] = reason
    else:
        worked["gives"] = index(case["settings"], case["records"])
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
