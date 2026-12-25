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
seed and its answers, and stops when an amount, a side, a point or a score
that was saved is not the one they give.

A draft: it knows the procedure adjusting-amount only.
"""
import json
import math
import sys
from datetime import datetime, timezone
from decimal import ROUND_HALF_EVEN, Decimal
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
]

SCORE_COLUMNS = EVERY_TABLE + [
    "part", "procedure", "score", "k", "ln_k", "ed50_days", "limit", "consistency", "later_share",
    "area", "rises", "flat", "reason",
]

CHOICE_COLUMNS = EVERY_TABLE + [
    "number", "part", "procedure", "practice", "item", "delay_place", "trial",
    "sooner", "sooner_shown", "later", "delay_count", "delay_unit", "delay_days", "sooner_side",
    "answer", "response_ms", "interruptions", "interrupted_ms", "indifference_point",
]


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
    """Whole milliseconds since 1970 of a time like 2027-01-15T08:00:00.000Z."""
    whole, _, fraction = stamp.rstrip("Z").partition(".")
    seconds = int(datetime.strptime(whole, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp())
    return seconds * 1000 + int((fraction + "000")[:3])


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

def expected_choices(record):
    """How many choices the session has when nobody stops it, practice included."""
    return sum(part["practice"] + len(part["delays"]) * part["trials"] for part in record["parts"])


def check(record):
    """Stop when what is saved is not what the seed and the answers give."""

    def same(what, saved, given):
        if saved != given:
            raise DoesNotFit(f"session {record['id']}: {what} is {saved}, the seed and the answers give {given}")

    saved = record["choices"]
    drawn = choices_of.draws([dict(part, practice=range(part["practice"]), order=part["orderSetting"])
                              for part in record["parts"]], record["settings"]["seed"])
    place, results, stopped = 0, [], False
    for part, (order, sides) in zip(record["parts"], drawn):
        same(f"the order of part {part['id']}", part["order"], order)
        points, sides = [None] * len(order), iter(sides)

        def take(**expected):
            """The next saved choice, which has to hold what is expected. Its answer, or nothing at the end."""
            nonlocal place, stopped
            if stopped or place == len(saved):
                stopped = True
                return None
            choice = saved[place]
            place += 1
            for name, value in {"number": place, "part": part["id"], "soonerSide": next(sides), **expected}.items():
                same(f"{name} of choice {place}", choice.get(name), value)
            for one in choice["interruptions"]:
                if one["fromMs"] >= one["toMs"] or one["toMs"] > choice.get("responseMs", math.inf):
                    raise DoesNotFit(f"session {record['id']}: an interruption of choice {place} does not lie inside its time")
            same(f"soonerShown of choice {place}", choice["soonerShown"], choices_of.shown(choice["sooner"]))
            if choice.get("answer") is None:
                stopped = True
            return choice.get("answer")

        for item in range(1, part["practice"] + 1):
            take(practice=True, item=item)
        for at in order:
            amount, change = part["laterAmount"] / 2, part["laterAmount"] / 4
            for trial in range(1, part["trials"] + 1):
                answer = take(practice=False, delayPlace=at, trial=trial, sooner=amount, soonerShown=choices_of.shown(amount),
                              later=part["laterAmount"], delay=part["delays"][at - 1])
                if answer is None:
                    break
                amount += change if answer == "later" else -change
                change /= 2
            else:
                points[at - 1] = amount
        results.append({"part": part["id"], "points": points, **choices_of.score(part, points)})
    same("the number of choices", len(saved), place)
    same("the number of results", len(record["results"]), len(results))
    for one, given in zip(record["results"], results):
        same("the fields of a result", sorted(key for key in one if one[key] is not None), sorted(given))
        for name, value in given.items():
            if name in ("k", "ed50Days", "area"):
                if abs(one[name] - value) > 1e-9 * value:
                    same(f"{name} of part {given['part']}", one[name], value)
            else:
                same(f"{name} of part {given['part']}", one[name], value)


# The tables

def oldest_first(records):
    return sorted(records, key=lambda record: milliseconds(record["startedAt"]))


def in_every_table(record):
    test = record["test"]
    return [record["id"], record["participant"], record.get("timePoint") or "", test["id"], test["version"],
            test["language"], record["startedAt"]]


def session_rows(records):
    rows = [SESSION_COLUMNS]
    for record in oldest_first(records):
        environment, settings = record["environment"], record["settings"]
        answered = sum(1 for choice in record["choices"] if choice.get("answer"))
        expected = expected_choices(record)
        rows.append(in_every_table(record) + [
            record["finishedAt"], duration(record["startedAt"], record["finishedAt"]), record["rewards"],
            flag(answered == expected), str(expected), str(answered),
            str(sum(len(choice["interruptions"]) for choice in record["choices"])),
            str(settings["seed"]), flag(settings["seedFixed"]),
            environment["deviceModel"], environment["system"], environment["systemVersion"],
            number(environment.get("displayHz"), 0), environment["appVersion"], environment["appBuild"],
            number(environment.get("windowWidth"), 1), number(environment.get("windowHeight"), 1),
            number(environment.get("textScale"), 2), record["test"].get("fileSHA256") or "",
        ])
    return rows


def score_rows(records):
    rows = [SCORE_COLUMNS]
    for record in oldest_first(records):
        for part, result in zip(record["parts"], record["results"]):
            k = result.get("k")
            scored = k is not None
            rows.append(in_every_table(record) + [
                part["id"], part["procedure"], "curve",
                number(k, 9), number(math.log(k) if scored else None, 6), number(result.get("ed50Days"), 4),
                "", "", "",
                number(result.get("area"), 6), flag(result["rises"]) if scored else "", flag(result["flat"]) if scored else "",
                result.get("reason") or "",
            ])
    return rows


def choice_rows(records):
    rows = [CHOICE_COLUMNS]
    for record in oldest_first(records):
        parts = {part["id"]: part for part in record["parts"]}
        points = {result["part"]: result["points"] for result in record["results"]}
        for choice in record["choices"]:
            part, delay = parts[choice["part"]], choice["delay"]
            last = not choice["practice"] and choice["trial"] == part["trials"]
            rows.append(in_every_table(record) + [
                str(choice["number"]), choice["part"], part["procedure"], flag(choice["practice"]),
                str(choice.get("item") or ""), str(choice.get("delayPlace") or ""), str(choice.get("trial") or ""),
                number(choice["sooner"], 4), str(int(choice["soonerShown"])), str(int(choice["later"])),
                number(delay["count"], 1), delay["unit"], number(definition.quarters(delay) / 96, 4),
                choice["soonerSide"], choice.get("answer") or "", number(choice.get("responseMs"), 1),
                str(len(choice["interruptions"])), number(interrupted(choice["interruptions"]), 1),
                number(points[choice["part"]][choice["delayPlace"] - 1], 4) if last else "",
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
        records = json.load(file)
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
