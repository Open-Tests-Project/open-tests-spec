#!/usr/bin/env python3
"""Reference implementation of the three tables an app exports.

It is written apart from any app, from the description in spec.md ("What is
saved"), and turns saved sessions (open-tests/iat-session, version 1) into the
trials table, the sessions table and the codebook. Every app must write the
same three files, byte for byte, from the same sessions: export/sessions.json
gives export/trials.csv, export/sessions.csv and export/codebook.csv.

    python3 reference_export.py trials sessions.json > trials.csv
    python3 reference_export.py sessions sessions.json > sessions.csv
    python3 reference_export.py codebook sessions.json > codebook.csv

Before it writes a table it scores every session again from its trials and
stops when a saved score is not the one the trials give.

Its home is the folder iat/reference/ of the shared repository.

How a number is written. A decimal number has a fixed count of decimals and a
dot. It is rounded from the shortest decimal text that reads back as the same
number (864.55, not the 864.549999... a computer holds for it), to the
nearest, and when it lies exactly between two, to the even digit: 864.55 is
864.6 and 498.85 is 498.8. A negative number that rounds to zero keeps its
sign. This is what the iOS app writes; C's printf and Java's String.format
each differ from it for some numbers that end in a 5.

One figure has its own rule: the length of a session, duration_s, is worked
out in whole milliseconds from the two saved times, and half a tenth rounds
up (239 650 ms is 239.7).
"""
import json
import math
import sys
from datetime import datetime, timezone
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal

TRIAL_COLUMNS = [
    "session_id", "participant", "test_id", "test_version", "language", "started_at",
    "reference_pairing_first", "block", "block_scored", "block_left", "block_right",
    "trial", "stimulus", "category", "role", "correct_side",
    "onset_ms", "first_latency_ms", "latency_ms", "errors", "time_point", "response_input",
]

SESSION_COLUMNS = [
    "session_id", "participant", "test_id", "test_version", "language", "started_at", "finished_at",
    "duration_s", "reference_pairing_first", "left_target", "left_attribute",
    "valid", "d_score", "raw_d", "band", "scored_trials", "fast_trials", "errors", "score_error",
    "device_model", "system", "system_version", "display_hz", "app_version", "app_build",
    "window_width", "window_height", "text_scale",
    "test_file_sha256", "time_point", "response_input",
    "error_rate", "slow_trials", "mean_latency_ms", "d_odd", "d_even",
    "measurement_version",
]

CODEBOOK_COLUMNS = ["file", "column", "type", "description"]

# What each column holds: its type and its description, as the codebook gives them.
IN_BOTH = {
    "session_id": ("text", "Identifier of the session (a UUID). The same in the trials file and in the sessions file."),
    "participant": ("text", "The participant code the researcher typed. May be empty."),
    "test_id": ("text", "Identifier of the test that was given."),
    "test_version": ("text", "Version of the test that was given."),
    "language": ("text", "Language the test was given in, as a language code (en, it)."),
    "started_at": ("timestamp", "When the session started: ISO 8601, UTC, with milliseconds."),
    "reference_pairing_first": ("flag", "1 when the first scored block paired the reference target with the reference attribute, 0 when it showed the reversed pairing first."),
    "errors": ("integer", "Wrong responses. In the trials file: before the correct response of this trial. In the sessions file: in the whole session, all blocks."),
    "time_point": ("text", "The researcher's label for when in the study the session took place (for example before, after, 2). Empty when none was set."),
    "response_input": ("text", "What the participant answered with: touch (the two buttons on the screen) or keyboard (two keys of a hardware keyboard)."),
}

IN_TRIALS = {
    "block": ("integer", "Number of the block, from 1."),
    "block_scored": ("flag", "1 when the block counts for the score."),
    "block_left": ("text", "Identifiers of the categories shown on the left in this block, joined by +."),
    "block_right": ("text", "Identifiers of the categories shown on the right in this block, joined by +."),
    "trial": ("integer", "Position of the trial in its block, from 1."),
    "stimulus": ("text", "The word that was shown, or the name of the picture."),
    "category": ("text", "Identifier of the category the word belongs to."),
    "role": ("text", "Whether that category is a target or an attribute."),
    "correct_side": ("text", "The side of the correct response: left or right."),
    "onset_ms": ("number", "When the word appeared, in milliseconds since the first word of the session."),
    "first_latency_ms": ("number", "Milliseconds from the word's appearance to the first response, right or wrong."),
    "latency_ms": ("number", "Milliseconds from the word's appearance to the correct response, including the time taken to correct a wrong one. The score uses this latency."),
}

IN_SESSIONS = {
    "finished_at": ("timestamp", "When the session ended: ISO 8601, UTC, with milliseconds."),
    "duration_s": ("number", "Seconds from the start of the session to its end, to the nearest tenth; half a tenth rounds up."),
    "left_target": ("text", "Identifier of the target category that started on the left."),
    "left_attribute": ("text", "Identifier of the attribute category that started on the left."),
    "valid": ("flag", "1 when the session can be scored: not too many of its responses were faster than the fast limit of the scoring rules. Empty when no score could be computed (see score_error)."),
    "d_score": ("number", "The D score in the reference direction of the test: positive when the reference pairing was answered faster. Empty when the session is not valid."),
    "raw_d": ("number", "The D score as computed from the blocks, before it is turned to the reference direction: positive when the first block of each pair was answered faster."),
    "band": ("integer", "The interpretation band of d_score: 0 is the strongest association in the reference direction, the middle band is little or none, the last is the strongest in the opposite direction."),
    "scored_trials": ("integer", "Trials the score is computed from: those of the scored blocks that the scoring rules do not leave out."),
    "fast_trials": ("integer", "Trials of the scored blocks faster than the fast limit of the scoring rules."),
    "score_error": ("text", "Why no score could be computed. Empty otherwise."),
    "device_model": ("text", "Hardware identifier of the device, for example iPhone17,3."),
    "system": ("text", "Operating system of the device."),
    "system_version": ("text", "Version of the operating system."),
    "display_hz": ("number", "Highest refresh rate of the display, in Hz. One frame at this rate is the resolution of the onset times."),
    "app_version": ("text", "Version of the app."),
    "app_build": ("text", "Build number of the app."),
    "window_width": ("number", "Width of the app's window when the session started, in points on iOS and in dp on Android: a size of the layout, not millimetres. Empty when the session does not say."),
    "window_height": ("number", "Height of the app's window when the session started, in the same unit as window_width."),
    "text_scale": ("number", "The system's text size setting when the session started, as the factor it applies to ordinary body text: 1.00 when untouched. Larger text may be scaled by less. Empty when the session does not say."),
    "test_file_sha256": ("text", "SHA-256 of the file the test was loaded from, in lowercase hexadecimal. Empty for the tests that come with the app."),
    "error_rate": ("number", "Share of the trials of the scored blocks with at least one wrong response, from 0 to 1."),
    "slow_trials": ("integer", "Trials of the scored blocks slower than the upper limit of the scoring rules, which the score leaves out."),
    "mean_latency_ms": ("number", "Mean latency, in milliseconds, of the trials the score is computed from."),
    "d_odd": ("number", "D from the odd-numbered trials of each scored block, in the reference direction. With d_even, for the split-half reliability of a sample. Empty when the session is not valid."),
    "d_even": ("number", "D from the even-numbered trials of each scored block, in the reference direction. Empty when the session is not valid."),
    "measurement_version": ("integer", "The app's measurement version: a whole number the app raises only when a change touches what is measured (the timing, what is shown and where, the procedure, how an answer is taken). Sessions of one app with one number were measured in the same way, whatever the app's version. Empty when the session does not say."),
}

PAIR_DESCRIPTION = (
    "The ratio of pair %s of the scored blocks on its own, in the reference direction. With per-pair "
    "scoring, d_score is the mean of these. Empty when the session is not valid or the test has fewer pairs."
)

LINE_BREAKS = "\n\r\x0b\x0c\x85\u2028\u2029"


# Writing values

def rounded(decimal, decimals):
    text = format(decimal.quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_EVEN), "f")
    return text


def number(value, decimals):
    """A fixed number of decimals with a dot; empty for a value that is absent."""
    if value is None:
        return ""
    return rounded(Decimal(repr(float(value))), decimals)


def whole(value):
    """A whole number without a fraction, also when the file writes it as 3.0."""
    return str(int(value))


def flag(value):
    return "1" if value else "0"


def milliseconds(stamp):
    """Whole milliseconds since 1970 of a time like 2027-01-15T08:00:00.000Z.
    An app writes Z; a time with an offset, like +01:00, is read as the same moment."""
    offset = 0
    if stamp[-6:-5] in ("+", "-") and stamp[-3] == ":":
        offset = (int(stamp[-5:-3]) * 3600 + int(stamp[-2:]) * 60) * (-1 if stamp[-6] == "-" else 1)
        stamp = stamp[:-6]
    whole, _, fraction = stamp.rstrip("Z").partition(".")
    seconds = int(datetime.strptime(whole, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp()) - offset
    part = Decimal("0." + fraction) if fraction else Decimal(0)
    return seconds * 1000 + int((part * 1000).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def timestamp(stamp):
    """ISO 8601 in UTC with milliseconds, whatever precision the record has."""
    total = milliseconds(stamp)
    whole = datetime.fromtimestamp(total // 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    return "%s.%03dZ" % (whole, total % 1000)


def duration(started, finished):
    """Seconds with one decimal, from whole milliseconds; half a tenth rounds up."""
    tenths = (milliseconds(finished) - milliseconds(started) + 50) // 100
    return ("-" if tenths < 0 else "") + "%d.%d" % divmod(abs(tenths), 10)


def csv(rows):
    """RFC 4180: a field with a comma, a quote or a line break is quoted, and its quotes doubled."""
    def field(text):
        if any(character in text for character in ',"' + LINE_BREAKS):
            return '"' + text.replace('"', '""') + '"'
        return text
    return "".join(",".join(field(value) for value in row) + "\n" for row in rows)


def response_input(record):
    """What the participant answered with. A session saved before there was a choice was answered by touch."""
    return record["environment"].get("responseInput") or "touch"


def oldest_first(records):
    return sorted(records, key=lambda record: milliseconds(record["startedAt"]))


# Scoring (spec.md, "Scoring")

class NoScore(Exception):
    pass


def mean(values):
    total = 0.0
    for value in values:
        total += value
    return total / len(values)


def deviation(values, kind):
    middle = mean(values)
    squares = 0.0
    for value in values:
        squares += (value - middle) * (value - middle)
    return math.sqrt(squares / (len(values) if kind == "population" else len(values) - 1))


def scored_blocks(rules):
    """The blocks of the pairs, each once, in the order the pairs name them."""
    blocks = []
    for pair in rules["pairs"]:
        for block in pair:
            if block not in blocks:
                blocks.append(block)
    return blocks


def ratio(first, second, rules):
    """(mean of the second - mean of the first) / standard deviation of both together."""
    if not first or not second or len(first) + len(second) < 2:
        raise NoScore("too few trials")
    spread = deviation(first + second, rules["standardDeviation"])
    if not spread > 0:
        raise NoScore("the trials do not differ")
    return (mean(second) - mean(first)) / spread


def kept(latencies, rules):
    """The latencies a score is computed from: not the slow ones, and not those under dropBelowMs."""
    low = rules.get("dropBelowMs")
    return {
        block: [value for value in latencies.get(block, [])
                if value <= rules["dropAboveMs"] and (low is None or value >= low)]
        for block in scored_blocks(rules)
    }


def raw_d(latencies, rules):
    """D before it is turned to the reference direction, from latencies already sifted."""
    pairs = rules["pairs"]
    if (rules.get("pooling") or "perPair") == "pooled":
        first = [value for pair in pairs for value in latencies[pair[0]]]
        second = [value for pair in pairs for value in latencies[pair[1]]]
        return ratio(first, second, rules)
    return mean([ratio(latencies[pair[0]], latencies[pair[1]], rules) for pair in pairs])


def band(d, thresholds):
    descending = sorted(thresholds, reverse=True)
    for index, limit in enumerate(descending):
        if d >= limit:
            return index
    middle = len(descending)
    if not descending:
        return 0
    if d >= -descending[-1]:
        return middle
    for index, limit in enumerate(sorted(thresholds)[1:]):
        if d >= -limit:
            return middle + 1 + index
    return 2 * len(descending)


def by_block(trials):
    latencies = {}
    for trial in trials:
        latencies.setdefault(trial["block"], []).append(float(trial["latencyMs"]))
    return latencies


def orientation(record):
    return 1.0 if record["referencePairingFirst"] else -1.0


def score(record):
    """The score the trials give, or None when a scored block has no trials."""
    rules = record["scoring"]
    latencies = by_block(record["trials"])
    blocks = scored_blocks(rules)
    if any(block not in latencies for block in blocks):
        return None
    in_time = {block: [value for value in latencies[block] if value <= rules["dropAboveMs"]] for block in blocks}
    count = sum(len(values) for values in in_time.values())
    fast = sum(1 for values in in_time.values() for value in values if value < rules["fastBelowMs"])
    if fast > math.floor(count * rules["maxFastProportion"] + 1e-9):
        return {"isValid": False, "trialCount": count, "fastCount": fast}
    sifted = kept(latencies, rules)
    try:
        raw = raw_d(sifted, rules)
    except NoScore:
        return None
    d = raw * orientation(record)
    return {"isValid": True, "trialCount": sum(len(values) for values in sifted.values()), "fastCount": fast,
            "rawD": raw, "d": d, "band": band(d, rules["thresholds"])}


def verify(records):
    """Stops when a saved score is not the one the trials give."""
    for record in records:
        saved, again = record.get("score"), score(record)
        if (saved is None) != (again is None):
            sys.exit("session %s: the saved score and the trials disagree on whether there is a score" % record["id"])
        if saved is None:
            if not record.get("scoreError"):
                sys.exit("session %s: no score and no reason" % record["id"])
            continue
        for key in ("isValid", "trialCount", "fastCount", "band"):
            if saved.get(key) != again.get(key):
                sys.exit("session %s: %s is saved as %r, the trials give %r"
                         % (record["id"], key, saved.get(key), again.get(key)))
        for key in ("rawD", "d"):
            a, b = saved.get(key), again.get(key)
            if (a is None) != (b is None) or (a is not None and abs(a - b) > 1e-9):
                sys.exit("session %s: %s is saved as %r, the trials give %r" % (record["id"], key, a, b))


def quality(record):
    """The figures that follow from the trials (spec.md, "Quality and reliability")."""
    rules = record["scoring"]
    blocks = scored_blocks(rules)
    scored = [trial for trial in record["trials"] if trial["block"] in blocks]
    saved = record.get("score") or {}
    valid = saved.get("isValid") is True and saved.get("d") is not None

    def part(keep):
        if not valid:
            return None
        try:
            return raw_d(kept(by_block([trial for trial in scored if keep(trial)]), rules), rules) * orientation(record)
        except NoScore:
            return None

    sifted = kept(by_block(scored), rules)
    used = [value for block in blocks for value in sifted[block]]
    pairs = []
    for pair in rules["pairs"]:
        try:
            pairs.append(ratio(sifted[pair[0]], sifted[pair[1]], rules) * orientation(record) if valid else None)
        except NoScore:
            pairs.append(None)
    return {
        "errorRate": sum(1 for trial in scored if trial["errors"] > 0) / len(scored) if scored else None,
        "slowTrials": sum(1 for trial in scored if trial["latencyMs"] > rules["dropAboveMs"]),
        "meanLatencyMs": mean(used) if used else None,
        "dOdd": part(lambda trial: trial["trial"] % 2 == 1),
        "dEven": part(lambda trial: trial["trial"] % 2 == 0),
        "dPairs": pairs,
    }


# The three tables

def pair_columns(records):
    """One d_pair_ column for each pair of the test with the most pairs, and never fewer than two."""
    return max([2] + [len(record["scoring"]["pairs"]) for record in records])


def session_columns(records):
    return SESSION_COLUMNS + ["d_pair_%d" % (index + 1) for index in range(pair_columns(records))]


def trial_rows(records):
    rows = [TRIAL_COLUMNS]
    for record in oldest_first(records):
        test = record["test"]
        blocks = {block["number"]: block for block in record["blocks"]}
        for trial in record["trials"]:
            block = blocks.get(trial["block"])
            rows.append([
                record["id"].upper(), record["participant"], test["id"], test["version"], test["language"],
                timestamp(record["startedAt"]), flag(record["referencePairingFirst"]), whole(trial["block"]),
                flag(block["isScored"]) if block else "",
                "+".join(block["left"]) if block else "", "+".join(block["right"]) if block else "",
                whole(trial["trial"]), trial["stimulus"], trial["categoryID"], trial["role"], trial["correctSide"],
                number(trial["onsetMs"], 1), number(trial["firstLatencyMs"], 1), number(trial["latencyMs"], 1),
                whole(trial["errors"]), record.get("timePoint") or "", response_input(record),
            ])
    return rows


def session_rows(records):
    rows = [session_columns(records)]
    for record in oldest_first(records):
        test, sides, environment = record["test"], record["sides"], record["environment"]
        saved = record.get("score")
        figures = quality(record)
        row = [
            record["id"].upper(), record["participant"], test["id"], test["version"], test["language"],
            timestamp(record["startedAt"]), timestamp(record["finishedAt"]),
            duration(record["startedAt"], record["finishedAt"]), flag(record["referencePairingFirst"]),
            sides["targets"][0] if sides["targets"] else "", sides["attributes"][0] if sides["attributes"] else "",
            flag(saved["isValid"]) if saved else "",
            number(saved.get("d"), 6) if saved else "", number(saved.get("rawD"), 6) if saved else "",
            whole(saved["band"]) if saved and saved.get("band") is not None else "",
            whole(saved["trialCount"]) if saved else "", whole(saved["fastCount"]) if saved else "",
            whole(sum(trial["errors"] for trial in record["trials"])), record.get("scoreError") or "",
            environment["deviceModel"], environment["system"], environment["systemVersion"],
            number(environment.get("displayHz"), 0), environment["appVersion"], environment["appBuild"],
            number(environment.get("windowWidth"), 1), number(environment.get("windowHeight"), 1),
            number(environment.get("textScale"), 2),
            test.get("fileSHA256") or "", record.get("timePoint") or "", response_input(record),
            number(figures["errorRate"], 6), str(figures["slowTrials"]), number(figures["meanLatencyMs"], 1),
            number(figures["dOdd"], 6), number(figures["dEven"], 6),
            whole(environment["measurementVersion"]) if environment.get("measurementVersion") is not None else "",
        ]
        ratios = figures["dPairs"]
        row += [number(ratios[index] if index < len(ratios) else None, 6) for index in range(pair_columns(records))]
        rows.append(row)
    return rows


def codebook_rows(records):
    rows = [CODEBOOK_COLUMNS]
    for file, columns, own in (("trials", TRIAL_COLUMNS, IN_TRIALS), ("sessions", session_columns(records), IN_SESSIONS)):
        for column in columns:
            if column.startswith("d_pair_"):
                kind, description = "number", PAIR_DESCRIPTION % column[len("d_pair_"):]
            else:
                kind, description = own.get(column) or IN_BOTH[column]
            rows.append([file, column, kind, description])
    return rows


TABLES = {"trials": trial_rows, "sessions": session_rows, "codebook": codebook_rows}


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in TABLES:
        sys.exit("usage: reference_export.py trials|sessions|codebook sessions.json")
    with open(sys.argv[2], encoding="utf-8") as file:
        records = json.load(file)
    if isinstance(records, dict):
        records = [records]
    for record in records:
        if record.get("format") != "open-tests/iat-session" or record.get("formatVersion") != 1:
            sys.exit("not a session of open-tests/iat-session, version 1")
    verify(records)
    sys.stdout.buffer.write(csv(TABLES[sys.argv[1]](records)).encode("utf-8"))


if __name__ == "__main__":
    main()
