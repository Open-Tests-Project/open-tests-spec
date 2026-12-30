#!/usr/bin/env python3
"""Reference implementation of three measures of a run of intervals.

It is written apart from any app, from the description in spec.md ("Three
measures of a run of intervals"), and turns the times between heartbeats, as
a heart-rate sensor sends them, into SDNN, RMSSD and pNN50. The sums are
worked out in the units as sent, as whole numbers, so nothing is rounded
before the last step. Python's whole numbers have no largest size: in
another language these sums pass what a number holds, and spec.md says
which way is safe there. cases/interval-measure-cases.json holds runs and what
this reference makes of them; an implementation gives the same to within one
part in a thousand million.

    python3 reference_interval_measures.py interval-measure-cases.json

prints the file with "gives" worked out again for every case, which is how a
new case gets its answer.

Its home is the folder biofeedback/reference/ of the shared repository.
"""
import json
import math
import sys

LARGEST_INTERVAL = 65535  # two bytes, as the sensor sends them
OVER_50_MS = 52           # 51 units are 49.8 ms and 52 are 50.8: none is 50 ms


def to_ms(units):
    """Units of 1/1024 of a second in milliseconds."""
    return units * 125 / 128


def measure(intervals):
    """What a run of intervals gives; the measures are None with fewer than two."""
    count = len(intervals)
    differences = [after - before for before, after in zip(intervals, intervals[1:])]
    over = sum(1 for difference in differences if abs(difference) >= OVER_50_MS)
    if count < 2:
        return {"sdnnMs": None, "rmssdMs": None, "differencesOver50": over, "pnn50": None}

    # The sum of the squares of each interval's distance from the mean is
    # (count × the sum of the squares − the square of the sum) / count, and
    # what is in the brackets is a whole number.
    total = sum(intervals)
    spread = count * sum(interval * interval for interval in intervals) - total * total
    sdnn = math.sqrt(spread / (count * (count - 1)))
    rmssd = math.sqrt(sum(difference * difference for difference in differences) / (count - 1))
    return {
        "sdnnMs": to_ms(sdnn),
        "rmssdMs": to_ms(rmssd),
        "differencesOver50": over,
        "pnn50": over * 100 / count,
    }


def answer(case):
    """A case with its answer worked out again."""
    return {"name": case["name"], "intervals": case["intervals"], "gives": measure(case["intervals"])}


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
