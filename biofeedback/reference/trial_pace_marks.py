#!/usr/bin/env python3
"""The trial behind the rule on intervals that are far from the pace around them.

spec.md ("Intervals that are far from the pace around them") has a second
look for faults. The rule on faults holds an interval against the middle
of five neighbours, and where three of the five are faults it sees
nothing: a strap off the skin sends several intervals of many seconds, or
several short ones, one after the other. This rule holds every interval
against the middle of 21 neighbours as well, and marks it when it is far
from that by more than a share of it and by more than twice the spread of
91 neighbours. This script works out again the tables the rule was chosen
on:

    python3 trial_pace_marks.py

It makes series of intervals as trial_runs_together.py does, five minutes
each, and puts faults into them in two ways: the strap off the skin, which
is a few short intervals, then intervals of many seconds, then a few short
ones again; and the disturbed stretches of trial_close_marks.py. Every
interval sent is known to be a real one or a fault. Each way of marking is
followed by the rule on marks that are close, with its seven. What is said
for each: how many faults are still measured, how many real beats are
lost, and how far SDNN and RMSSD are from those of the series before the
faults.

Other tables are the cost where nothing is wrong: a heart rate that is a
pure wave with a wide swing, a slow breathing that begins in the middle of
a recording, and a heart that speeds up. The last ones are the strap off
the skin in slow breathing, where the swing is wide and the rule sees
less.

These are made-up series, not recordings. How a strap behaves off the skin
is taken from one recording and is a guess beyond it. The series are drawn
with Python's random numbers from a fixed start.

Needs nothing beyond Python 3, and the references and trials beside it.
"""
import math
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import reference_close_marks as close_rule           # noqa: E402
import reference_interval_marks as marks_rule        # noqa: E402
import reference_interval_measures as measures_rule  # noqa: E402
import reference_pace_marks as pace_rule             # noqa: E402
import reference_recording_measures as recording     # noqa: E402
import trial_close_marks as bursts                   # noqa: E402
import trial_interval_marks as waves                 # noqa: E402
import trial_runs_together as series                 # noqa: E402

SERIES_OF_EACH_KIND = 15
PACE = 21      # neighbours the middle is taken of: the interval, ten before, ten after
SPREAD = 91    # neighbours the spread is taken of: the interval, 45 before, 45 after
SHARE = marks_rule.SHARE
TIMES = 2      # how many times the spread an interval has to be from the middle


def twice_the_middles(sent, width):
    """For every interval, twice the middle of its neighbours: itself and as many either side as there are."""
    either_side, doubled = width // 2, []
    for place in range(len(sent)):
        near = sorted(sent[max(0, place - either_side):place + either_side + 1])
        doubled.append(near[(len(near) - 1) // 2] + near[len(near) // 2])
    return doubled


def spreads(sent, width):
    """For every interval, the spread of its neighbours: in order, the one three quarters up less the one a quarter up."""
    either_side, wide = width // 2, []
    for place in range(len(sent)):
        near = sorted(sent[max(0, place - either_side):place + either_side + 1])
        wide.append(near[(3 * len(near)) // 4] - near[len(near) // 4])
    return wide


def far_from_the_pace(sent, share=SHARE, times=TIMES, pace=PACE, spread=SPREAD):
    """The rule, with widths of its own to try: far from the middle of the pace by more than a share of it, and by more than so many spreads."""
    doubled = twice_the_middles(sent, pace)
    wide = spreads(sent, spread) if times else [0] * len(sent)
    return [abs(2 * interval - middle) * 100 > share * middle and abs(2 * interval - middle) > 2 * times * around
            for interval, middle, around in zip(sent, doubled, wide)]


def outside(sent, shortest_ms, longest_ms):
    """Limits on what an interval can be: shorter than one or longer than the other, in milliseconds."""
    return [interval * 125 < shortest_ms * 128 or interval * 125 > longest_ms * 128 for interval in sent]


def nothing_more(sent):
    return [False] * len(sent)


WAYS = [
    ("the two rules as they are", nothing_more),
    ("and limits of 300 and 2000 ms", lambda sent: outside(sent, 300, 2000)),
    ("and limits of 400 and 1500 ms", lambda sent: outside(sent, 400, 1500)),
    ("and the pace, a share of 25, no spread", lambda sent: far_from_the_pace(sent, 25, 0)),
    ("and the pace, a share of 50, no spread", lambda sent: far_from_the_pace(sent, 50, 0)),
    ("and the pace, 25 and 1 spread", lambda sent: far_from_the_pace(sent, 25, 1)),
    ("and the pace, 25 and 2 spreads (the rule)", far_from_the_pace),
    ("and the pace, 25 and 3 spreads", lambda sent: far_from_the_pace(sent, 25, 3)),
    ("and the pace, 25 and 2 spreads of 51", lambda sent: far_from_the_pace(sent, 25, 2, PACE, 51)),
    ("and the pace of 11, 25 and 2 spreads", lambda sent: far_from_the_pace(sent, 25, 2, 11)),
    ("and the pace of 41, 25 and 2 spreads", lambda sent: far_from_the_pace(sent, 25, 2, 41)),
]
WIDEST = max(len(name) for name, _ in WAYS)


def marked(sent, way):
    """The marks of the rule on faults, with those of one more way of marking."""
    return [one or other for one, other in zip(marks_rule.marks(sent), way(sent))]


LONG = 2150  # units, a little over two seconds: no interval of the time off the skin is shorter


def off_the_skin(chance, clean, times):
    """A strap taken off the skin: some short intervals, intervals of many seconds, some short ones again.

    Every interval sent is made of the beats it covers, so that the
    intervals still add up to the time that went by, as those of a strap do.
    """
    sent, faulty, place = [], [], 0
    starts = sorted(chance.sample(range(20, len(clean) - 60, 45), times))
    while place < len(clean):
        if not starts or place < starts[0]:
            sent.append(clean[place])
            faulty.append(False)
            place += 1
            continue
        starts.pop(0)
        before, gone, after = chance.randint(1, 3), chance.randint(8, 40), chance.randint(1, 3)
        # A beat seen in two parts, one to three times.
        for real in clean[place:place + before]:
            first = round(real * chance.uniform(0.3, 0.6))
            sent.extend((first, real - first))
            faulty.extend((True, True))
        place += before
        # The beats the strap did not see, sent as one to four intervals.
        unseen = sum(clean[place:place + gone])
        place += gone
        cuts = [0.0] + sorted(chance.uniform(0.15, 0.85) for _ in range(chance.randint(0, 3))) + [1.0]
        pieces = [round(unseen * (cut - last)) for last, cut in zip(cuts, cuts[1:])]
        pieces[-1] += unseen - sum(pieces)
        while len(pieces) > 1 and min(pieces) < LONG:
            # A piece too short to be one of these goes to the piece beside it.
            shortest = pieces.index(min(pieces))
            taken = pieces.pop(shortest)
            pieces[max(0, shortest - 1)] += taken
        sent.extend(pieces)
        faulty.extend([True] * len(pieces))
        for real in clean[place:place + after]:
            first = round(real * chance.uniform(0.3, 0.6))
            sent.extend((first, real - first))
            faulty.extend((True, True))
        place += after
    return sent, faulty


IN_BREATHING = ("the two rules as they are", "and the pace, a share of 25, no spread", "and the pace, 25 and 1 spread",
                "and the pace, 25 and 2 spreads (the rule)", "and the pace, 25 and 3 spreads")


def with_faults(title, make, start, kinds=series.KINDS, only=None):
    """One table: every way of marking on the same series with faults."""
    chance = random.Random(start)
    ways = [(name, way) for name, way in WAYS if only is None or name in only]
    tally = {name: {"faults": 0, "measured": 0, "real": 0, "lost": 0, "sdnn": [], "rmssd": []} for name, _ in ways}
    for kind in kinds:
        for _ in range(SERIES_OF_EACH_KIND * len(series.KINDS) // len(kinds)):
            clean = series.beats(chance, *kind)
            true = measures_rule.measure(clean)
            sent, faulty = make(chance, clean)
            for name, way in ways:
                out = close_rule.left_out(marked(sent, way))
                found = recording.measure(marks_rule.runs_left(sent, out))
                row = tally[name]
                row["faults"] += sum(faulty)
                row["measured"] += sum(1 for is_fault, is_out in zip(faulty, out) if is_fault and not is_out)
                row["real"] += len(faulty) - sum(faulty)
                row["lost"] += sum(1 for is_fault, is_out in zip(faulty, out) if is_out and not is_fault)
                row["sdnn"].append((found["sdnnMs"] - true["sdnnMs"]) * 100 / true["sdnnMs"])
                row["rmssd"].append((found["rmssdMs"] - true["rmssdMs"]) * 100 / true["rmssdMs"])
    print(f"{title}, {len(series.KINDS) * SERIES_OF_EACH_KIND} series:")
    print(f"  {'':{WIDEST}}  faults still   real beats   SDNN, the middle     RMSSD, the middle")
    print(f"  {'':{WIDEST}}  measured       lost         (9 series in 10)     (9 series in 10)")
    for name, _ in ways:
        row = tally[name]
        sdnn, sdnn_far = series.middle_and_far(row["sdnn"])
        rmssd, rmssd_far = series.middle_and_far(row["rmssd"])
        print(f"  {name:{WIDEST}}  {row['measured'] * 100 / row['faults']:6.1f} %      {row['lost'] * 100 / row['real']:6.2f} %    "
              f"{sdnn:+7.1f} % ({sdnn_far:6.1f})   {rmssd:+7.1f} % ({rmssd_far:6.1f})")
    print()


def where_nothing_is_wrong():
    """A heart rate that is a pure wave: real beats left out, by the swing."""
    swings = (20, 30, 40, 50, 60)
    print("Where nothing is wrong, real beats left out in percent, a pure wave by its swing in beats a minute:")
    print(f"  {'':{WIDEST}}  " + "".join(f"{swing:8d}" for swing in swings))
    for name, way in WAYS:
        cells = []
        for swing in swings:
            lost = beats = 0
            for rate in waves.RATES:
                for breaths in waves.BREATHS:
                    sent = waves.beats(rate, swing, breaths)
                    lost += sum(close_rule.left_out(marked(sent, way)))
                    beats += len(sent)
            cells.append(f"{lost * 100 / beats:8.1f}")
        print(f"  {name:{WIDEST}}  " + "".join(cells))
    print()


def a_wave_that_begins(rate, swing_before, swing_after, breaths=6.0, seconds=300):
    """Two and a half minutes of a narrow swing, then slow breathing with a wide one."""
    time, sent = 0.0, []
    while time < seconds:
        swing = swing_before if time < seconds / 2 else swing_after
        now = rate + swing / 2 * math.sin(2 * math.pi * breaths / 60 * time)
        interval = round(60 / now * 1024)
        sent.append(interval)
        time += interval / 1024
    return sent


def a_heart_that_speeds_up(rise, within, seconds=120):
    """From 60 beats a minute up by `rise` within so many seconds, and staying there."""
    time, sent = 0.0, []
    while time < seconds:
        climbed = min(1.0, max(0.0, (time - 40) / within)) if within else float(time >= 40)
        now = 60 + rise * climbed + 3 * math.sin(2 * math.pi * 0.25 * time)
        interval = round(60 / now * 1024)
        sent.append(interval)
        time += interval / 1024
    return sent


def where_the_pace_changes():
    """Real beats marked where the heart changes what it does: no fault is in these series."""
    changes = ([(f"breathing slowly begins, swing {swing}", [a_wave_that_begins(rate, 4, swing) for rate in (60, 75)])
                for swing in (20, 30, 40)]
               + [(f"up by {rise} within {within} s", [a_heart_that_speeds_up(rise, within)])
                  for rise, within in ((30, 0), (60, 0), (40, 10), (60, 10), (60, 30))])
    print("Where the pace changes and nothing is wrong, real beats marked (a count):")
    for title, _ in changes:
        print(f"  {title}")
    print(f"  {'':{WIDEST}}  " + "".join(f"{place + 1:6d}" for place in range(len(changes))))
    for name, way in WAYS:
        cells = [f"{sum(sum(marked(sent, way)) for sent in all_sent):6d}" for _, all_sent in changes]
        print(f"  {name:{WIDEST}}  " + "".join(cells))
    print()


def main():
    # The rule as it is tried here is the reference's.
    chance = random.Random(0)
    for kind in series.KINDS:
        clean = series.beats(chance, *kind)
        sent, faulty = off_the_skin(chance, clean, 2)
        # The made-up strap keeps the time: nothing is added and nothing lost.
        assert sum(sent) == sum(clean) and len(sent) == len(faulty)
        assert all(interval >= LONG or interval < 1024 for interval, is_fault in zip(sent, faulty) if is_fault)
        assert far_from_the_pace(sent) == pace_rule.far_from_pace(sent)
        assert far_from_the_pace(sent, 20, 3) == pace_rule.far_from_pace(sent, 20, 3)
        assert marked(sent, far_from_the_pace) == pace_rule.marks(sent)
    assert (PACE, SPREAD, TIMES) == (2 * pace_rule.PACE_EITHER_SIDE + 1, 2 * pace_rule.SPREAD_EITHER_SIDE + 1, pace_rule.SPREADS)

    where_nothing_is_wrong()
    where_the_pace_changes()
    with_faults("The strap off the skin twice in five minutes", lambda chance, clean: off_the_skin(chance, clean, 2), 7)
    with_faults("Four disturbed stretches in five minutes, as in trial_close_marks.py",
                lambda chance, clean: bursts.disturbed(chance, clean, 4, 1), 104)
    for swing in (16, 30, 40):
        breathing = [(rate, swing, 6.0, jitter) for rate in (60, 75) for jitter in (12, 30)]
        with_faults(f"The strap off the skin twice, breathing slowly with a swing of {swing}",
                    lambda chance, clean: off_the_skin(chance, clean, 2), 7 + swing, breathing, IN_BREATHING)
    return 0


if __name__ == "__main__":
    sys.exit(main())
