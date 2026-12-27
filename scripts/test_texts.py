#!/usr/bin/env python3
"""The tests of scripts/texts.py: what it reads, what it refuses, and that a test file keeps the rest.

    python3 scripts/test_texts.py
"""
import tempfile
import unittest
from pathlib import Path

import texts

TABLE = "| name | English | Italiano |\n|---|---|---|\n"
WHY = "| name | English | Italiano | why |\n|---|---|---|---|\n"


class Texts(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def given(self, *contents, **options):
        files = []
        for at, content in enumerate(contents):
            path = self.folder / f"{at}.md"
            path.write_text(content, encoding="utf-8")
            files.append((path, path.name))
        return {name: text.values for name, text in texts.together(files, **options).items()}

    def refused(self, words, *contents, **options):
        with self.assertRaises(texts.Wrong) as caught:
            self.given(*contents, **options)
        self.assertIn(words, str(caught.exception))

    def test_a_row_and_a_long_text(self):
        self.assertEqual(
            {"done": {"en": "Done", "it": "Fine"}, "hello": {"en": "One.\n\nTwo\nthree.", "it": "Uno.\n\nDue\ntre."}},
            self.given("# Title\n\nWords for the reader.\n\n" + TABLE + "| done | Done | Fine |\n\n"
                       "## hello\n\n### en\n\nOne.\n\nTwo\nthree.\n\n### it\nUno.\n\nDue\ntre.\n"))

    def test_a_list_a_text_for_all_languages_and_spaces_kept(self):
        self.assertEqual(
            {"which": {"en": "which ", "it": "che "}, "items": {"en": ["a", "b"], "it": ["c", "d"]},
             "books": {"en": ["*One*"], "it": ["*One*"]}},
            self.given(TABLE + "| which | `which ` | `che ` |\n## items\n### en\n- a\n- b\n### it\n- c\n\n- d\n"
                       "## books\n### all\n- *One*\n"))

    def test_an_app_says_a_shared_text_in_its_own_way(self):
        shared = TABLE + "| pencil | Apple Pencil | Apple Pencil |\n| done | Done | Fine |\n"
        self.assertEqual(
            {"pencil": {"en": "Stylus", "it": "Pennino"}, "done": {"en": "Done", "it": "Fine"}, "back": {"en": "Back", "it": "Indietro"}},
            self.given(shared, TABLE + "| back | Back | Indietro |\n\n" + WHY + "| pencil | Stylus | Pennino | No Apple Pencil here. |\n"))
        self.assertEqual("Stylus", self.given(shared, "## pencil\n### why\nNone here.\n### en\nStylus\n### it\nPennino\n")["pencil"]["en"])
        self.refused("say why", shared, TABLE + "| pencil | Stylus | Pennino |\n")
        self.refused("no shared text has that name", shared, WHY + "| pencl | Stylus | Pennino | No Apple Pencil here. |\n")
        self.refused("has no reason", shared, WHY + "| pencil | Stylus | Pennino | |\n")

    def test_the_texts_of_a_test_are_not_replaced(self):
        self.refused("are not replaced", TABLE + "| start | Start | Inizio |\n",
                     WHY + "| start | Go | Via | Shorter. |\n", replacing=False)

    def test_a_place_filled_here(self):
        shared = "## source\n### en\nSee {{repository}}.\n### it\nVedi {{repository}}.\n"
        self.assertEqual({"source": {"en": "See iat.", "it": "Vedi iat."}},
                         self.given(shared, TABLE + "| repository | iat | iat |\n"))
        self.refused("needs a text named repository", shared)
        self.refused("a place that is not written", TABLE + "| a | {{my place}} | {{my place}} |\n")

    def test_a_place_the_app_fills_is_in_every_language(self):
        self.refused("not the same places", TABLE + "| count | {held} of {saved} | {held} di {salvate} |\n")

    def test_slips(self):
        for words, content in (
            ("has no text in it", TABLE + "| done | Done | |\n"),
            ("has no text in it", "## done\n### en\nDone\n"),
            ("there is no text", "## done\n### en\n### it\nFine\n"),
            ("2 columns", TABLE + "| done | Done |\n"),
            ("begins and ends with |", TABLE + "| done | Done | Fine\n"),
            ("neither a text nor words", "done | Done | Fine\n"),
            ("the columns of a table", "| name | Italiano | English |\n|---|---|---|\n"),
            ("under the columns", "| name | English | Italiano |\n| done | Done | Fine |\n"),
            ("is already at", TABLE + "| done | Done | Fine |\n| done | End | Fine |\n"),
            ("is already at", TABLE + "| done | Done | Fine |\n## done\n### all\nDone\n"),
            ("cannot be a name", TABLE + "| Done it | Done | Fine |\n"),
            ("is not a language", "## done\n### en\nDone\n### fr\nFini\n"),
            ("has 'en' twice", "## done\n### en\nDone\n### en\nDone\n"),
            ("either for all languages", "## done\n### all\nDone\n### en\nDone\n"),
            ("comes after ### and its language", "## done\nDone\n### en\nDone\n### it\nFine\n"),
            ("comes after ### and its language", "## done\n### en\nDone\n#### it\nFine\n"),
            ("neither a text nor words", "### en\nDone\n"),
            ("either every paragraph", "## items\n### en\n- a\nb\n### it\n- c\n- d\n"),
            ("the same number of paragraphs", "## items\n### en\n- a\n- b\n### it\n- c\n"),
            ("around a whole text", TABLE + "| done | `Done` it | Fine |\n"),
        ):
            with self.subTest(content):
                self.refused(words, content)

    def test_a_test_file_keeps_everything_but_its_texts(self):
        path = self.folder / "test.json"
        path.write_text('{\n  "id": "x",\n  "texts": {\n    "en": {\n      "start": "Old",\n      "instructions": [\n        "Old"\n      ]\n'
                        '    },\n    "it": {\n      "start": "Old",\n      "instructions": [\n        "Old"\n      ]\n    }\n  }\n}\n')
        words = {name: texts.Text("here", values) for name, values in
                 {"instruction1": {"en": "Go", "it": "Più veloce"}, "start": {"en": "Start", "it": "Inizio"}}.items()}
        self.assertEqual(
            '{\n  "id": "x",\n  "texts": {\n    "en": {\n      "start": "Start",\n      "instructions": [\n        "Go"\n      ]\n'
            '    },\n    "it": {\n      "start": "Inizio",\n      "instructions": [\n        "Più veloce"\n      ]\n    }\n  }\n}\n',
            texts.test_file(path, words))
        del words["start"]
        with self.assertRaises(texts.Wrong):
            texts.test_file(path, words)

    def test_the_code_says_what_the_text_says(self):
        self.assertEqual(r'"a \"b\" \$c \\ d\ne"', texts.kotlin_string('a "b" $c \\ d\ne'))
        self.assertEqual(r'"a \"b\" $c \\(d)\ne"', texts.swift_string('a "b" $c \\(d)\ne'))


if __name__ == "__main__":
    unittest.main()
