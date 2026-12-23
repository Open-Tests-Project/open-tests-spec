#!/usr/bin/env python3
"""Check each test's schema against its definitions and its cases.

For every test folder that has schema/ and cases/:

- every file in definitions/ and in examples/ must be accepted by the schema;
- every case in cases/definition-cases.json must be accepted or refused by
  the schema as its "schema" field says;
- the schema must not refuse a case that has no problems (a file apps accept);
- when there is cases/draft-cases.json, the cases of a test being written in
  an editor: each must start from a file that is there, use only the steps
  and the issues the file describes, and a whole file it expects must be
  accepted by the schema. The ids it expects from names, and the words it
  expects from typed lists, are worked out again here from the rule in words.

A folder may hold more than one schema, each for one "format" (a test file,
a study file). A file is checked with the schema of its own "format", and
with the first schema when it has none of them.

    python3 scripts/check_cases.py

Needs the package jsonschema (pip install jsonschema). What an app makes of
each case is checked by the app's own tests, which read the same cases.
"""
import copy
import json
import re
import sys
import unicodedata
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


def slug(text, longest=56):
    """The id made from a name: lowercase letters without their accents,
    digits, and one hyphen for whatever lies between them."""
    plain = unicodedata.normalize("NFKD", text.casefold())
    made, gap = "", False
    for character in plain:
        if unicodedata.combining(character):
            continue
        if "a" <= character <= "z" or "0" <= character <= "9":
            made += ("-" if gap and made else "") + character
            gap = False
        else:
            gap = True
        if len(made) >= longest:
            break
    return made


def words_in(text):
    """The words of a typed list: one on each line, or separated by commas or semicolons."""
    return [word.strip(" \t") for word in re.split(r"[\n\r,;]", text) if word.strip(" \t")]


def check_drafts(folder, definitions, errors_in):
    """The cases of a test being written in an editor. Returns how many are wrong."""
    path = folder / "cases" / "draft-cases.json"
    if not path.is_file():
        return 0
    drafts = json.loads(path.read_text(encoding="utf-8"))
    wrong, names = 0, set()

    def fault(case, text):
        nonlocal wrong
        wrong += 1
        print(f"{folder.name}: draft \"{case['name']}\": {text}")

    templates = {path.stem for path in (folder / "templates").glob("*.json")}
    for case in drafts["cases"]:
        if case["name"] in names:
            fault(case, "another case has this name")
        names.add(case["name"])
        start = case["start"]
        kinds = [key for key in ("new", "copyOf", "editing") if key in start]
        if len(kinds) != 1:
            fault(case, "the start must be one of new, copyOf, editing")
        elif kinds[0] == "new":
            if start["new"] not in templates:
                fault(case, f"there is no blank test \"{start['new']}\"")
        elif start[kinds[0]] not in definitions:
            fault(case, f"there is no test \"{start[kinds[0]]}\" to start from")
        for step in case.get("steps", []):
            if len([key for key in step if key in drafts["steps"]]) != 1:
                fault(case, f"a step must be one of those described: {json.dumps(step, ensure_ascii=False)}")
        for issue in case["issues"]:
            if issue["code"] not in drafts["issues"]:
                fault(case, f"the issue {issue['code']} is not described")
        if case["ready"] and case["issues"]:
            fault(case, "ready, and with issues")
        for pointer in list(case.get("values", {})) + case.get("absent", []):
            if not pointer.startswith("/"):
                fault(case, f"\"{pointer}\" is not a pointer")
        if "file" in case:
            errors = errors_in(case["file"])
            if errors:
                fault(case, f"the schema refuses its file: {errors[0].message}")
            if case["file"].get("id") != case["id"]:
                fault(case, "its file has another id")
            if not case["ready"]:
                fault(case, "a whole file is expected of a test that is not ready")
    for entry in drafts.get("slugs", []):
        if slug(entry["text"]) != entry["slug"]:
            wrong += 1
            print(f"{folder.name}: the id of \"{entry['text']}\" is given as \"{entry['slug']}\", the rule gives \"{slug(entry['text'])}\"")
    for entry in drafts.get("words", []):
        if words_in(entry["text"]) != entry["words"]:
            wrong += 1
            print(f"{folder.name}: the words of {json.dumps(entry['text'])} are given as {entry['words']}, the rule gives {words_in(entry['text'])}")
    ready = sum(1 for case in drafts["cases"] if case["ready"])
    print(f"{folder.name}: {len(drafts['cases'])} cases of a test being written ({ready} ready to save), "
          f"{len(drafts.get('slugs', []))} ids from names, {len(drafts.get('words', []))} typed lists, {wrong} wrong")
    return wrong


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
    return wrong + check_drafts(folder, definitions, errors_in)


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
