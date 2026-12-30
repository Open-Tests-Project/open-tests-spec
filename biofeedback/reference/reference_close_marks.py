#!/usr/bin/env python3
"""Reference implementation of the rule on intervals between two marks that are close.

It is written apart from any app, from the description in spec.md
("Intervals between two marks that are close"). The intervals of a run as
sent are marked by the rule on faults and by the rule on the pace
(reference_interval_marks.py, reference_pace_marks.py). Where two marked
intervals have fewer than seven intervals between them that are not
marked, and at least one, those between are left out as well: where the
marks are close the rules cannot be trusted on what lies between. The
number is seven unless the protocol names another. The marks stay what
they were; the runs that are left are those between one interval left out
and the next. cases/close-mark-cases.json holds runs and what this
reference makes of them.

    python3 reference_close_marks.py close-mark-cases.json

prints the file with "gives" worked out again for every case, which is how a
new case gets its answer.

Its home is the folder biofeedback/reference/ of the shared repository.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reference_interval_marks as marks_rule  # noqa: E402
import reference_pace_marks as pace_rule       # noqa: E402

NEARER_THAN = 7  # intervals between two marks, unless the protocol names another


def left_out(marked, nearer_than=NEARER_THAN):
    """For every interval of a run whether it is left out: marked, or between two marks that are close."""
    if type(nearer_than) is not int or nearer_than < 1:
        raise ValueError("the number is a whole number of intervals, 1 or more")
    out = list(marked)
    before = None  # the place of the last mark met
    for place, is_marked in enumerate(marked):
        if not is_marked:
            continue
        if before is not None and place - before - 1 < nearer_than:
            for between in range(before + 1, place):
                out[between] = True
        before = place
    return out


def judge(intervals, share=marks_rule.SHARE, spreads=pace_rule.SPREADS, nearer_than=NEARER_THAN):
    """What the three rules give for a run: the marks of the first two, and what this one leaves out besides."""
    marked = pace_rule.marks(intervals, share, spreads)
    out = left_out(marked, nearer_than)
    count = sum(out)
    return {
        "marked": marked,
        "markedCount": sum(marked),
        "leftOut": out,
        "leftOutCount": count,
        "leftOutPercent": count * 100 / len(intervals) if intervals else None,
        "runs": marks_rule.runs_left(intervals, out),
    }


def answer(case):
    """A case with its answer worked out again."""
    again = {"name": case["name"]}
    for named in ("share", "spreads", "nearerThan"):
        if named in case:
            again[named] = case[named]
    again["intervals"] = case["intervals"]
    again["gives"] = judge(case["intervals"], case.get("share", marks_rule.SHARE),
                           case.get("spreads", pace_rule.SPREADS), case.get("nearerThan", NEARER_THAN))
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
