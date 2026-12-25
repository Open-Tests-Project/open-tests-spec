#!/usr/bin/env python3
"""Reference check of a decision tasks test file.

It is written apart from any app, from the description in spec.md, and finds
everything an app has to find wrong in a test file. The codes, and what each
one means, are listed in cases/definition-cases.json.

    python3 reference_definition.py FILE
"""
import json
import math
import sys
import unicodedata

FORMAT = "open-tests/decision-definition"
QUARTERS = {"hours": 4, "days": 96, "weeks": 672, "months": 2922, "years": 35064}  # quarters of an hour
LARGEST_AMOUNT = 1_000_000_000
LONGEST_COUNT = 1000
TRIALS = 6
PROCEDURES = ("fixed-choices", "adjusting-delay", "adjusting-amount")
DELAYS_TO_ADJUST = (3, 7, 15, 31, 63)  # which make 2, 3, 4, 5 or 6 choices
LINE_BREAKS = "\n\x0b\x0c\r\x85\u2028\u2029"


class Unreadable(Exception):
    pass


def is_space(character):
    return character in "\t\u200b" or unicodedata.category(character) == "Zs"


def blank(text, lines=False):
    """Nothing but spaces; with `lines`, nothing but spaces and line breaks."""
    return all(is_space(character) or (lines and character in LINE_BREAKS) for character in text)


def same_name(name):
    """What two names are compared by. An accented letter can be one character or a letter and an accent:
    the ids of parts and the names of groups that differ only in that are the same name."""
    return unicodedata.normalize("NFC", name)


def need(condition):
    if not condition:
        raise Unreadable


def text(value):
    need(isinstance(value, str))
    return value


def table(value):
    need(isinstance(value, dict))
    return value


def rows(value):
    need(isinstance(value, list))
    return value


def number(value):
    need(isinstance(value, (int, float)) and not isinstance(value, bool))
    return value


def whole(value):
    """A whole number; 3.0 is one too."""
    need(number(value) == value // 1)
    return int(value)


def field(document, name):
    need(name in document)
    return document[name]


def one_of(value, allowed):
    need(text(value) in allowed)
    return value


def quarters(delay):
    """The length of a delay in quarters of an hour, a whole number."""
    return int(delay["count"] * QUARTERS[delay["unit"]])


def read_delay(value):
    table(value)
    return {"count": number(field(value, "count")), "unit": one_of(field(value, "unit"), QUARTERS)}


def optional(document, name, otherwise):
    value = document.get(name)
    return otherwise if value is None else value


def read_choice(value, grouped):
    table(value)
    choice = {"sooner": whole(field(value, "sooner")), "later": whole(field(value, "later")),
              "delay": read_delay(field(value, "delay"))}
    if grouped:
        choice["group"] = text(field(value, "group"))
    return choice


def read_part(value):
    table(value)
    part = {"id": text(field(value, "id")), "procedure": text(field(value, "procedure"))}
    if part["procedure"] not in PROCEDURES:
        return part
    part["sides"] = one_of(optional(value, "sides", "random"), ("random", "sooner-left", "sooner-right"))
    part["practice"] = [read_choice(choice, False) for choice in rows(optional(value, "practice", []))]
    if part["procedure"] == "fixed-choices":
        part["choices"] = [read_choice(choice, True) for choice in rows(field(value, "choices"))]
        part["order"] = one_of(optional(value, "order", "fixed"), ("random", "fixed"))
        return part
    part["laterAmount"] = whole(field(value, "laterAmount"))
    part["delays"] = [read_delay(delay) for delay in rows(field(value, "delays"))]
    if part["procedure"] == "adjusting-amount":
        part["trials"] = whole(optional(value, "trials", TRIALS))
        part["order"] = one_of(optional(value, "order", "random"), ("random", "fixed"))
    return part


def read_texts(value):
    table(value)
    texts = {name: text(field(value, name)) for name in ("thousands", "amount", "sooner", "later", "question", "finished")}
    texts["about"] = text(optional(value, "about", ""))
    texts["delays"] = {}
    for unit, words in table(field(value, "delays")).items():
        if unit in QUARTERS:
            table(words)
            texts["delays"][unit] = {"one": text(field(words, "one")), "other": text(field(words, "other"))}
    texts["parts"] = {}
    for part, words in table(field(value, "parts")).items():
        table(words)
        texts["parts"][same_name(part)] = {"title": text(field(words, "title")), "practice": text(optional(words, "practice", "")),
                                "instructions": text(field(words, "instructions"))}
    return texts


def read(document):
    """The test in a file, with every field that was left out in its place."""
    test = {name: text(field(document, name)) for name in ("id", "version", "license", "defaultLanguage", "rewards")}
    test["name"] = {language: text(name) for language, name in table(field(document, "name")).items()}
    test["sources"] = [text(source) for source in rows(field(document, "sources"))]
    test["parts"] = [read_part(part) for part in rows(field(document, "parts"))]
    test["texts"] = {language: read_texts(texts) for language, texts in table(field(document, "texts")).items()}
    return test


def right_count(delay):
    return 0.5 <= delay["count"] <= LONGEST_COUNT and delay["count"] * 2 == delay["count"] * 2 // 1


def exact_rate(choice):
    """The rate at which the two options are worth the same, as a fraction in its lowest terms:
    two choices have the same rate when these are equal. Per quarter of an hour."""
    above, below = choice["later"] - choice["sooner"], choice["sooner"] * quarters(choice["delay"])
    common = math.gcd(above, below)
    return above // common, below // common


def list_problems(name, choices, kind):
    """What is wrong with single choices, of the practice or of a list. `kind` names the place."""
    found = []
    for place, choice in enumerate(choices, start=1):
        if not 1 <= choice["sooner"] < choice["later"] <= LARGEST_AMOUNT:
            found.append({"code": "amountsOutOfRange", "part": name, kind: place})
        if not right_count(choice["delay"]):
            found.append({"code": "delayOutOfRange", "part": name, kind: place})
    return found


def group_problems(name, choices):
    found, groups = [], {}
    if not choices:
        found.append({"code": "noChoices", "part": name})
    for place, choice in enumerate(choices, start=1):
        if blank(choice["group"]):
            found.append({"code": "missingGroup", "part": name, "choice": place})
        else:
            groups.setdefault(same_name(choice["group"]), []).append((place, choice))
    for members in groups.values():
        group = members[0][1]["group"]  # as it is written first
        if group == "composite":
            found.append({"code": "reservedGroup", "part": name})
        if len(members) < 2:
            found.append({"code": "groupTooSmall", "part": name, "group": group})
        rates = set()
        for place, choice in members:
            if list_problems(name, [choice], "choice"):
                continue
            rate = exact_rate(choice)
            if rate in rates:
                found.append({"code": "repeatedRate", "part": name, "choice": place})
            rates.add(rate)
    return found


def delay_problems(name, delays):
    found, before = [], None
    for place, delay in enumerate(delays, start=1):
        if not right_count(delay):
            found.append({"code": "delayOutOfRange", "part": name, "delay": place})
            continue
        if before is not None and quarters(delay) <= before:
            found.append({"code": "delaysOutOfOrder", "part": name, "delay": place})
        before = quarters(delay)
    return found


def part_problems(part):
    found, name = [], part["id"]
    if part["procedure"] == "fixed-choices":
        found += list_problems(name, part["choices"], "choice") + group_problems(name, part["choices"])
    elif part["procedure"] == "adjusting-delay":
        if not 2 <= part["laterAmount"] <= LARGEST_AMOUNT or part["laterAmount"] % 2:
            found.append({"code": "laterAmountOutOfRange", "part": name})
        if len(part["delays"]) not in DELAYS_TO_ADJUST:
            found.append({"code": "wrongNumberOfDelays", "part": name})
        found += delay_problems(name, part["delays"])
    else:
        trials_right = 4 <= part["trials"] <= 8
        if not trials_right:
            found.append({"code": "trialsOutOfRange", "part": name})
        smallest = 2 ** part["trials"] if trials_right else 1
        if not smallest <= part["laterAmount"] <= LARGEST_AMOUNT:
            found.append({"code": "laterAmountOutOfRange", "part": name})
        if len(part["delays"]) < 3:
            found.append({"code": "tooFewDelays", "part": name})
        found += delay_problems(name, part["delays"])
    return found + list_problems(name, part["practice"], "practice")


def text_problems(language, texts, parts):
    found = []

    def words(name, value, *placeholders):
        if blank(value, lines=True):
            found.append({"code": "emptyText", "language": language, "text": name})
            return
        for placeholder in placeholders:
            if "{" + placeholder + "}" not in value:
                found.append({"code": "missingPlaceholder", "language": language, "text": name, "placeholder": placeholder})

    if len(texts["thousands"]) > 1 or texts["thousands"] in tuple("0123456789"):
        found.append({"code": "thousandsNotASign", "language": language})
    words("amount", texts["amount"], "amount")
    words("sooner", texts["sooner"], "amount")
    words("later", texts["later"], "amount", "delay")
    words("question", texts["question"])
    words("finished", texts["finished"])
    used = {delay["unit"] for part in parts for delay in part.get("delays", [])
            + [choice["delay"] for choice in part.get("choices", []) + part.get("practice", [])]}
    for unit in QUARTERS:
        if unit in texts["delays"]:
            words(f"delays.{unit}.one", texts["delays"][unit]["one"])
            words(f"delays.{unit}.other", texts["delays"][unit]["other"], "count")
        elif unit in used:
            found.append({"code": "missingDelayWords", "language": language, "unit": unit})
    for part in {same_name(part["id"]): part for part in parts}.values():
        own = texts["parts"].get(same_name(part["id"]))
        if own is None:
            found.append({"code": "missingPartTexts", "language": language, "part": part["id"]})
            continue
        words(part["id"] + ".title", own["title"])
        words(part["id"] + ".instructions", own["instructions"])
        if part.get("practice"):
            words(part["id"] + ".practice", own["practice"])
    return found


def problems(document):
    """Everything wrong with a file, given as a JSON value."""
    try:
        kind = text(field(table(document), "format"))
        if kind != FORMAT:
            return [{"code": "notADecisionDefinition", "format": kind}]
        version = whole(field(document, "formatVersion"))
        if version != 1:
            return [{"code": "unsupportedVersion", "version": version}]
        test = read(document)
    except Unreadable:
        return [{"code": "unreadable"}]
    found = []
    if blank(test["id"]):
        found.append({"code": "missingID"})
    if blank(test["version"]):
        found.append({"code": "missingVersion"})
    if test["rewards"] != "hypothetical":
        found.append({"code": "rewardsNotHypothetical", "rewards": test["rewards"]})
    if not test["parts"]:
        found.append({"code": "noParts"})
    seen, repeated = set(), set()
    for place, part in enumerate(test["parts"], start=1):
        name = same_name(part["id"])
        if blank(name):
            found.append({"code": "missingPartID", "place": place})
        elif name in seen and name not in repeated:
            repeated.add(name)
            found.append({"code": "repeatedPart", "part": part["id"]})
        seen.add(name)
        if part["procedure"] not in PROCEDURES:
            found.append({"code": "unknownProcedure", "part": part["id"], "procedure": part["procedure"]})
        else:
            found += part_problems(part)
    if test["defaultLanguage"] not in test["texts"]:
        found.append({"code": "defaultLanguageWithoutTexts", "language": test["defaultLanguage"]})
    named = [part for part in test["parts"] if not blank(part["id"])]
    for language, texts in test["texts"].items():
        if blank(test["name"].get(language, "")):
            found.append({"code": "missingName", "language": language})
        found += text_problems(language, texts, named)
    return found


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    try:
        with open(argv[1], encoding="utf-8") as file:
            document = json.load(file)
        found = problems(document)
    except ValueError:
        found = [{"code": "unreadable"}]
    for problem in found:
        print(json.dumps(problem, ensure_ascii=False))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
