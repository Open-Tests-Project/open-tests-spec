#!/usr/bin/env python3
"""Write the texts of the tests and of the apps from their Markdown files.

A sentence is written once, in a Markdown file a person can read and
correct, and this script puts it where it is used.

    python3 scripts/texts.py tests [--check]     in the shared repository
    python3 scripts/texts.py app [--check]       in an app

tests   The "texts" of each test in iat/definitions, from iat/texts/tests.md
        (what the tests say alike) and iat/texts/<test>.md (what is a test's
        own). Everything else in a test file is left as it is.
app     The app's file of texts, from the files texts.json names: the shared
        ones first, the app's own last.
--check Write nothing; exit code 1 when a file is not the one its texts give.

The form of a Markdown file. It is strict, so that a slip stops the script
and does not reach a screen:

    # A heading, then any words: they are for the reader and go nowhere.

    | name     | English  | Italiano     |
    |----------|----------|--------------|
    | settings | Settings | Impostazioni |

    ## stopTestQuestion
    ### en
    Stop the test? Your answers so far will be lost.
    ### it
    Vuoi interrompere il test? Le risposte date finora andranno perse.

- A short text is a row of a table, a long one has a heading of its own.
  After a long text only another one can follow, or a new "# heading".
- Every text is there in every language. "### all" in place of the languages
  is for what is never translated, such as an article's title.
- A line break is a line break of the text: a paragraph stays on one line.
- A text whose every paragraph begins with "- " is a list.
- `a text between backticks` keeps the spaces at its ends.
- {name} is filled by the app while it runs and must be in every language.
  {{name}} is filled here, with the text of that name, which then is not a
  text of its own.
- An app may say a shared text in its own way: the same name in its own
  file, with the reason in a fourth column "why", or under "### why". A name
  that is not among the shared ones has no reason, and is the app's own.
  The texts of a test cannot be replaced: they are the same on every device.

This script is itself a shared file: its home is scripts/texts.py in the
shared repository.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Code, the name at the top of a table's column, the name in the apps' code. The first is what an app falls back to.
LANGUAGES = [("en", "English", "english"), ("it", "Italiano", "italian")]
CODES = [code for code, _, _ in LANGUAGES]
COLUMNS = ["name"] + [title for _, title, _ in LANGUAGES]

NAME = re.compile(r"[a-z][A-Za-z0-9]*")
FILLED_BY_APP = re.compile(r"(?<!\{)\{(\w+)\}(?!\})")
FILLED_HERE = re.compile(r"\{\{(\w+)\}\}")


class Wrong(Exception):
    """Something in a file of texts that a person has to put right."""


class Text:
    def __init__(self, where, values, why=None):
        self.where = where      # file and line, for a message
        self.values = values    # code: a string, or a list of strings
        self.why = why          # why an app says it in its own way


def parts(value):
    return value if isinstance(value, list) else [value]


# Reading

def cells(line, where):
    line = line.strip()
    if not (line.startswith("|") and line.endswith("|") and len(line) > 1):
        raise Wrong(f"{where}: a row of a table begins and ends with |")
    if "\\|" in line:
        raise Wrong(f"{where}: a text with a | in it needs a heading of its own")
    return [cell.strip() for cell in line[1:-1].split("|")]


def exact(text, where):
    """A text between backticks without them; any other as it is."""
    if len(text) > 2 and text[0] == text[-1] == "`" and "`" not in text[1:-1]:
        return text[1:-1]
    if "`" in text:
        raise Wrong(f"{where}: backticks go around a whole text")
    return text


def body(lines, where):
    text = "\n".join(line.rstrip() for line in lines).strip("\n")
    if not text.strip():
        raise Wrong(f"{where}: there is no text")
    paragraphs = [part for part in re.split(r"\n+", text) if part]
    listed = [part.startswith("- ") for part in paragraphs]
    if all(listed):
        return [part[2:].strip() for part in paragraphs]
    if any(listed):
        raise Wrong(f"{where}: either every paragraph begins with '- ' or none does")
    return exact(text, where)


def read(path, label=None):
    """The texts of one file, by name, in the order of the file."""
    label = label or path.name
    if not path.is_file():
        raise Wrong(f"{label}: there is no such file")
    lines = path.read_text(encoding="utf-8").split("\n")
    texts = {}

    def add(name, where, values, why):
        if not NAME.fullmatch(name):
            raise Wrong(f"{where}: '{name}' cannot be a name (letters and digits, a small letter first)")
        if name in texts:
            raise Wrong(f"{where}: {name} is already at {texts[name].where}")
        if "all" in values:
            if len(values) > 1:
                raise Wrong(f"{where}: {name} is either for all languages or for each")
            values = {code: values["all"] for code in CODES}
        missing = [code for code in CODES if not values.get(code)]
        if missing:
            raise Wrong(f"{where}: {name} has no text in {', '.join(missing)}")
        texts[name] = Text(where, {code: values[code] for code in CODES}, why)

    i = 0
    while i < len(lines):
        line, where = lines[i], f"{label}:{i + 1}"
        if line.startswith("## "):
            name, values, why = line[3:].strip(), {}, None
            i += 1
            while i < len(lines) and not re.match(r"##? ", lines[i]):
                at = f"{label}:{i + 1}"
                if not lines[i].strip():
                    i += 1
                    continue
                if not lines[i].startswith("### "):
                    raise Wrong(f"{at}: under {name}, a text comes after ### and its language")
                part = lines[i][4:].strip()
                if part not in CODES + ["all", "why"]:
                    raise Wrong(f"{at}: '{part}' is not a language of the apps ({', '.join(CODES)}), nor 'all' or 'why'")
                if part in values or (part == "why" and why):
                    raise Wrong(f"{at}: {name} has '{part}' twice")
                start = i = i + 1
                while i < len(lines) and not re.match(r"#{1,6}( |$)", lines[i]):
                    i += 1
                value = body(lines[start:i], at)
                if part == "why":
                    why = " ".join(parts(value))
                else:
                    values[part] = value
            add(name, where, values, why)
        elif line.startswith("|"):
            header = cells(line, where)
            if header not in (COLUMNS, COLUMNS + ["why"]):
                raise Wrong(f"{where}: the columns of a table are {' | '.join(COLUMNS)}, and 'why' when needed")
            i += 1
            if i == len(lines) or not re.fullmatch(r"\|(\s*:?-+:?\s*\|)+", lines[i].strip()):
                raise Wrong(f"{where}: under the columns comes a row of |---|")
            i += 1
            while i < len(lines) and lines[i].startswith("|"):
                at = f"{label}:{i + 1}"
                row = cells(lines[i], at)
                if len(row) != len(header):
                    raise Wrong(f"{at}: {len(row)} columns where the table has {len(header)}")
                why = None
                if len(header) > len(COLUMNS):
                    why = row.pop()
                    if not why:
                        raise Wrong(f"{at}: {row[0]} has no reason")
                add(row[0], at, dict(zip(CODES, (exact(cell, at) for cell in row[1:]))), why)
                i += 1
        elif "|" in line or re.match(r"#{3,}|##$", line):
            raise Wrong(f"{where}: neither a text nor words for the reader")
        else:
            i += 1
    return texts


# Putting together

def together(files, replacing=True):
    """The texts of several (path, label), the later ones over the earlier."""
    texts = {}
    for at, (path, label) in enumerate(files):
        for name, text in read(path, label).items():
            if name in texts:
                if not replacing:
                    raise Wrong(f"{text.where}: {name} is already at {texts[name].where}, and a test's texts are not replaced")
                if not text.why:
                    raise Wrong(f"{text.where}: {name} is a shared text ({texts[name].where}): say why this app needs its own")
            elif text.why:
                raise Wrong(f"{text.where}: {name} has a reason, but no shared text has that name")
            texts[name] = text
    return filled(texts)


def filled(texts):
    used = set()

    def fill(name, code, part):
        def one(match):
            other = match[1]
            if other not in texts:
                raise Wrong(f"{texts[name].where}: {name} needs a text named {other}, and there is none")
            value = texts[other].values[code]
            if isinstance(value, list) or FILLED_HERE.search(value):
                raise Wrong(f"{texts[other].where}: {other} fills a place in {name}, so it is one text without places of its own")
            used.add(other)
            return value
        return FILLED_HERE.sub(one, part)

    done = {}
    for name, text in texts.items():
        values = {}
        for code, value in text.values.items():
            new = [fill(name, code, part) for part in parts(value)]
            if any("{{" in part or "}}" in part for part in new):
                raise Wrong(f"{text.where}: {name} has a place that is not written {{{{name}}}}")
            values[code] = new if isinstance(value, list) else new[0]
        first = values[CODES[0]]
        for code, value in values.items():
            if isinstance(value, list) != isinstance(first, list) or len(parts(value)) != len(parts(first)):
                raise Wrong(f"{text.where}: {name} has not the same number of paragraphs in {CODES[0]} and {code}")
            for a, b in zip(parts(first), parts(value)):
                if sorted(FILLED_BY_APP.findall(a)) != sorted(FILLED_BY_APP.findall(b)):
                    raise Wrong(f"{text.where}: {name} has not the same places {{…}} in {CODES[0]} and {code}")
        done[name] = Text(text.where, values, text.why)
    return {name: text for name, text in done.items() if name not in used}


# The tests

def test_texts(texts, code):
    """The "texts" of a test file in one language."""
    result = {}
    for name, text in texts.items():
        block = re.fullmatch(r"instruction(\d+)", name)
        if block:
            instructions = result.setdefault("instructions", [])
            if int(block[1]) != len(instructions) + 1:
                raise Wrong(f"{text.where}: {name} comes after instruction{len(instructions)}")
            instructions.append(text.values[code])
        else:
            result[name] = text.values[code]
    return result


def test_file(path, texts):
    """The test file at path with these texts, as it is to be written."""
    test = json.loads(path.read_text(encoding="utf-8"))
    if list(test["texts"]) != CODES:
        raise Wrong(f"{path.name}: its languages are not {', '.join(CODES)}")
    for code in CODES:
        new, old = test_texts(texts, code), test["texts"][code]
        if set(new) != set(old):
            raise Wrong(f"{path.name}: the test file and the files of texts do not hold the same names: "
                        + ", ".join(sorted(set(new) ^ set(old))))
        test["texts"][code] = {name: new[name] for name in old}
    return json.dumps(test, indent=2, ensure_ascii=False) + "\n"


def tests():
    folder = ROOT / "iat" / "texts"
    result = []
    for path in sorted((ROOT / "iat" / "definitions").glob("*.json")):
        files = [(folder / "tests.md", "iat/texts/tests.md"), (folder / f"{path.stem}.md", f"iat/texts/{path.stem}.md")]
        result.append((path, test_file(path, together(files, replacing=False))))
    return result


# An app

def header(files, open_, each, close):
    return [*open_, *(f"{each}{line}".rstrip() for line in (
        "The texts of the app itself, in the languages of the tests that come with",
        "it. The texts of a test (instructions, labels, results) are in its file,",
        "so one choice of language drives both.",
        "",
        "Written by scripts/texts.py: do not edit it. The texts are in",
        f"{', '.join(files[:-1])} and {files[-1]}.")), *close]


def kotlin_string(text):
    for old, new in (("\\", "\\\\"), ('"', '\\"'), ("$", "\\$"), ("\n", "\\n")):
        text = text.replace(old, new)
    return f'"{text}"'


def kotlin(texts, package, files):
    def value(value):
        if isinstance(value, list):
            return "listOf(\n" + "".join(f"                {kotlin_string(part)},\n" for part in value) + "            )"
        return kotlin_string(value)

    out = [f"package {package}", "", *header(files, ["/**"], " * ", [" */"]), "class Strings("]
    first = CODES[0]
    out += [f"    val {name}: {'List<String>' if isinstance(text.values[first], list) else 'String'},"
            for name, text in texts.items()]
    out += [") {", "    companion object {", "        fun of(language: String): Strings = when (language) {"]
    out += [f'            "{code}" -> {name}' for code, _, name in LANGUAGES[1:]]
    out += [f"            else -> {LANGUAGES[0][2]}", "        }", "",
            "        /** Fills the `{name}` places of [template]. */",
            "        fun fill(template: String, vararg values: kotlin.Pair<String, String>): String =",
            '            values.fold(template) { text, (name, value) -> text.replace("{$name}", value) }']
    for code, _, name in LANGUAGES:
        out += ["", f"        val {name} = Strings("]
        out += [f"            {field} = {value(text.values[code])}," for field, text in texts.items()]
        out += ["        )"]
    return "\n".join(out + ["    }", "}", ""])


def swift_string(text):
    for old, new in (("\\", "\\\\"), ('"', '\\"'), ("\n", "\\n")):
        text = text.replace(old, new)
    return f'"{text}"'


def swift(texts, files):
    def value(value):
        if isinstance(value, list):
            return "[\n" + "".join(f"            {swift_string(part)},\n" for part in value) + "        ]"
        return swift_string(value)

    out = [*header(files, [], "// ", []), "", "import Foundation", "", "struct AppStrings {"]
    first = CODES[0]
    out += [f"    let {name}: {'[String]' if isinstance(text.values[first], list) else 'String'}"
            for name, text in texts.items()]
    out += ["", "    static func `for`(_ language: String) -> AppStrings {", "        switch language {"]
    out += [f'        case "{code}": .{name}' for code, _, name in LANGUAGES[1:]]
    out += [f"        default: .{LANGUAGES[0][2]}", "        }", "    }", "",
            "    /// Fills the `{name}` places of `template`.",
            "    static func fill(_ template: String, _ values: [String: String]) -> String {",
            '        values.reduce(template) { $0.replacingOccurrences(of: "{\\($1.key)}", with: $1.value) }',
            "    }"]
    for code, _, name in LANGUAGES:
        out += ["", f"    static let {name} = AppStrings("]
        out += [",\n".join(f"        {field}: {value(text.values[code])}" for field, text in texts.items())]
        out += ["    )"]
    return "\n".join(out + ["}", ""])


def app():
    path = ROOT / "texts.json"
    if not path.is_file():
        raise Wrong("texts.json: there is no such file in the app's top folder")
    settings = json.loads(path.read_text(encoding="utf-8"))
    files = settings["shared"] + [settings["own"]]
    texts = together([(ROOT / name, name) for name in files])
    if "swift" in settings:
        return [(ROOT / settings["swift"]["file"], swift(texts, files))]
    return [(ROOT / settings["kotlin"]["file"], kotlin(texts, settings["kotlin"]["package"], files))]


def main(argv):
    args = argv[1:]
    check = "--check" in args
    if check:
        args.remove("--check")
    if args not in (["tests"], ["app"]):
        print(__doc__)
        return 2
    try:
        results = tests() if args == ["tests"] else app()
    except Wrong as wrong:
        print(wrong)
        return 1
    changed = [(path, data) for path, data in results
               if not path.is_file() or path.read_bytes() != data.encode("utf-8")]
    for path, data in changed:
        name = path.relative_to(ROOT)
        if check:
            print(f"not what its texts give   {name}  (edit the Markdown file, then run this script without --check)")
        else:
            path.write_bytes(data.encode("utf-8"))
            print(f"written  {name}" + ("  (a test whose texts change needs a new version)" if args == ["tests"] else ""))
    if check and changed:
        return 1
    print(f"{len(results)} file(s) are what their texts give")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
