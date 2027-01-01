#!/usr/bin/env python3
"""Reference implementation of the record between two marks.

It is written apart from any app, from the description in spec.md ("The
record between two marks"). A recording is one signal as samples, each with
the time it was taken at; the times need not be evenly spaced, as a
camera's are not. Two marks say where one repetition starts and ends. The
record is so many values at evenly spaced times from the first mark to the
second, each on the straight line between the two samples around it.
cases/record-cut-cases.json holds recordings with their marks and what this
reference makes of them, or why it refuses them; an implementation gives
the same to within a thousand-millionth.

    python3 reference_record_cut.py record-cut-cases.json

prints the file with "gives" or "refused" worked out again for every case,
which is how a new case gets its answer.

Its home is the folder speech/reference/ of the shared repository.
"""
import bisect
import json
import math
import sys

SETTINGS = ("values", "longestGapMs")
MOST_VALUES = 10000
LATEST = 86400000   # a day in milliseconds: no time is later
FARTHEST = 1000000  # no value is further from zero than this


def number(value):
    """Whether a value is a number; true and false are not, nor is one too large to write."""
    return type(value) is int or (type(value) is float and math.isfinite(value))


def a_time(value):
    return number(value) and 0 <= value <= LATEST


def sample_refusal(sample, before):
    """Why one sample is refused, given the time of the one before it, or None."""
    if not isinstance(sample, list) or len(sample) != 2:
        return "sample"
    if not a_time(sample[0]):
        return "time"
    if not number(sample[1]) or not -FARTHEST <= sample[1] <= FARTHEST:
        return "value"
    if before is not None and sample[0] <= before:
        return "order"
    return None


def refusal(settings, samples, start, end):
    """Why the settings, the recording or the marks are refused, or None when they are not."""
    if not isinstance(settings, dict) or set(settings) != set(SETTINGS):
        return "settings"
    if type(settings["values"]) is not int or not 2 <= settings["values"] <= MOST_VALUES:
        return "values"
    if not number(settings["longestGapMs"]) or not 0 < settings["longestGapMs"] <= LATEST:
        return "longest-gap"
    if not isinstance(samples, list):
        return "samples"
    if len(samples) < 2:
        return "too-few-samples"
    before = None
    for sample in samples:
        reason = sample_refusal(sample, before)
        if reason:
            return reason
        before = sample[0]
    if not a_time(start) or not a_time(end):
        return "marks"
    if end <= start:
        return "no-length"
    if start < samples[0][0] or end > samples[-1][0]:
        return "outside"
    for earlier, later in zip(samples, samples[1:]):
        # Two samples with any of the record between them, and too far apart.
        if earlier[0] < end and later[0] > start and later[0] - earlier[0] > settings["longestGapMs"]:
            return "gap"
    return None


def cut(settings, samples, start, end):
    """The record between two marks. It is to be called when nothing is refused."""
    values = settings["values"]
    times = [sample[0] for sample in samples]
    record = []
    for place in range(values):
        at = start + (end - start) * place / (values - 1)
        # The last sample at or before this time, and never the very last one.
        before = min(bisect.bisect_right(times, at) - 1, len(samples) - 2)
        share = (at - times[before]) / (times[before + 1] - times[before])
        record.append(samples[before][1] + (samples[before + 1][1] - samples[before][1]) * share)
    return {
        "values": record,
        "durationMs": end - start,
        "samples": sum(1 for time in times if start <= time <= end),
    }


def answer(case):
    """A case with its answer worked out again."""
    worked = {key: case[key] for key in ("name", "settings", "samples", "startMs", "endMs")}
    reason = refusal(case["settings"], case["samples"], case["startMs"], case["endMs"])
    if reason:
        worked["refused"] = reason
    else:
        worked["gives"] = cut(case["settings"], case["samples"], case["startMs"], case["endMs"])
    return worked


def main(arguments):
    if len(arguments) != 2:
        print(__doc__)
        return 2
    with open(arguments[1], encoding="utf-8") as file:
        cases = json.load(file)
    cases["cases"] = [answer(case) for case in cases["cases"]]
    print(json.dumps(cases, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
