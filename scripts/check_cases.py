#!/usr/bin/env python3
"""Check each test's schema against its definitions and its cases.

For every test folder that has schema/ and cases/:

- every file in definitions/ and in examples/ must be accepted by the schema;
- every case in cases/definition-cases.json must be accepted or refused by
  the schema as its "schema" field says;
- the schema must not refuse a case that has no problems (a file apps accept).

A folder may hold more than one schema, each for one "format" (a test file,
a study file). A file is checked with the schema of its own "format", and
with the first schema when it has none of them.

    python3 scripts/check_cases.py

Needs the package jsonschema (pip install jsonschema). What an app makes of
each case is checked by the app's own tests, which read the same cases.
"""
import copy
import json
import sys
from pathlib import Path

try:
    from jsonschema import Draft202012Validator
    from referencing import Registry, Resource
except ImportError:
    print("This check needs the package jsonschema: pip install jsonschema")
    sys.exit(2)

ROOT = Path(__file__).resolve().parent.parent


def tokens(pointer):
    """The steps of a JSON Pointer (RFC 6901)."""
    if pointer == "":
        return []
    if not pointer.startswith("/"):
        raise ValueError(f"not a JSON Pointer: {pointer}")
    return [step.replace("~1", "/").replace("~0", "~") for step in pointer[1:].split("/")]


def at(document, pointer):
    """The value at a JSON Pointer."""
    for step in tokens(pointer):
        document = document[int(step)] if isinstance(document, list) else document[step]
    return document


def apply(document, change):
    """One change of a case: {"set": pointer, "to": value}, {"remove": pointer}
    or {"copy": pointer, "to": pointer}."""
    if "copy" in change:
        change = {"set": change["to"], "to": copy.deepcopy(at(document, change["copy"]))}
    pointer = change["set"] if "set" in change else change["remove"]
    steps = tokens(pointer)
    parent = document
    for step in steps[:-1]:
        parent = parent[int(step)] if isinstance(parent, list) else parent[step]
    last = steps[-1]
    if "set" in change:
        if isinstance(parent, list):
            if int(last) == len(parent):
                parent.append(change["to"])
            else:
                parent[int(last)] = change["to"]
        else:
            parent[last] = change["to"]
    elif isinstance(parent, list):
        del parent[int(last)]
    else:
        del parent[last]


def build(case, definitions):
    """The file a case describes: (document, None), or (None, "not JSON")."""
    if "text" in case:
        try:
            return json.loads(case["text"]), None
        except ValueError:
            return None, "not JSON"
    document = copy.deepcopy(definitions[case["base"]])
    for change in case["changes"]:
        apply(document, change)
    return document, None


def validators(folder):
    """The folder's schemas: the first one, and each by the "format" it is for.
    One schema may point to another by its file name."""
    schemas = {path.name: json.loads(path.read_text(encoding="utf-8"))
               for path in sorted((folder / "schema").glob("*.schema.json"))}
    registry = Registry().with_resources(
        (name, Resource.from_contents(schema)) for name, schema in schemas.items())
    first, by_format = None, {}
    for schema in schemas.values():
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema, registry=registry)
        first = first or validator
        by_format[schema.get("properties", {}).get("format", {}).get("const")] = validator
    return first, by_format


def check(folder):
    first, by_format = validators(folder)

    def errors_in(document):
        wanted = document.get("format") if isinstance(document, dict) else None
        validator = by_format.get(wanted, first) if isinstance(wanted, str) else first
        return list(validator.iter_errors(document))

    wrong = 0

    # What a case can start from: a definition, by its id, or an example,
    # by its place ("examples/coffee-tea").
    definitions = {}
    for path in sorted((folder / "definitions").glob("*.json")) + sorted((folder / "examples").glob("*.json")):
        document = json.loads(path.read_text(encoding="utf-8"))
        if path.parent.name == "definitions":
            definitions[document["id"]] = document
        else:
            definitions[f"examples/{path.stem}"] = document
        errors = errors_in(document)
        if errors:
            wrong += 1
            print(f"{folder.name}: the schema refuses {path.parent.name}/{path.name}: {errors[0].message}")

    cases = json.loads((folder / "cases" / "definition-cases.json").read_text(encoding="utf-8"))
    names = set()
    for case in cases["cases"]:
        if case["name"] in names:
            wrong += 1
            print(f"{folder.name}: two cases are named \"{case['name']}\"")
        names.add(case["name"])
        for problem in case["problems"]:
            if problem["code"] not in cases["codes"]:
                wrong += 1
                print(f"{folder.name}: \"{case['name']}\" uses the code {problem['code']}, which is not described")
        document, unreadable = build(case, definitions)
        if unreadable:
            verdict = unreadable
        else:
            verdict = "refuses" if errors_in(document) else "accepts"
        if verdict != case["schema"]:
            wrong += 1
            print(f"{folder.name}: \"{case['name']}\": the schema {verdict}, the case says {case['schema']}")
        if verdict != "accepts" and not case["problems"]:
            wrong += 1
            print(f"{folder.name}: \"{case['name']}\" has no problems, and the schema does not accept it")

    refused = sum(1 for case in cases["cases"] if case["problems"])
    print(f"{folder.name}: {len(definitions)} definitions and examples, {len(cases['cases'])} cases "
          f"({refused} to refuse, {len(cases['cases']) - refused} to accept), {wrong} wrong")
    return wrong


def main():
    wrong = 0
    found = 0
    for folder in sorted(ROOT.iterdir()):
        if (folder / "schema").is_dir() and (folder / "cases").is_dir():
            found += 1
            wrong += check(folder)
    if not found:
        print("No test folder has both schema/ and cases/.")
        return 1
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
