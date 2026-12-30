#!/usr/bin/env python3
"""The trial behind two numbers of the rule that marks intervals far from their neighbours.

spec.md ("Why five neighbours, and why a share") gives three tables. This
script works them out again:

    python3 trial_interval_marks.py

It makes series of intervals in which the heart rate rises and falls as a
pure wave with the breath, at 6 and at 4.5 breaths a minute, five minutes
each. It counts how many of those real beats the rule would mark with other
numbers of neighbours and other shares, puts three kinds of fault into the
series and counts how many the rule finds, and looks for the narrowest swing
at which a real beat is marked.

These are made-up series, not recordings: no heart beats as a pure wave. The
trial says how the two numbers behave beside the swing that slow breathing
is meant to give, and nothing on how the rule does on a real strap. The
series go through a sine and a rounding, so a number here could differ in
its last digit on another machine; the cases of the rule, in
../cases/interval-mark-cases.json, are whole numbers and do not.

Needs nothing beyond Python 3, and reference_interval_marks.py beside it.
"""
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import reference_interval_marks as reference  # noqa: E402

BREATHS = (6.0, 4.5)   # a minute
RATES = (55, 65, 80)   # beats a minute, the middle of the wave


def beats(rate, swing, breaths, seconds=300):
    """Intervals in 1/1024 s of a heart whose rate is a wave: `swing` is the highest rate less the lowest."""
    time, intervals = 0.0, []
    while time < seconds:
        now = rate + swing / 2 * math.sin(2 * math.pi * breaths / 60 * time)
        interval = 60.0 / now
        intervals.append(round(interval * 1024))
        time += interval
    return intervals


def marks(intervals, either_side, share):
    """The rule with any number of neighbours: the reference has two either side and no other."""
    marked = []
    for place, interval in enumerate(intervals):
        middle = reference.twice_the_middle(intervals[max(0, place - either_side):place + either_side + 1])
        marked.append(abs(2 * interval - middle) * 100 > share * middle)
    return marked


def real_beats_marked(either_side, share, swing):
    """Percent of the real beats of the six series with this swing that are marked."""
    beats_in_all = marked = 0
    for breaths in BREATHS:
        for rate in RATES:
            series = beats(rate, swing, breaths)
            beats_in_all += len(series)
            marked += sum(marks(series, either_side, share))
    return marked * 100 / beats_in_all


def faults_found(either_side, share):
    """How often each kind of fault is found, in the series that swing by 10 and by 20."""
    missed = {"tried": 0, "found": 0}
    twice = {"tried": 0, "both": 0, "one": 0}
    early = {"tried": 0, "both": 0, "one": 0, "none": 0}
    for breaths in BREATHS:
        for rate in RATES:
            for swing in (10, 20):
                series = beats(rate, swing, breaths)
                for place in range(12, len(series) - 12, 3):
                    # A missed beat: two intervals are sent as one.
                    faulty = series[:place] + [series[place] + series[place + 1]] + series[place + 2:]
                    missed["tried"] += 1
                    missed["found"] += marks(faulty, either_side, share)[place]
                    # A beat counted twice: one interval is sent as two, cut at 30 percent and in the middle.
                    for cut in (0.3, 0.5):
                        first = round(series[place] * cut)
                        faulty = series[:place] + [first, series[place] - first] + series[place + 1:]
                        found = marks(faulty, either_side, share)[place:place + 2]
                        twice["tried"] += 1
                        twice["both"] += all(found)
                        twice["one"] += sum(found) == 1
                    # An early beat: an interval shorter by 25 or 35 percent, the next longer by as much.
                    for by in (0.25, 0.35):
                        less = round(series[place] * by)
                        faulty = series[:place] + [series[place] - less, series[place + 1] + less] + series[place + 2:]
                        found = sum(marks(faulty, either_side, share)[place:place + 2])
                        early["tried"] += 1
                        early[("none", "one", "both")[found]] += 1
    return missed, twice, early


def first_swing_that_marks(rate, either_side, share):
    """The narrowest swing, in whole beats a minute, at which a real beat is marked at either breathing rate."""
    for swing in range(1, 2 * rate - 20):
        if any(any(marks(beats(rate, swing, breaths), either_side, share)) for breaths in BREATHS):
            return swing
    return None


def percent(part, whole):
    return f"{part * 100 / whole:.0f}"


def main():
    # The trial's own rule with two either side is the reference's.
    for breaths in BREATHS:
        for rate in RATES:
            for swing in (10, 20, 30, 40):
                series = beats(rate, swing, breaths)
                for share in (20, 25, 30):
                    assert marks(series, reference.EITHER_SIDE, share) == reference.marks(series, share)

    print("Real beats marked, in percent, with a swing of 10, 20, 30 and 40 beats a minute")
    print("  neighbours  share   10     20     30     40")
    for either_side, share in ((1, 25), (2, 20), (2, 25), (2, 30), (3, 25), (5, 25)):
        row = "  ".join(f"{real_beats_marked(either_side, share, swing):5.1f}" for swing in (10, 20, 30, 40))
        print(f"  {2 * either_side + 1:10d}  {share:3d} %  {row}")

    print()
    print("Faults found, times in 100, in the series that swing by 10 and by 20")
    print("  neighbours  share  missed beat | counted twice: both parts, one part | early beat: both, one, neither")
    for either_side, share in ((1, 25), (2, 20), (2, 25), (2, 30), (5, 25)):
        missed, twice, early = faults_found(either_side, share)
        print(f"  {2 * either_side + 1:10d}  {share:3d} %  {percent(missed['found'], missed['tried']):>11} | "
              f"{percent(twice['both'], twice['tried']):>10}, {percent(twice['one'], twice['tried']):>3}"
              f"{'':17}| {percent(early['both'], early['tried']):>4}, {percent(early['one'], early['tried']):>3}, "
              f"{percent(early['none'], early['tried']):>3}")
    missed, twice, early = faults_found(reference.EITHER_SIDE, reference.SHARE)
    print(f"  ({missed['tried']} missed beats, {twice['tried']} beats counted twice and {early['tried']} early beats were put in)")

    print()
    print(f"The narrowest swing that marks a real beat, with {2 * reference.EITHER_SIDE + 1} neighbours and {reference.SHARE} %")
    print("  mean rate   swing, beats a minute")
    for rate in (50, 55, 60, 65, 70, 80):
        print(f"  {rate:9d}   {first_swing_that_marks(rate, reference.EITHER_SIDE, reference.SHARE)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
