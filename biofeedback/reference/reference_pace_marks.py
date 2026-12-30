#!/usr/bin/env python3
"""Reference implementation of the rule on intervals that are far from the pace around them.

It is written apart from any app, from the description in spec.md
("Intervals that are far from the pace around them"). The rule on faults
(reference_interval_marks.py) holds an interval against the middle of five
neighbours, and sees nothing where three of the five are faults. This rule
holds it against more: an interval is marked when it differs from the
middle of 21 neighbours by more than a share of that middle, and by more
than twice the spread of 91 neighbours. The share is 25 percent and the
spreads are two unless the protocol names others. An interval is marked
when either rule marks it. cases/pace-mark-cases.json holds runs and what
this reference makes of them.

    python3 reference_pace_marks.py pace-mark-cases.json

prints the file with "gives" worked out again for every case, which is how a
new case gets its answer.

Its home is the folder biofeedback/reference/ of the shared repository.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reference_interval_marks as marks_rule  # noqa: E402

PACE_EITHER_SIDE = 10     # the pace: the interval, the ten before it and the ten after it
SPREAD_EITHER_SIDE = 45   # the spread: the interval, the 45 before it and the 45 after it
SPREADS = 2               # unless the protocol names another


def neighbours(intervals, place, either_side):
    """An interval with those before and after it that are there, in order of length."""
    return sorted(intervals[max(0, place - either_side):place + either_side + 1])


def far_from_pace(intervals, share=marks_rule.SHARE, spreads=SPREADS):
    """For every interval of a run whether this rule marks it. Whole numbers only."""
    if type(share) is not int or share < 1:
        raise ValueError("the share is a whole number of percent, 1 or more")
    if type(spreads) is not int or spreads < 1:
        raise ValueError("the spreads are a whole number, 1 or more")
    far = []
    for place, interval in enumerate(intervals):
        pace = neighbours(intervals, place, PACE_EITHER_SIDE)
        twice_middle = pace[(len(pace) - 1) // 2] + pace[len(pace) // 2]
        around = neighbours(intervals, place, SPREAD_EITHER_SIDE)
        spread = around[(3 * len(around)) // 4] - around[len(around) // 4]
        apart = abs(2 * interval - twice_middle)
        far.append(apart * 100 > share * twice_middle and apart > 2 * spreads * spread)
    return far


def marks(intervals, share=marks_rule.SHARE, spreads=SPREADS):
    """For every interval whether it is marked: by the rule on faults or by this one."""
    return [near or far for near, far in zip(marks_rule.marks(intervals, share), far_from_pace(intervals, share, spreads))]


def judge(intervals, share=marks_rule.SHARE, spreads=SPREADS):
    """What the two rules give for a run."""
    far = far_from_pace(intervals, share, spreads)
    marked = [near or pace for near, pace in zip(marks_rule.marks(intervals, share), far)]
    count = sum(marked)
    return {
        "farFromPace": far,
        "marked": marked,
        "markedCount": count,
        "markedPercent": count * 100 / len(intervals) if intervals else None,
        "runs": marks_rule.runs_left(intervals, marked),
    }


def answer(case):
    """A case with its answer worked out again."""
    again = {"name": case["name"]}
    for named in ("share", "spreads"):
        if named in case:
            again[named] = case[named]
    again["intervals"] = case["intervals"]
    again["gives"] = judge(case["intervals"], case.get("share", marks_rule.SHARE), case.get("spreads", SPREADS))
    return again


def main(arguments):
    if len(arguments) != 2:
        print(__doc__)
        return 2
    with open(arguments[1], encoding="utf-8") as file:
        cases = json.load(file)
    cases["cases"] = [answer(case) for case in cases["cases"]]
    sys.stdout.write(marks_rule.written(cases))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
