#!/usr/bin/env python3
"""The trial behind the decision that no rule looks for a lost packet.

spec.md ("The beats against the clock") says that a packet lost while the
connection holds is not looked for, and that one figure is kept beside a
recording instead. This script works its table out again:

    python3 trial_lost_packets.py

It makes series of intervals as trial_runs_together.py does, five minutes
each, and sends each as a strap would: a packet a little under a second
after the one before, with the beats that ended since. It takes packets
out, and measures what is left two ways: with the intervals on either side
of a lost packet joined as if nothing were missing, which is what a
recording gets when nobody notices, and with the run ended exactly there,
which is what a rule that found every lost packet would give. Each is held
against the measures of the same series with nothing lost, and all go
through the rules that mark and leave out (reference_close_marks.py) first,
as a recording does.

It also says how many seconds of beats the lost packets held: that is how
far the beats fall behind the clock.

These are made-up series, not recordings. The numbers say how the two ways
compare with each other, and nothing on how often a strap loses a packet.
The series are drawn with Python's random numbers from a fixed start, and
go through a sine and a rounding: a number here could differ in its last
digit on another machine or another Python.

Needs nothing beyond Python 3, and the references beside it.
"""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reference_close_marks as close_rule            # noqa: E402
import reference_recording_measures as recording_rule  # noqa: E402
import trial_runs_together as series                   # noqa: E402

BETWEEN_PACKETS = 1022  # units: a little under a second, as on the strap of the two trials
SERIES = 120
MEASURES = ("sdnnMs", "rmssdMs", "pnn50")

# (beats a minute, the swing of the wave, breaths a minute, change from beat to beat in units)
AT_REST = [kind for kind in series.KINDS if kind[1] == 3]
SLOW = [(rate, swing, 6.0, jitter) for rate in (60, 75) for swing in (16, 30) for jitter in (12, 30)]
# (packets lost at each place, places)
LOSSES = [(1, 1), (1, 3), (1, 10), (1, 30), (2, 1), (2, 3), (5, 1), (5, 3)]


def packets(clean):
    """The intervals as a strap sends them: each packet holds the beats that ended since the one before."""
    sent, now, due, held = [], 0, BETWEEN_PACKETS, []
    for interval in clean:
        now += interval
        while now > due:
            sent.append(held)
            held = []
            due += BETWEEN_PACKETS
        held.append(interval)
    sent.append(held)
    return sent


def measured(runs):
    """The measures of a recording after the rules that mark and leave out, and how many intervals those took."""
    kept, taken = [], 0
    for run in runs:
        judged = close_rule.judge(run)
        kept += judged["runs"]
        taken += judged["leftOutCount"]
    return recording_rule.measure(kept), taken


def middle_and_far(errors):
    """The middle of the errors, and what nine in ten are within."""
    in_order, sizes = sorted(errors), sorted(abs(error) for error in errors)
    return in_order[len(in_order) // 2], sizes[(9 * len(sizes)) // 10]


def trial(kinds, in_a_row, places):
    chance = random.Random(11 + places * 7 + in_a_row)
    errors = {way: {measure: [] for measure in MEASURES} for way in ("unnoticed", "ended")}
    missing_units, taken_unnoticed = [], []
    for number in range(SERIES):
        clean = series.beats(chance, *kinds[number % len(kinds)])
        true, taken_with_nothing_lost = measured([clean])
        sent = packets(clean)
        assert sum(map(sum, sent)) == sum(clean) and sum(map(len, sent)) == len(clean)
        starts = sorted(chance.sample(range(5, len(sent) - 5 - in_a_row, in_a_row + 2), places))
        lost = set(start + further for start in starts for further in range(in_a_row))
        missing_units.append(sum(sum(sent[place]) for place in lost))
        joined, runs = [], [[]]
        for place, packet in enumerate(sent):
            if place in lost:
                if runs[-1]:
                    runs.append([])
                continue
            joined += packet
            runs[-1] += packet
        unnoticed, taken = measured([joined])
        ended, _ = measured(runs)
        taken_unnoticed.append(taken - taken_with_nothing_lost)
        for way, got in (("unnoticed", unnoticed), ("ended", ended)):
            for measure in MEASURES:
                if measure == "pnn50":
                    errors[way][measure].append(got[measure] - true[measure])
                else:
                    errors[way][measure].append((got[measure] - true[measure]) * 100 / true[measure])
    return (sum(missing_units) / len(missing_units) / 1024,
            {way: [middle_and_far(errors[way][measure]) for measure in MEASURES] for way in errors},
            sum(taken_unnoticed) / len(taken_unnoticed))


def main():
    print(f"{SERIES} series of five minutes for every line. SDNN and RMSSD in percent of the true one, pNN50 in")
    print("points: the middle of the series, and in brackets what nine series in ten are within.")
    for title, kinds in (("At rest", AT_REST), ("Breathing slowly, six breaths a minute, a swing of 16 and of 30 beats a minute", SLOW)):
        print()
        print(title)
        print(f"  {'packets lost':24s} {'seconds':>7s}   {'unnoticed: SDNN':>15s} {'RMSSD':>13s} {'pNN50':>13s}"
              f"   {'run ended there: SDNN':>21s} {'RMSSD':>13s} {'pNN50':>13s}   {'left out':>8s}")
        for in_a_row, places in LOSSES:
            seconds, ways, taken = trial(kinds, in_a_row, places)
            label = f"{places * in_a_row} ({places} x {in_a_row} in a row)" if in_a_row > 1 else f"{places}"
            cells = ["   ".join(f"{middle:+5.1f} ({far:4.1f})" for middle, far in ways[way]) for way in ("unnoticed", "ended")]
            print(f"  {label:24s} {seconds:7.1f}   {cells[0]:>45s}   {cells[1]:>51s}   {taken:8.1f}")
    print()
    print("seconds: how long the beats in the lost packets add up to, the average of the series; the beats fall")
    print("that far behind the clock. left out: how many more intervals the rules that mark and leave out took")
    print("from a series where the loss went unnoticed than from the same series with nothing lost, on average.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
