#!/usr/bin/env python3
"""The trial behind the proposal on how the runs of a recording are put together.

spec.md ("The measures of a recording in several runs") proposes how SDNN,
RMSSD and pNN50 are taken where intervals were marked as faults and the
recording is left in several runs. This script works its tables out again:

    python3 trial_runs_together.py

It makes series of intervals whose heart rate is a wave with the breath and
changes a little from beat to beat besides, five minutes each. It puts
faults into them (a missed beat, a beat counted twice, an early beat, by
turns), and measures each series four ways: as sent; with the faults taken
out and the rest joined as if nothing had been there; in runs, as proposed;
and in runs with each of three numbers to divide pNN50 by. Each is held
against the measures of the same series before the faults were put in.

Twice over: once with every fault known exactly, which shows what the way
of putting the runs together does of itself, and once with the faults as
the rule of spec.md finds them, which is what a recording gets.

These are made-up series, not recordings. The numbers say how the ways
compare with each other, and nothing on how any of them does on a real
strap. The series are drawn with Python's random numbers from a fixed
start, and go through a sine and a rounding: a number here could differ in
its last digit on another machine or another Python.

Needs nothing beyond Python 3, and the two references beside it.
"""
import math
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import reference_interval_marks as marks_rule        # noqa: E402
import reference_interval_measures as measures_rule  # noqa: E402

SERIES_OF_EACH_KIND = 60
# (beats a minute, the swing of the wave, breaths a minute, change from beat to beat in units)
KINDS = [(rate, swing, breaths, jitter)
         for rate in (60, 75)
         for swing, breaths in ((3, 15.0), (16, 6.0))   # at rest, and breathing slowly
         for jitter in (12, 30)]
OVER_50_MS = measures_rule.OVER_50_MS


def beats(chance, rate, swing, breaths, jitter, seconds=300):
    """Intervals in 1/1024 s: a wave with the breath, and a change of its own at every beat."""
    time, intervals = 0.0, []
    while time < seconds:
        now = rate + swing / 2 * math.sin(2 * math.pi * breaths / 60 * time)
        interval = max(300, round(60.0 / now * 1024 + chance.gauss(0, jitter)))
        intervals.append(interval)
        time += interval / 1024
    return intervals


def with_faults(chance, clean, share):
    """The series with faults put in, and for every interval sent the kind of fault it is part of, or None.

    A fault is never nearer than six beats to another, so that the rule of
    spec.md has the right neighbours it needs; the kinds come by turns.
    """
    wanted = max(1, round(len(clean) * share / 100))
    places = []
    for place in chance.sample(range(6, len(clean) - 6), len(clean) - 12):
        if all(abs(place - other) >= 6 for other in places):
            places.append(place)
        if len(places) == wanted:
            break
    sent, faulty = list(clean), [None] * len(clean)
    for turn, place in enumerate(sorted(places, reverse=True)):   # from the end, so the places before stay
        kind = turn % 3
        if kind == 0:     # a missed beat: two intervals are sent as one
            sent[place:place + 2] = [sent[place] + sent[place + 1]]
            faulty[place:place + 2] = ["a missed beat"]
        elif kind == 1:   # a beat counted twice: one interval is sent as two
            first = round(sent[place] * chance.uniform(0.3, 0.5))
            sent[place:place + 1] = [first, sent[place] - first]
            faulty[place:place + 1] = ["a beat counted twice"] * 2
        else:             # an early beat: an interval shorter by 25 to 35 percent, the next longer by as much
            less = round(sent[place] * chance.uniform(0.25, 0.35))
            sent[place], sent[place + 1] = sent[place] - less, sent[place + 1] + less
            faulty[place:place + 2] = ["an early beat"] * 2
    return sent, faulty


def in_runs(runs):
    """SDNN over all the intervals of the runs together; the differences inside each run only."""
    intervals = [interval for run in runs for interval in run]
    differences = [after - before for run in runs for before, after in zip(run, run[1:])]
    count = len(intervals)
    if count < 2 or not differences:
        return None
    mean = sum(intervals) / count
    over = sum(1 for difference in differences if abs(difference) >= OVER_50_MS)
    return {
        "sdnnMs": measures_rule.to_ms(math.sqrt(sum((interval - mean) ** 2 for interval in intervals) / (count - 1))),
        "rmssdMs": measures_rule.to_ms(math.sqrt(sum(difference ** 2 for difference in differences) / len(differences))),
        "by the intervals": over * 100 / count,
        "by the differences": over * 100 / len(differences),
        "by the differences and one": over * 100 / (len(differences) + 1),
    }


def ways(sent, marked):
    """The measures of one series by each way, given which intervals are taken for faults."""
    kept = [interval for interval, is_marked in zip(sent, marked) if not is_marked]
    joined = measures_rule.measure(kept)
    runs = in_runs(marks_rule.runs_left(sent, marked))
    return {
        "joined": (joined["sdnnMs"], joined["rmssdMs"], joined["pnn50"]),
        "in runs, by the intervals": (runs["sdnnMs"], runs["rmssdMs"], runs["by the intervals"]),
        "in runs, by the differences": (runs["sdnnMs"], runs["rmssdMs"], runs["by the differences"]),
        "in runs, by the differences and one": (runs["sdnnMs"], runs["rmssdMs"], runs["by the differences and one"]),
    }


def middle_and_far(errors):
    """The error in the middle of the series, and the size 9 series in 10 stay within."""
    in_order = sorted(errors)
    sizes = sorted(abs(error) for error in errors)
    return in_order[len(in_order) // 2], sizes[(len(sizes) * 9) // 10]


def main():
    chance = random.Random(0)
    print("The series before any fault, one of each kind: beats a minute, swing, breaths a minute, change from beat to beat")
    for kind in KINDS:
        true = measures_rule.measure(beats(chance, *kind))
        print(f"  {kind[0]:3d} {kind[1]:3d} {kind[2]:5.1f} {kind[3]:3d}   SDNN {true['sdnnMs']:5.1f} ms   "
              f"RMSSD {true['rmssdMs']:5.1f} ms   pNN50 {true['pnn50']:4.1f}")
    print()
    for share in (1, 2, 5):
        chance = random.Random(share)
        errors = {}
        sent_in_all = real_marked = 0
        of_kind = {"a missed beat": [0, 0], "a beat counted twice": [0, 0], "an early beat": [0, 0]}  # intervals, marked
        for kind in KINDS:
            for _ in range(SERIES_OF_EACH_KIND):
                clean = beats(chance, *kind)
                true = measures_rule.measure(clean)
                sent, kinds = with_faults(chance, clean, share)
                faulty = [fault is not None for fault in kinds]
                by_rule = marks_rule.marks(sent)
                sent_in_all += len(sent)
                for fault, is_marked in zip(kinds, by_rule):
                    if fault is None:
                        real_marked += is_marked
                    else:
                        of_kind[fault][0] += 1
                        of_kind[fault][1] += is_marked
                as_sent = measures_rule.measure(sent)
                found = {("as sent", ""): (as_sent["sdnnMs"], as_sent["rmssdMs"], as_sent["pnn50"])}
                for who, marked in (("every fault known", faulty), ("faults as the rule finds them", by_rule)):
                    for way, numbers in ways(sent, marked).items():
                        found[(way, who)] = numbers
                for key, (sdnn, rmssd, pnn50) in found.items():
                    errors.setdefault(key, ([], [], []))
                    errors[key][0].append((sdnn - true["sdnnMs"]) * 100 / true["sdnnMs"])
                    errors[key][1].append((rmssd - true["rmssdMs"]) * 100 / true["rmssdMs"])
                    errors[key][2].append(pnn50 - true["pnn50"])

        faults_in_all = sum(intervals for intervals, _ in of_kind.values())
        found_in_all = sum(found for _, found in of_kind.values())
        print(f"Faults in {share} beats of 100: {len(KINDS) * SERIES_OF_EACH_KIND} series, "
              f"{faults_in_all * 100 / sent_in_all:.1f} % of the intervals sent are faults; "
              f"the rule marks {found_in_all * 100 / faults_in_all:.0f} % of them, "
              f"and {real_marked * 100 / (sent_in_all - faults_in_all):.2f} % of the real beats")
        print("  of the intervals of each kind of fault it marks: "
              + ", ".join(f"{fault} {found * 100 / intervals:.0f} %" for fault, (intervals, found) in of_kind.items())
              + f"; {of_kind['an early beat'][0] - of_kind['an early beat'][1]} of the "
              f"{faults_in_all - found_in_all} it does not mark are of early beats")
        print("  the error in the middle of the series, and the size 9 series in 10 stay within")
        print(f"  {'':38}  SDNN, percent    RMSSD, percent   pNN50, points")
        for who in ("", "every fault known", "faults as the rule finds them"):
            if who:
                print(f"  {who}:")
            for (way, whose), (sdnn, rmssd, pnn50) in errors.items():
                if whose != who:
                    continue
                row = "   ".join(f"{middle:+7.1f} {far:6.1f}" for middle, far in map(middle_and_far, (sdnn, rmssd, pnn50)))
                print(f"    {way:36}  {row}")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
