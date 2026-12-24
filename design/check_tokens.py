#!/usr/bin/env python3
"""Check a design tokens file of the project.

    python3 check_tokens.py open-tests.tokens.json

It holds the file to three things:
- its shape: every token has a value of its type as the Design Tokens Format
  Module 2025.10 writes it (the types used here: color, dimension, number),
  no name begins with "$" or holds ".", "{" or "}", and every reference
  names a token that is there;
- a colour's "hex" says the same as its "components";
- every contrast a colour declares (WCAG 2 contrast ratio; a colour that is
  not opaque is laid over what it is read on first).

Exit code 1 when anything fails. With --table it also prints every contrast.
"""
import json
import sys

VENDOR = "org.open-tests-project"


def tokens(group, path=(), inherited=None):
    """Every token of a group as (path, token, type)."""
    kind = group.get("$type", inherited)
    for name, member in group.items():
        if name.startswith("$"):
            continue
        if any(sign in name for sign in ".{}"):
            yield path + (name,), None, "bad name"
            continue
        if isinstance(member, dict) and "$value" in member:
            yield path + (name,), member, member.get("$type", kind)
        elif isinstance(member, dict):
            yield from tokens(member, path + (name,), kind)
        else:
            yield path + (name,), None, "neither a token nor a group"


def channel(value):
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def luminance(rgb):
    red, green, blue = (channel(part) for part in rgb)
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def over(colour, background):
    """An sRGB colour with its alpha, laid over an opaque one."""
    alpha = colour.get("alpha", 1)
    return [alpha * top + (1 - alpha) * below
            for top, below in zip(colour["components"], background["components"])]


def contrast(colour, background):
    first, second = luminance(over(colour, background)), luminance(background["components"])
    lighter, darker = max(first, second), min(first, second)
    return (lighter + 0.05) / (darker + 0.05)


def main(arguments):
    table = "--table" in arguments
    files = [argument for argument in arguments if not argument.startswith("--")]
    if len(files) != 1:
        print(__doc__)
        return 2
    document = json.load(open(files[0], encoding="utf-8"))
    found = {".".join(path): (token, kind) for path, token, kind in tokens(document)}
    problems = []

    for name, (token, kind) in found.items():
        if token is None:
            problems.append(f"{name}: {kind}")
            continue
        value = token["$value"]
        if kind == "color":
            good = (isinstance(value, dict) and value.get("colorSpace") == "srgb"
                    and isinstance(value.get("components"), list) and len(value["components"]) == 3
                    and all(isinstance(part, (int, float)) and 0 <= part <= 1 for part in value["components"])
                    and 0 <= value.get("alpha", 1) <= 1)
            if not good:
                problems.append(f"{name}: not an sRGB colour with three components from 0 to 1")
                continue
            written = "#" + "".join(f"{round(part * 255):02x}" for part in value["components"])
            if value.get("hex", written) != written:
                problems.append(f"{name}: hex {value['hex']} but the components give {written}")
        elif kind == "dimension":
            if not (isinstance(value, dict) and isinstance(value.get("value"), (int, float))
                    and value.get("unit") in ("px", "rem")):
                problems.append(f"{name}: a dimension is a value with the unit px or rem")
        elif kind == "number":
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                problems.append(f"{name}: not a number")
        else:
            problems.append(f"{name}: type {kind!r} is not one this check knows")

    checked = 0
    for name, (token, kind) in found.items():
        if token is None or kind != "color":
            continue
        for rule in token.get("$extensions", {}).get(VENDOR, {}).get("contrast", []):
            on = rule["on"].strip("{}")
            if on not in found or found[on][1] != "color" or found[on][0] is None:
                problems.append(f"{name}: read on {rule['on']}, which is not a colour of the file")
                continue
            background = found[on][0]["$value"]
            if background.get("alpha", 1) != 1:
                problems.append(f"{name}: read on {rule['on']}, which is not opaque")
                continue
            ratio = contrast(token["$value"], background)
            checked += 1
            enough = ratio >= rule["atLeast"]
            if table or not enough:
                print(f"{'ok ' if enough else 'LOW'} {ratio:5.2f} (at least {rule['atLeast']}) {name} on {on}")
            if not enough:
                problems.append(f"{name} on {on}: contrast {ratio:.2f}, less than {rule['atLeast']}")

    for problem in problems:
        print("problem:", problem)
    print(f"{len(found)} tokens, {checked} contrasts checked, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
