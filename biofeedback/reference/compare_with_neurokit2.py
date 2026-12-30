#!/usr/bin/env python3
"""Compare the reference of the three measures with NeuroKit2.

NeuroKit2 is an open toolbox many studies of heart-rate variability use. It
is a second opinion and not the truth: where the two differ, the description
in spec.md decides. Every case of cases/interval-measure-cases.json that has
two intervals or more is given to NeuroKit2's hrv_time as intervals in
milliseconds, and its SDNN, RMSSD and pNN50 are put beside the reference's.

One difference is known and is allowed for here: NeuroKit2 divides the count
of differences over 50 ms by the number of intervals, and the rule divides it
by the number of differences, which is one fewer. NeuroKit2's pNN50 is
therefore multiplied by intervals / (intervals − 1) before it is compared.

    pip install neurokit2
    python3 compare_with_neurokit2.py ../cases/interval-measure-cases.json

It is not one of the repository's checks: NeuroKit2 brings a hundred other
packages with it, and its numbers can change from one version to the next.
spec.md records the version this was last run with, and what came out.
"""
import importlib.util
import json
import sys
import warnings
from pathlib import Path

ALLOWED = 1e-9  # one part in a thousand million, as for the cases


def reference():
    module = importlib.util.spec_from_file_location(
        "reference_interval_measures", Path(__file__).resolve().parent / "reference_interval_measures.py")
    loaded = importlib.util.module_from_spec(module)
    module.loader.exec_module(loaded)
    return loaded


def apart(ours, theirs):
    """How far two numbers are apart, as a part of the larger one."""
    if ours == theirs:
        return 0.0
    return abs(ours - theirs) / max(abs(ours), abs(theirs))


def main(arguments):
    if len(arguments) != 2:
        print(__doc__)
        return 2
    try:
        import neurokit2
        import numpy
    except ImportError:
        print("This comparison needs the package neurokit2: pip install neurokit2")
        return 2
    with open(arguments[1], encoding="utf-8") as file:
        cases = json.load(file)["cases"]
    ours_from = reference()

    compared, left_out, stopped, wrong, furthest = 0, 0, 0, 0, 0.0
    for case in cases:
        intervals = case["intervals"]
        if len(intervals) < 2:
            left_out += 1
            continue
        ours = ours_from.measure(intervals)
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                theirs = neurokit2.hrv_time({"RRI": numpy.array([ours_from.to_ms(value) for value in intervals])})
        except Exception as fault:  # its other measures stop on some runs, and take these three with them
            stopped += 1
            print(f"\"{case['name']}\": NeuroKit2 stops ({type(fault).__name__}), nothing to compare")
            continue
        pairs = (
            ("sdnnMs", ours["sdnnMs"], float(theirs["HRV_SDNN"].iloc[0])),
            ("rmssdMs", ours["rmssdMs"], float(theirs["HRV_RMSSD"].iloc[0])),
            ("pnn50", ours["pnn50"], float(theirs["HRV_pNN50"].iloc[0]) * len(intervals) / (len(intervals) - 1)),
        )
        compared += 1
        for name, mine, other in pairs:
            distance = apart(mine, other)
            furthest = max(furthest, distance)
            if not distance < ALLOWED:
                wrong += 1
                print(f"\"{case['name']}\": {name} is {mine!r} here and {other!r} in NeuroKit2")

    print(f"NeuroKit2 {neurokit2.__version__}, numpy {numpy.__version__}: {compared} cases compared, "
          f"{left_out} left out for having fewer than two intervals, {stopped} on which NeuroKit2 stops; "
          f"{wrong} numbers apart by more than "
          f"one part in a thousand million; the furthest apart by {furthest:.1e} of its size")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
