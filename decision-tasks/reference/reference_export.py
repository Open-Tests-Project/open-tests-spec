#!/usr/bin/env python3
"""Reference implementation of the three tables an app exports.

It is written apart from any app, from the description in spec.md ("The
tables"), and turns saved sessions (open-tests/decision-session, version 1)
into the sessions table, the scores table and the choices table. Every app
must write the same three files, byte for byte, from the same sessions:
export/sessions.json gives export/sessions.csv, export/scores.csv and
export/choices.csv.

    python3 reference_export.py sessions sessions.json > sessions.csv
    python3 reference_export.py scores sessions.json > scores.csv
    python3 reference_export.py choices sessions.json > choices.csv

Before it writes a table it works every session out again from its parts, its
seed and its answers, and stops when a part is not one that a test file can
have, or when an amount, a side, a point or a score that was saved is not the
one they give.
"""
import json
import math
import sys
from datetime import datetime, timezone
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal
from pathlib import Path

sys.dont_write_bytecode = True  # nothing is left beside the reference
sys.path.insert(0, str(Path(__file__).resolve().parent))
import reference_choices as choices_of
import reference_definition as definition

EVERY_TABLE = ["session_id", "participant", "time_point", "test_id", "test_version", "language", "started_at"]

SESSION_COLUMNS = EVERY_TABLE + [
    "finished_at", "duration_s", "rewards", "completed", "choices", "answered", "interruptions",
    "seed", "seed_fixed",
    "device_model", "system", "system_version", "display_hz", "app_version", "app_build",
    "window_width", "window_height", "text_scale", "test_file_sha256",
    "measurement_version",
]

SCORE_COLUMNS = EVERY_TABLE + [
    "part", "procedure", "score", "k", "ln_k", "ed50_days", "limit", "consistency", "later_share",
    "area", "rises", "flat", "reason",
]

CHOICE_COLUMNS = EVERY_TABLE + [
    "number", "part", "procedure", "practice", "item", "group", "delay_place", "trial",
    "sooner", "sooner_shown", "later", "delay_count", "delay_unit", "delay_days", "sooner_side",
    "answer", "response_ms", "interruptions", "interrupted_ms", "indifference_point",
]


MOST_PRACTICE = 100_000  # choices in a part: more is a damaged session


class DoesNotFit(Exception):
    pass


def number(value, decimals):
    """A fixed number of decimals with a dot, rounded as in the other tests' tables
    (trail-making/spec.md, "How the files are written"); empty for a value that is absent."""
    if value is None:
        return ""
    return format(Decimal(repr(float(value))).quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_EVEN), "f")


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


def interrupted(interruptions):
    """How long in all; time that two interruptions share is counted once."""
    total, end = 0, 0
    for one in sorted(interruptions, key=lambda one: one["fromMs"]):
        total += max(0, one["toMs"] - max(end, one["fromMs"]))
        end = max(end, one["toMs"])
    return total


# A session worked out again

MEASURED = ("k", "ed50Days", "area")  # compared as spec.md says


def expected_choices(record):
    """How many choices the session has when nobody stops it, practice included."""
    return sum(part["practice"] + choices_of.length(part) for part in record["parts"])


def without_nulls(value):
    """A field that is null is the same as one left out; a point that is null stays."""
    if isinstance(value, dict):
        return {key: without_nulls(item) for key, item in value.items() if item is not None}
    return [without_nulls(item) for item in value] if isinstance(value, list) else value


def plain(*names):
    """Fields that are kept as they are, each with nothing named inside it."""
    return {name: {} for name in names}


# The fields the format names. Any other is passed over wherever it stands, as spec.md says.
DELAY = plain("count", "unit")
CHOICE = plain("number", "part", "practice", "item", "delayPlace", "trial", "sooner", "soonerShown", "later",
               "soonerSide", "answer", "responseMs", "interruptions") | {"delay": DELAY}
SCORE = plain("k", "ed50Days", "limit", "consistency", "laterShare", "area", "rises", "flat", "reason")
RESULT = SCORE | {"part": {}, "points": {}, "composite": SCORE, "groups": SCORE | {"group": {}}}
PART = plain("id", "procedure", "laterAmount", "trials", "orderSetting", "order", "sides", "practice") | {
    "delays": DELAY, "choices": plain("sooner", "later", "group") | {"delay": DELAY}}


def named(value, fields):
    """The value with nothing but the fields the format names."""
    if isinstance(value, list):
        return [named(item, fields) for item in value]
    if isinstance(value, dict) and fields:
        return {key: named(item, fields[key]) for key, item in value.items() if key in fields}
    return value


def whole_numbers(value):
    """The same JSON value with 53 where it has 53.0: both are the same whole number."""
    if isinstance(value, dict):
        return {key: whole_numbers(item) for key, item in value.items()}
    if isinstance(value, list):
        return [whole_numbers(item) for item in value]
    return int(value) if isinstance(value, float) and value.is_integer() else value


def check(record):
    """Stop when what is saved is not what the seed and the answers give."""
    record = whole_numbers(record)
    record.update(parts=named(record["parts"], PART), choices=named(record["choices"], CHOICE),
                  results=named(record["results"], RESULT))

    def wrong(text):
        raise DoesNotFit(f"session {record['id']}: {text}")

    def same(what, saved, given):
        if isinstance(given, dict) and isinstance(saved, dict):
            if sorted(saved) != sorted(given):
                wrong(f"{what} has {sorted(saved)}, the seed and the answers give {sorted(given)}")
            for key in given:
                if key in MEASURED:
                    if abs(saved[key] - given[key]) > 1e-9 * given[key]:
                        wrong(f"{key} of {what} is {saved[key]}, the answers give {given[key]}")
                else:
                    same(f"{key} of {what}", saved[key], given[key])
        elif isinstance(given, list) and isinstance(saved, list) and len(given) == len(saved):
            for place, pair in enumerate(zip(saved, given), start=1):
                same(f"{what}, {place}", *pair)
        elif isinstance(given, str) and isinstance(saved, str):
            if definition.same_name(saved) != definition.same_name(given):
                wrong(f"{what} is {saved}, the seed and the answers give {given}")
        elif saved != given:
            wrong(f"{what} is {saved}, the seed and the answers give {given}")

    saved = record["choices"]
    unknown = {"sooner": 1, "later": 2, "delay": {"count": 1, "unit": "days"}}  # a practice choice never shown
    parts = []
    for part in record["parts"]:
        practice = [choice for choice in saved if choice["practice"]
                    and definition.same_name(choice["part"]) == definition.same_name(part["id"])]
        if part["practice"] > MOST_PRACTICE:
            wrong(f"part {part['id']} has {part['practice']} practice choices")
        parts.append(dict(part, order=part.get("orderSetting"),
                          practice=(practice + [unknown] * part["practice"])[:part["practice"]]))
        for problem in definition.part_problems(parts[-1]):
            wrong(f"part {part['id']} is not one a test file can have: {problem['code']}")
    if len({definition.same_name(part["id"]) for part in parts}) < len(parts):
        wrong("two parts have the same id")
    if any(choice.get("answer") is None for choice in saved[:-1]):
        wrong("a choice before the last has no answer")
    try:
        choices, results = choices_of.walk(parts, record["settings"]["seed"],
                                           [choice["answer"] for choice in saved if choice.get("answer")])
    except ValueError as problem:
        wrong(problem)
    if len(choices) == len(saved) + 1:
        # Stopped before the next choice was on the screen: on the instructions of a part, or on those after its practice.
        first = choices.pop()
        if first.get("trial", first["item"] if "item" in first else 0) != 1 or (
                len(saved) and saved[-1]["part"] == first["part"] and saved[-1]["practice"] == first["practice"]):
            wrong("the choice the session was stopped at is not saved")
    if len(choices) != len(saved):
        wrong(f"{len(saved)} choices are saved, the answers lead to {len(choices)}")
    for choice, given in zip(saved, choices):
        for one in choice["interruptions"]:
            if one["fromMs"] >= one["toMs"] or one["toMs"] > (choice.get("responseMs") or math.inf):
                wrong(f"an interruption of choice {given['number']} does not lie inside its time")
        same(f"choice {given['number']}", {key: value for key, value in without_nulls(choice).items()
                                           if key not in ("responseMs", "interruptions")}, given)
    for part, result in zip(record["parts"], results):
        same(f"the order of part {part['id']}", part.get("order"), result.pop("order", None))
    same("the results", without_nulls(record["results"]), results)


# The tables

def oldest_first(records):
    return sorted(records, key=lambda record: milliseconds(record["startedAt"]))


def in_every_table(record):
    test = record["test"]
    return [record["id"].upper(), record["participant"], record.get("timePoint") or "", test["id"], test["version"],
            test["language"], timestamp(record["startedAt"])]


def session_rows(records):
    rows = [SESSION_COLUMNS]
    for record in oldest_first(records):
        environment, settings = record["environment"], record["settings"]
        answered = sum(1 for choice in record["choices"] if choice.get("answer"))
        expected = expected_choices(record)
        rows.append(in_every_table(record) + [
            timestamp(record["finishedAt"]), duration(record["startedAt"], record["finishedAt"]), record["rewards"],
            flag(answered == expected), str(expected), str(answered),
            str(sum(len(choice["interruptions"]) for choice in record["choices"])),
            str(settings["seed"]), flag(settings["seedFixed"]),
            environment["deviceModel"], environment["system"], environment["systemVersion"],
            number(environment.get("displayHz"), 0), environment["appVersion"], environment["appBuild"],
            number(environment.get("windowWidth"), 1), number(environment.get("windowHeight"), 1),
            number(environment.get("textScale"), 2), record["test"].get("fileSHA256") or "",
            str(environment["measurementVersion"]) if environment.get("measurementVersion") is not None else "",
        ])
    return rows


def scores(result):
    """The scores of one part, each with its name."""
    if "groups" in result:
        return [(group["group"], group) for group in result["groups"]] + [("composite", result["composite"])]
    return [("curve" if "points" in result else "rate", result)]


def score_rows(records):
    rows = [SCORE_COLUMNS]
    for record in oldest_first(records):
        for part, result in zip(record["parts"], record["results"]):
            for name, score in scores(result):
                k = score.get("k")
                rows.append(in_every_table(record) + [
                    part["id"], part["procedure"], name,
                    number(k, 9), logarithm(k), number(score.get("ed50Days"), 4),
                    score.get("limit") or "", number(score.get("consistency"), 4), number(score.get("laterShare"), 4),
                    number(score.get("area"), 6), flag_or_empty(score.get("rises")), flag_or_empty(score.get("flat")),
                    score.get("reason") or "",
                ])
    return rows


def logarithm(k):
    """Without a sign when it rounds to zero: a rate of 1 may come out a last digit above or below it."""
    if k is None:
        return ""
    text = number(math.log(k), 6)
    return text.removeprefix("-") if float(text) == 0 else text


def flag_or_empty(value):
    return "" if value is None else flag(value)


def choice_rows(records):
    rows = [CHOICE_COLUMNS]
    for record in oldest_first(records):
        parts = {definition.same_name(part["id"]): part for part in record["parts"]}
        points = {definition.same_name(result["part"]): result.get("points") for result in record["results"]}
        for choice in record["choices"]:
            name, delay = definition.same_name(choice["part"]), choice["delay"]
            part = parts[name]
            group, point = "", None
            if not choice["practice"] and part["procedure"] == "fixed-choices":
                own = definition.same_name(part["choices"][choice["item"] - 1]["group"])
                group = next(one["group"] for one in part["choices"] if definition.same_name(one["group"]) == own)
            if not choice["practice"] and part["procedure"] == "adjusting-amount" and choice["trial"] == part["trials"]:
                point = points[name][choice["delayPlace"] - 1]
            rows.append(in_every_table(record) + [
                str(choice["number"]), choice["part"], part["procedure"], flag(choice["practice"]),
                str(choice.get("item") or ""), group, str(choice.get("delayPlace") or ""), str(choice.get("trial") or ""),
                number(choice["sooner"], 4), str(int(choice["soonerShown"])), str(int(choice["later"])),
                number(delay["count"], 1), delay["unit"], number(definition.quarters(delay) / 96, 4),
                choice["soonerSide"], choice.get("answer") or "", number(choice.get("responseMs"), 1),
                str(len(choice["interruptions"])), number(interrupted(choice["interruptions"]), 1), number(point, 4),
            ])
    return rows


def csv(rows):
    """RFC 4180: a field with a comma, a quote or a line break is quoted, and quotes in it doubled."""
    def field(text):
        if any(character in text for character in ',"\n\r'):
            return '"' + text.replace('"', '""') + '"'
        return text
    return "".join(",".join(field(text) for text in row) + "\n" for row in rows)


def main(argv):
    tables = {"sessions": session_rows, "scores": score_rows, "choices": choice_rows}
    if len(argv) != 3 or argv[1] not in tables:
        print(__doc__)
        return 2
    with open(argv[2], encoding="utf-8") as file:
        records = whole_numbers(json.load(file))
    try:
        for record in records:
            check(record)
    except DoesNotFit as problem:
        print(problem, file=sys.stderr)
        return 1
    sys.stdout.buffer.write(csv(tables[argv[1]](records)).encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
