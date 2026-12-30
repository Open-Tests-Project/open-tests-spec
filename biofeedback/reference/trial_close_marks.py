#!/usr/bin/env python3
"""The trial behind the rule on the intervals between two marks that are close.

By spec.md ("Intervals between two marks that are close"), where two
marked intervals have fewer than seven intervals between them, those
between are left out of the measures as well. This script works out again
the tables the number was chosen on:

    python3 trial_close_marks.py

It makes series of intervals as trial_runs_together.py does, five minutes
each, and disturbs them the way a strap that loses the skin does: for a
stretch of some beats, a beat is not seen now and then, and beats are seen
that were not there. Single faults are put in besides. Every interval sent
is known to be a real one or a fault. The rule on faults marks what it
marks, and then, for each number tried, the intervals between two marks
nearer than that number are left out too. What is said for each: how many
faults are still measured, how many real beats are lost, and how far the
three measures are from those of the series before it was disturbed.

A second table is the cost where nothing is wrong: the series of
trial_interval_marks.py, a heart rate that is a pure wave with a very wide
swing, where the rule on faults marks real beats.

These are made-up series, not recordings. How a strap really loses the
skin is not known here; the stretches are one guess at it. The series are
drawn with Python's random numbers from a fixed start.

Needs nothing beyond Python 3, and the references and trials beside it.
"""
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import reference_close_marks as close_rule           # noqa: E402
import reference_interval_marks as marks_rule        # noqa: E402
import reference_interval_measures as measures_rule  # noqa: E402
import reference_recording_measures as recording     # noqa: E402
import trial_interval_marks as waves                 # noqa: E402
import trial_runs_together as series                 # noqa: E402

NEARER_THAN = (0, 2, 3, 5, 6, 7, 8, 10, 15, 20)  # 0 is the rule on faults alone
SERIES_OF_EACH_KIND = 30
SHORTEST = 205  # units, a fifth of a second: no strap sees two beats nearer than this


def left_out(marked, nearer_than):
    """The marks of one run as sent, with the intervals between two close marks left out as well."""
    out, last = list(marked), None
    for place, is_marked in enumerate(marked):
        if is_marked:
            if last is not None and 0 < place - last - 1 < nearer_than:
                for between in range(last + 1, place):
                    out[between] = True
            last = place
    return out


def disturbed(chance, clean, stretches, singles_in_100):
    """What a strap sends of a series it does not see well, and for every interval sent whether it is a fault.

    The beats are put on a line of time. In each stretch of 4 to 12 beats
    a beat is not seen with a chance of one in three, and for every two
    beats of the stretch one is seen that was not there, at any time in
    it. A single fault is a beat not seen, a beat seen between two, or a
    beat seen early by 25 to 35 percent of its interval.
    """
    times = [0]
    for interval in clean:
        times.append(times[-1] + interval)
    seen = {time: True for time in times}   # time of a beat seen -> whether it is a real one in its place
    free = list(range(8, len(clean) - 20))
    chance.shuffle(free)
    taken = []

    def place_for(length):
        for start in free:
            if all(start + length + 6 <= other or other_end + 6 <= start for other, other_end in taken):
                taken.append((start, start + length))
                return start
        raise ValueError("no room left in the series")

    for _ in range(stretches):
        length = chance.randint(4, 12)
        start = place_for(length)
        for beat in range(start + 1, start + length):
            if chance.random() < 1 / 3:
                seen.pop(times[beat], None)
        for _ in range(length // 2):
            extra = chance.randint(times[start] + SHORTEST, times[start + length] - SHORTEST)
            if all(abs(extra - other) >= SHORTEST for other in seen):
                seen[extra] = False
    for turn in range(round(len(clean) * singles_in_100 / 100)):
        start = place_for(2)
        if turn % 3 == 0:
            seen.pop(times[start + 1])
        elif turn % 3 == 1:
            seen[times[start] + round(clean[start] * chance.uniform(0.3, 0.5))] = False
        else:
            seen.pop(times[start + 1])
            seen[times[start + 1] - round(clean[start] * chance.uniform(0.25, 0.35))] = False

    in_order = sorted(seen)
    real = set(zip(times, times[1:]))
    sent = [after - before for before, after in zip(in_order, in_order[1:])]
    faulty = [not (seen[before] and seen[after] and (before, after) in real)
              for before, after in zip(in_order, in_order[1:])]
    return sent, faulty


def middle_and_far(errors):
    in_order = sorted(errors)
    sizes = sorted(abs(error) for error in errors)
    return in_order[len(in_order) // 2], sizes[(len(sizes) * 9) // 10]


def with_stretches(stretches):
    chance = random.Random(100 + stretches)
    tally = {nearer: {"faults": 0, "faults measured": 0, "real": 0, "real lost": 0, "errors": ([], [], [])}
             for nearer in NEARER_THAN}
    for kind in series.KINDS:
        for _ in range(SERIES_OF_EACH_KIND):
            clean = series.beats(chance, *kind)
            true = measures_rule.measure(clean)
            sent, faulty = disturbed(chance, clean, stretches, 1)
            marked = marks_rule.marks(sent)
            for nearer in NEARER_THAN:
                out = left_out(marked, nearer)
                found = recording.measure(marks_rule.runs_left(sent, out))
                row = tally[nearer]
                row["faults"] += sum(faulty)
                row["faults measured"] += sum(1 for is_fault, is_out in zip(faulty, out) if is_fault and not is_out)
                row["real"] += len(faulty) - sum(faulty)
                row["real lost"] += sum(1 for is_fault, is_out in zip(faulty, out) if is_out and not is_fault)
                row["errors"][0].append((found["sdnnMs"] - true["sdnnMs"]) * 100 / true["sdnnMs"])
                row["errors"][1].append((found["rmssdMs"] - true["rmssdMs"]) * 100 / true["rmssdMs"])
                row["errors"][2].append(found["pnn50"] - true["pnn50"])
    first = tally[NEARER_THAN[0]]
    print(f"{stretches} stretch(es) of a strap that does not see well in five minutes, and single faults in 1 beat of 100: "
          f"{len(series.KINDS) * SERIES_OF_EACH_KIND} series, {first['faults'] * 100 / (first['faults'] + first['real']):.1f} % of the intervals sent are faults")
    print("  left out between marks   faults still   real beats   SDNN, percent    RMSSD, percent   pNN50, points")
    print("  nearer than              measured, %    lost, %      middle   9 in 10   middle   9 in 10   middle  9 in 10")
    for nearer, row in tally.items():
        errors = "   ".join(f"{middle:+7.1f} {far:7.1f}" for middle, far in map(middle_and_far, row["errors"]))
        name = "the rule on faults alone" if nearer == 0 else f"{nearer:2d} intervals"
        print(f"  {name:24} {row['faults measured'] * 100 / row['faults']:8.1f}     {row['real lost'] * 100 / row['real']:8.2f}     {errors}")
    print()


def where_nothing_is_wrong():
    print("Nothing wrong, a heart rate that is a pure wave: real beats left out, percent of all, by the swing in beats a minute")
    print("  nearer than              " + "".join(f"{swing:>8}" for swing in (30, 40, 50, 60)))
    for nearer in NEARER_THAN:
        cells = []
        for swing in (30, 40, 50, 60):
            lost = beats = 0
            for rate in waves.RATES:
                for breaths in waves.BREATHS:
                    intervals = waves.beats(rate, swing, breaths)
                    out = left_out(marks_rule.marks(intervals), nearer)
                    lost += sum(out)
                    beats += len(out)
            cells.append(f"{lost * 100 / beats:8.1f}")
        name = "the rule on faults alone" if nearer == 0 else f"{nearer:2d} intervals"
        print(f"  {name:24} " + "".join(cells))
    print()


def at_the_edge():
    """Of the faults still measured with the number proposed, how many lie next to what was left out."""
    chance = random.Random(104)
    still = beside = 0
    for kind in series.KINDS:
        for _ in range(SERIES_OF_EACH_KIND):
            clean = series.beats(chance, *kind)
            sent, faulty = disturbed(chance, clean, 4, 1)
            out = left_out(marks_rule.marks(sent), 7)
            for place, (is_fault, is_out) in enumerate(zip(faulty, out)):
                if is_fault and not is_out:
                    still += 1
                    beside += any(out[max(0, place - 3):place + 4])
    print(f"With 4 stretches and nearer than 7: {still} faults are still measured, "
          f"{beside} of them within three intervals of one that was left out")
    print()


def more_around_groups(out, marked, more):
    """Besides: `more` intervals before and after every stretch left out that holds two marks or more."""
    wider, place = list(out), 0
    while place < len(out):
        if not out[place]:
            place += 1
            continue
        end = place
        while end + 1 < len(out) and out[end + 1]:
            end += 1
        if sum(marked[place:end + 1]) >= 2:
            for beside in list(range(max(0, place - more), place)) + list(range(end + 1, min(len(out), end + 1 + more))):
                wider[beside] = True
        place = end + 1
    return wider


def second_look(sent, marked):
    """The marks, and those the rule on faults gives when it judges once more every run the marks left."""
    again, start = list(marked), None
    for place, is_marked in enumerate(marked + [True]):
        if not is_marked and start is None:
            start = place
        if is_marked and start is not None:
            for within, is_fault in enumerate(marks_rule.marks(sent[start:place])):
                again[start + within] = again[start + within] or is_fault
            start = None
    return again


def what_else_was_weighed():
    """Two other ways, on the series of four stretches."""
    ways = {
        "nearer than 7": lambda sent, marked: left_out(marked, 7),
        "nearer than 7, and 1 more around a group": lambda sent, marked: more_around_groups(left_out(marked, 7), marked, 1),
        "nearer than 7, and 2 more around a group": lambda sent, marked: more_around_groups(left_out(marked, 7), marked, 2),
        "the rule on faults a second time": second_look,
        "a second time, then nearer than 7": lambda sent, marked: left_out(second_look(sent, marked), 7),
    }
    chance = random.Random(104)
    tally = {name: [0, 0, 0, 0, [], []] for name in ways}
    for kind in series.KINDS:
        for _ in range(SERIES_OF_EACH_KIND):
            clean = series.beats(chance, *kind)
            true = measures_rule.measure(clean)
            sent, faulty = disturbed(chance, clean, 4, 1)
            marked = marks_rule.marks(sent)
            for name, way in ways.items():
                out = way(sent, marked)
                found = recording.measure(marks_rule.runs_left(sent, out))
                row = tally[name]
                row[0] += sum(faulty)
                row[1] += sum(1 for is_fault, is_out in zip(faulty, out) if is_fault and not is_out)
                row[2] += len(faulty) - sum(faulty)
                row[3] += sum(1 for is_fault, is_out in zip(faulty, out) if is_out and not is_fault)
                row[4].append((found["sdnnMs"] - true["sdnnMs"]) * 100 / true["sdnnMs"])
                row[5].append((found["rmssdMs"] - true["rmssdMs"]) * 100 / true["rmssdMs"])
    print("What else was weighed, with 4 stretches: faults still measured, real beats lost, SDNN and RMSSD in the middle of the series")
    for name, (faults, measured, real, lost, sdnn, rmssd) in tally.items():
        print(f"  {name:42} {measured * 100 / faults:5.1f} %   {lost * 100 / real:5.2f} %   "
              f"{middle_and_far(sdnn)[0]:+6.1f} %   {middle_and_far(rmssd)[0]:+6.1f} %")
    print("  and where nothing is wrong, real beats left out on the pure wave, by the swing:")
    for name in ("the rule on faults a second time", "a second time, then nearer than 7"):
        cells = []
        for swing in (30, 40, 50, 60):
            lost = beats = 0
            for rate in waves.RATES:
                for breaths in waves.BREATHS:
                    intervals = waves.beats(rate, swing, breaths)
                    out = ways[name](intervals, marks_rule.marks(intervals))
                    lost += sum(out)
                    beats += len(out)
            cells.append(f"{lost * 100 / beats:8.1f}")
        print(f"  {name:42} " + "".join(cells))
    print()


def main():
    # The rule as it is tried here is the reference's, for every number the reference takes.
    chance = random.Random(0)
    sent, _ = disturbed(chance, series.beats(chance, *series.KINDS[0]), 4, 1)
    marked = marks_rule.marks(sent)
    for nearer in NEARER_THAN[1:]:
        assert left_out(marked, nearer) == close_rule.left_out(marked, nearer), nearer
    assert left_out(marked, 0) == marked == close_rule.left_out(marked, 1)

    for stretches in (1, 2, 4):
        with_stretches(stretches)
    at_the_edge()
    what_else_was_weighed()
    where_nothing_is_wrong()
    return 0


if __name__ == "__main__":
    sys.exit(main())
