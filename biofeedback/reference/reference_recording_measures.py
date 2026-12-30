#!/usr/bin/env python3
"""Reference implementation of the three measures of a recording in several runs.

It is written apart from any app, from the description in spec.md ("The
measures of a recording in several runs"). A recording from which faults
were left out is several runs of intervals. SDNN is taken over the
intervals of all the runs together. RMSSD and the count of differences over
50 ms are taken from the differences inside each run, and none is taken
across a break. pNN50 is the count as a percentage of the number of
differences and one more, which for one run is the number of its intervals.
The sums are worked out in the units as sent, as whole numbers, so nothing
is rounded before the last step; spec.md says which way of adding is safe
in a language whose whole numbers have a largest size.
cases/recording-measure-cases.json holds recordings and what this reference
makes of them; an implementation gives the same counts exactly and the same
measures to within one part in a thousand million.

    python3 reference_recording_measures.py recording-measure-cases.json

prints the file with "gives" worked out again for every case, which is how a
new case gets its answer.

Its home is the folder biofeedback/reference/ of the shared repository.
"""
import json
import math
import sys

OVER_50_MS = 52  # 51 units are 49.8 ms and 52 are 50.8: none is 50 ms


def to_ms(units):
    """Units of 1/1024 of a second in milliseconds."""
    return units * 125 / 128


def measure(runs):
    """What the runs of a recording give together; a measure is None where there is nothing to take it from."""
    runs = [run for run in runs if run]  # a run of no interval counts for nothing
    intervals = [interval for run in runs for interval in run]
    # Inside each run only: the last interval of a run and the first of the
    # next were not neighbours.
    differences = [after - before for run in runs for before, after in zip(run, run[1:])]
    count = len(intervals)
    over = sum(1 for difference in differences if abs(difference) >= OVER_50_MS)

    sdnn = None
    if count >= 2:
        # The sum of the squares of each interval's distance from the mean is
        # (count × the sum of the squares − the square of the sum) / count,
        # and what is in the brackets is a whole number.
        total = sum(intervals)
        spread = count * sum(interval * interval for interval in intervals) - total * total
        sdnn = to_ms(math.sqrt(spread / (count * (count - 1))))

    rmssd = pnn50 = None
    if differences:
        rmssd = to_ms(math.sqrt(sum(difference * difference for difference in differences) / len(differences)))
        pnn50 = over * 100 / (len(differences) + 1)

    return {
        "sdnnMs": sdnn,
        "rmssdMs": rmssd,
        "differencesOver50": over,
        "pnn50": pnn50,
        "intervals": count,
        "differences": len(differences),
        "runs": len(runs),
    }


def answer(case):
    """A case with its answer worked out again."""
    return {"name": case["name"], "runs": case["runs"], "gives": measure(case["runs"])}


def written(cases):
    """The file of cases as it is kept: one run on one line."""
    def rows(value, depth):
        inside = " " * (depth + 1)
        if isinstance(value, dict):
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
