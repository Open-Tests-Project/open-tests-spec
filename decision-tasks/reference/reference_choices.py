#!/usr/bin/env python3
"""Reference implementation of the choices and of their scoring.

It is written apart from any app, from the description in spec.md: which
delay comes when, on which side the sooner option stands, which amount comes
next, what the participant reads on the two options, and what the answers
give. Every app must give the same for the cases in cases/answer-cases.json
and for the sets of points in vectors/curve-vectors.json.

    python3 reference_choices.py cases > new-answer-cases.json
    python3 reference_choices.py vectors > new-curve-vectors.json

"cases" works out again what each case of cases/answer-cases.json gives.
Whole numbers, sides, texts and indifference points are the same on every
platform to the last digit. A rate, its ED50 and an area go through exp, ln
and a sum, and are compared as spec.md says.
"""
import copy
import json
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # nothing is left beside the reference
sys.path.insert(0, str(Path(__file__).resolve().parent))
import reference_definition as definition

HERE = Path(__file__).resolve().parent.parent
MASK = (1 << 64) - 1


class SplitMix64:
    """The generator of trail-making/reference/reference_layout.py."""

    def __init__(self, seed):
        self.state = seed & MASK

    def next(self):
        self.state = (self.state + 0x9E3779B97F4A7C15) & MASK
        z = self.state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK
        return z ^ (z >> 31)

    def unit(self):
        """A double in [0, 1) from the top 53 bits."""
        return (self.next() >> 11) * (1.0 / 9007199254740992.0)


# Order and sides

def length(part):
    """How many choices of a part are scored."""
    if part["procedure"] == "fixed-choices":
        return len(part["choices"])
    if part["procedure"] == "adjusting-delay":
        return (len(part["delays"]) + 1).bit_length() - 1
    return len(part["delays"]) * part["trials"]


def draws(parts, seed):
    """For each part: the places of its choices or of its delays in the order asked (nothing for
    adjusting-delay, where the answers decide), and a side for every choice."""
    generator = SplitMix64(seed)
    made = []
    for part in parts:
        order = None
        if part["procedure"] != "adjusting-delay":
            asked = part["choices"] if part["procedure"] == "fixed-choices" else part["delays"]
            order = list(range(1, len(asked) + 1))
            if part["order"] == "random":
                for i in range(len(order) - 1, 0, -1):
                    j = math.floor(generator.unit() * (i + 1))
                    order[i], order[j] = order[j], order[i]
        count = len(part["practice"]) + length(part)
        if part["sides"] == "random":
            sides = ["left" if generator.unit() < 0.5 else "right" for _ in range(count)]
        else:
            sides = [part["sides"].removeprefix("sooner-")] * count
        made.append((order, sides))
    return made


# What the participant reads

def grouped(value, sign):
    """A whole number with a sign between groups of three digits."""
    digits, groups = str(value), []
    while len(digits) > 3:
        digits, group = digits[:-3], digits[-3:]
        groups.insert(0, group)
    return sign.join([digits] + groups)


def amount_text(value, texts):
    return texts["amount"].replace("{amount}", grouped(value, texts["thousands"]))


def delay_text(delay, texts):
    words = texts["delays"][delay["unit"]]
    if delay["count"] == 1:
        return words["one"]
    full = int(delay["count"])
    half = delay["count"] != full
    count = ("" if half and full == 0 else grouped(full, texts["thousands"])) + ("½" if half else "")
    return words["other"].replace("{count}", count)


def option_texts(sooner_shown, later, delay, texts):
    return (texts["sooner"].replace("{amount}", amount_text(sooner_shown, texts)),
            texts["later"].replace("{amount}", amount_text(later, texts)).replace("{delay}", delay_text(delay, texts)))


# The choices of a session

def shown(amount):
    """The nearest whole number; a half goes up."""
    return math.floor(amount + 0.5)


def plain(value):
    """500 and not 500.0."""
    return int(value) if value == int(value) else value


class Stopped(Exception):
    pass


def walk(parts, seed, answers):
    """Every choice that is shown, given the answers in order, and what each part gives. When the
    answers end before the choices do, the last choice is the one the session was stopped at."""
    waiting = list(answers)
    choices, results, stopped = [], [], False

    for part, (order, sides) in zip(parts, draws(parts, seed)):
        sides = iter(sides)

        def ask(sooner, later, delay, **place):
            choice = {"number": len(choices) + 1, "part": part["id"], **place, "sooner": plain(sooner),
                      "soonerShown": shown(sooner), "later": later, "delay": delay, "soonerSide": next(sides)}
            choices.append(choice)
            if not waiting:
                raise Stopped
            choice["answer"] = waiting.pop(0)
            return choice["answer"]

        given = {}  # what the answers of this part have given so far
        try:
            if stopped:
                raise Stopped
            for item, choice in enumerate(part["practice"], start=1):
                ask(choice["sooner"], choice["later"], choice["delay"], practice=True, item=item)
            ASK[part["procedure"]](part, order, ask, given)
        except Stopped:
            stopped = True
        results.append({"part": part["id"], **({"order": order} if order else {}), **SCORE[part["procedure"]](part, given)})
    if waiting:
        raise ValueError(f"{len(waiting)} answers more than there are choices")
    return choices, results


def ask_fixed(part, order, ask, given):
    for item in order:
        choice = part["choices"][item - 1]
        given[item] = ask(choice["sooner"], choice["later"], choice["delay"], practice=False, item=item)


def ask_adjusting_delay(part, order, ask, given):
    count = len(part["delays"])
    place, step = (count + 1) // 2, (count + 1) // 4
    for trial in range(1, length(part) + 1):
        answer = ask(part["laterAmount"] // 2, part["laterAmount"], part["delays"][place - 1],
                     practice=False, delayPlace=place, trial=trial)
        if step:
            place += step if answer == "later" else -step
            step //= 2
    given["last"] = place, answer


def ask_adjusting_amount(part, order, ask, given):
    for place in order:
        amount, change = part["laterAmount"] / 2, part["laterAmount"] / 4
        for trial in range(1, part["trials"] + 1):
            answer = ask(amount, part["laterAmount"], part["delays"][place - 1],
                         practice=False, delayPlace=place, trial=trial)
            amount += change if answer == "later" else -change
            change /= 2
        given[place] = plain(amount)


def session(test, seed, answers, language):
    """What walk() gives, with what the participant reads on the two options."""
    texts = test["texts"][language]
    choices, results = walk(test["parts"], seed, answers)
    for choice in choices:
        words = option_texts(choice["soonerShown"], choice["later"], choice["delay"], texts)
        choice["soonerText"], choice["laterText"] = words
    return choices, results


# Scoring

UNANSWERED = {"reason": "unanswered"}


def in_days(delay):
    return definition.quarters(delay) / 96


def geometric_mean(values):
    return math.exp(sum(math.log(value) for value in values) / len(values))


def score_fixed(part, given):
    groups = {}
    for item, choice in enumerate(part["choices"], start=1):
        _, members = groups.setdefault(definition.same_name(choice["group"]), (choice["group"], []))
        members.append(((choice["later"] / choice["sooner"] - 1) / in_days(choice["delay"]), given.get(item)))
    scored = [{"group": group, **score_group(members)} for group, members in groups.values()]
    if any("reason" in group for group in scored):
        composite = UNANSWERED
    else:
        k = geometric_mean([group["k"] for group in scored])
        composite = {"k": k, "ed50Days": 1 / k}
    return {"groups": scored, "composite": composite}


def score_group(members):
    """The score of one group, from the rate and the answer of each of its choices."""
    if any(answer is None for _, answer in members):
        return UNANSWERED
    members = sorted(members)
    rates = [rate for rate, _ in members]
    later = [answer == "later" for _, answer in members]
    count = len(members)
    # Place p lies after the first p choices: "sooner" on those, "later" on the others.
    agreement = [sum(not answer for answer in later[:p]) + sum(later[p:]) for p in range(count + 1)]
    at = [rates[0]] + [math.sqrt(rates[p - 1] * rates[p]) for p in range(1, count)] + [rates[-1]]
    best = max(agreement)
    k = geometric_mean([rate for rate, agrees in zip(at, agreement) if agrees == best])
    limit = {"limit": "lowest"} if all(later) else {"limit": "highest"} if not any(later) else {}
    return {"k": k, "ed50Days": 1 / k, **limit, "consistency": best / count, "laterShare": sum(later) / count}


def score_adjusting_delay(part, given):
    if "last" not in given:
        return UNANSWERED
    place, answer = given["last"]
    next_to = place + 1 if answer == "later" else place - 1
    last = in_days(part["delays"][place - 1])
    if 1 <= next_to <= len(part["delays"]):
        ed50, limit = math.sqrt(last * in_days(part["delays"][next_to - 1])), {}
    else:
        ed50, limit = last, {"limit": "lowest" if answer == "later" else "highest"}
    return {"k": 1 / ed50, "ed50Days": ed50, **limit}


def score_adjusting_amount(part, given):
    points = [given.get(place) for place in range(1, len(part["delays"]) + 1)]
    if None in points:
        return {"points": points, **UNANSWERED}
    return {"points": points, **curve([point / part["laterAmount"] for point in points],
                                      [in_days(delay) for delay in part["delays"]])}


ASK = {"fixed-choices": ask_fixed, "adjusting-delay": ask_adjusting_delay, "adjusting-amount": ask_adjusting_amount}
SCORE = {"fixed-choices": score_fixed, "adjusting-delay": score_adjusting_delay, "adjusting-amount": score_adjusting_amount}


def curve(values, days):
    """What a set of points gives, in order of delay, each a fraction of the later amount."""
    k = rate(values, days)
    return {"k": k, "ed50Days": 1 / k, "area": area(values, days),
            "rises": any(after - before > 0.2 for before, after in zip(values, values[1:])),
            "flat": values[0] - values[-1] < 0.1}


def area(values, days):
    x = [0.0] + [day / days[-1] for day in days]
    y = [1.0] + list(values)
    return sum((x[i + 1] - x[i]) * (y[i] + y[i + 1]) / 2 for i in range(len(days)))


def squares(u, values, days):
    """The sum of squared differences between the values and the hyperbola of rate exp(u)."""
    return sum((value - 1 / (1 + math.exp(u) * day)) ** 2 for value, day in zip(values, days))


def slope(u, values, days):
    """Half of how fast that sum changes with u: below zero while it falls."""
    total = 0.0
    for value, day in zip(values, days):
        x = math.exp(u) * day
        total += (value - 1 / (1 + x)) * x / (1 + x) ** 2
    return total


STEPS = 1000


def grid(values, days):
    own = [(1 / value - 1) / day for value, day in zip(values, days)]
    low, high = math.log(min(own)), math.log(max(own))
    return [low + (high - low) * step / STEPS for step in range(STEPS + 1)]


def rate(values, days):
    points = grid(values, days)
    sums = [squares(u, values, days) for u in points]
    best = sums.index(min(sums))
    low, high = points[max(best - 1, 0)], points[min(best + 1, STEPS)]
    for _ in range(100):
        middle = (low + high) / 2
        if slope(middle, values, days) < 0:
            low = middle
        else:
            high = middle
    return math.exp((low + high) / 2)


# The files

def changed(document, changes):
    """The changes of a case, as cases/definition-cases.json describes them."""
    document = copy.deepcopy(document)
    for change in changes:
        *steps, last = [step.replace("~1", "/").replace("~0", "~")
                        for step in change.get("set", change.get("remove"))[1:].split("/")]
        parent = document
        for step in steps:
            parent = parent[int(step)] if isinstance(parent, list) else parent[step]
        if isinstance(parent, list):
            if "remove" in change:
                del parent[int(last)]
            else:
                parent[int(last):int(last) + 1] = [change["to"]]
        elif "remove" in change:
            del parent[last]
        else:
            parent[last] = change["to"]
    return document


def play(case, definitions):
    """What a case gives. Its answers are written S for sooner and L for later; spaces only help the reader."""
    document = changed(definitions[case["base"]], case.get("changes", []))
    if definition.problems(document):
        raise ValueError(f"the test of the case \"{case['name']}\" is not valid")
    answers = [{"S": "sooner", "L": "later"}[letter] for letter in case["answers"].replace(" ", "")]
    choices, results = session(definition.read(document), case["seed"], answers, case["language"])
    return {"choices": choices, "results": results}


def definitions():
    """The test files a case can start from: those of definitions/ by their id, the examples by their place."""
    found = {}
    for path in sorted((HERE / "definitions").glob("*.json")) + sorted((HERE / "examples").glob("*.json")):
        document = json.loads(path.read_text(encoding="utf-8"))
        found[document["id"] if path.parent.name == "definitions" else f"examples/{path.stem}"] = document
    return found


def written(value, level=0):
    """JSON with one line for each choice and each short value, so that a case can be read."""
    line = json.dumps(value, ensure_ascii=False)
    if not isinstance(value, (dict, list)) or not value or (level > 1 and len(line) <= 330 and "\"choices\"" not in line):
        return line
    pad = " " * (level + 1)
    if isinstance(value, dict):
        inside = [json.dumps(key, ensure_ascii=False) + ": " + written(item, level + 1) for key, item in value.items()]
    else:
        inside = [written(item, level + 1) for item in value]
    left, right = "{}" if isinstance(value, dict) else "[]"
    return left + "\n" + ",\n".join(pad + item for item in inside) + "\n" + " " * level + right


def main(argv):
    if len(argv) != 2 or argv[1] not in ("cases", "vectors"):
        print(__doc__)
        return 2
    if argv[1] == "cases":
        file = json.loads((HERE / "cases" / "answer-cases.json").read_text(encoding="utf-8"))
        for case in file["cases"]:
            case["gives"] = play(case, definitions())
    else:
        file = json.loads((HERE / "vectors" / "curve-vectors.json").read_text(encoding="utf-8"))
        for vector in file["vectors"]:
            vector["gives"] = curve(vector["values"], vector["days"])
    sys.stdout.buffer.write((written(file) + "\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
