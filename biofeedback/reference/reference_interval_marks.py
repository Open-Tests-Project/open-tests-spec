#!/usr/bin/env python3
"""Reference implementation of the rule that marks intervals far from their neighbours.

It is written apart from any app, from the description in spec.md
("Intervals that are far from their neighbours"). It takes a run of the times
between heartbeats, as a heart-rate sensor sends them, and says which of them
lie further from the middle of their five neighbours than a share of that
middle, 25 percent unless a study's protocol names another. It replaces
nothing and takes nothing away: it gives the marks, how many they are, and
the runs that are left between them. Everything is compared in whole numbers,
in the units as sent, so no rounding can move a mark.
cases/interval-mark-cases.json holds runs and what this reference makes of
them; an implementation gives the same marks and the same runs exactly.

    python3 reference_interval_marks.py interval-mark-cases.json

prints the file with "gives" worked out again for every case, which is how a
new case gets its answer.

Its home is the folder biofeedback/reference/ of the shared repository.
"""
import json
import sys

SHARE = 25      # percent of the middle, unless the protocol names another
EITHER_SIDE = 2  # the neighbours are the interval, two before it and two after it


def twice_the_middle(neighbours):
    """Twice the median: a whole number also where the median ends in a half."""
    in_order = sorted(neighbours)
    half = len(in_order) // 2
    if len(in_order) % 2:
        return 2 * in_order[half]
    return in_order[half - 1] + in_order[half]


def marks(intervals, share=SHARE):
    """For every interval of the run, whether it is marked."""
    if type(share) is not int or share < 1:
        raise ValueError("the share is a whole number of percent, 1 or more")
    marked = []
    for place, interval in enumerate(intervals):
        # Judged against the run as sent: an earlier mark changes nothing here.
        middle = twice_the_middle(intervals[max(0, place - EITHER_SIDE):place + EITHER_SIDE + 1])
        marked.append(abs(2 * interval - middle) * 100 > share * middle)
    return marked


def runs_left(intervals, marked):
    """The intervals between one mark and the next, in their order; a mark ends a run."""
    runs, run = [], []
    for interval, is_marked in zip(intervals, marked):
        if is_marked:
            if run:
                runs.append(run)
            run = []
        else:
            run.append(interval)
    if run:
        runs.append(run)
    return runs


def judge(intervals, share=SHARE):
    """What the rule gives for a run."""
    marked = marks(intervals, share)
    count = sum(marked)
    return {
        "marked": marked,
        "markedCount": count,
        "markedPercent": count * 100 / len(intervals) if intervals else None,
        "runs": runs_left(intervals, marked),
    }


def answer(case):
    """A case with its answer worked out again."""
    again = {"name": case["name"]}
    if "share" in case:
        again["share"] = case["share"]
    again["intervals"] = case["intervals"]
    again["gives"] = judge(case["intervals"], case.get("share", SHARE))
    return again


def written(cases):
    """The file of cases as it is kept: one list of numbers or of marks on one line."""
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
