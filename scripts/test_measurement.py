#!/usr/bin/env python3
"""The tests of scripts/measurement.py: what check notices and what update writes.

    python3 scripts/test_measurement.py
"""
import contextlib
import io
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

import measurement


class Measurement(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.app = Path(folder.name)
        (self.app / "Core" / "Timing").mkdir(parents=True)
        (self.app / "Core" / "Version.swift").write_text("public let measurementVersion = 1\n", encoding="utf-8")
        (self.app / "Core" / "Timing" / "Clock.swift").write_text("// the clock\n", encoding="utf-8")
        (self.app / "Core" / "Timing" / "Onset.swift").write_text("// the onset\n", encoding="utf-8")
        (self.app / "Core" / "Export.swift").write_text("// not a measuring file\n", encoding="utf-8")
        self.write({
            "format": "open-tests/measurement", "formatVersion": 1, "version": 1,
            "constant": {"file": "Core/Version.swift", "pattern": "measurementVersion = ([0-9]+)"},
            "measures": ["Core/Timing/**/*.swift", "Core/Version.swift"],
            "files": [],
            "log": [{"version": 1, "date": "2026-12-29", "what": "The first number."}],
        })
        self.quietly(measurement.update, self.app)

    def write(self, record):
        (self.app / "measurement.json").write_text(json.dumps(record), encoding="utf-8")

    def record(self):
        return json.loads((self.app / "measurement.json").read_text(encoding="utf-8"))

    def quietly(self, function, *args, **more):
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            result = function(*args, **more)
        self.said = said.getvalue()
        return result

    def check(self):
        return self.quietly(measurement.check, self.app)

    def refused(self, words, function, *args):
        with self.assertRaises(measurement.Wrong) as caught:
            self.quietly(function, *args)
        self.assertIn(words, str(caught.exception))

    def test_files_as_recorded_pass(self):
        self.assertEqual(0, self.check())
        self.assertEqual(["Core/Timing/Clock.swift", "Core/Timing/Onset.swift", "Core/Version.swift"],
                         [item["path"] for item in self.record()["files"]])

    def test_a_file_that_does_not_measure_may_change(self):
        (self.app / "Core" / "Export.swift").write_text("// changed\n", encoding="utf-8")
        self.assertEqual(0, self.check())

    def test_a_changed_measuring_file_is_noticed(self):
        (self.app / "Core" / "Timing" / "Clock.swift").write_text("// another clock\n", encoding="utf-8")
        self.assertEqual(1, self.check())
        self.assertIn("changed    Core/Timing/Clock.swift", self.said)
        self.assertIn("--raise", self.said)

    def test_a_change_of_one_byte_is_noticed(self):
        (self.app / "Core" / "Timing" / "Clock.swift").write_text("// the clock \n", encoding="utf-8")
        self.assertEqual(1, self.check())

    def test_a_new_measuring_file_is_noticed(self):
        (self.app / "Core" / "Timing" / "Deep").mkdir()
        (self.app / "Core" / "Timing" / "Deep" / "Pause.swift").write_text("// the pause\n", encoding="utf-8")
        self.assertEqual(1, self.check())
        self.assertIn("new        Core/Timing/Deep/Pause.swift", self.said)

    def test_a_measuring_file_that_is_gone_is_noticed(self):
        (self.app / "Core" / "Timing" / "Onset.swift").unlink()
        self.assertEqual(1, self.check())
        self.assertIn("gone       Core/Timing/Onset.swift", self.said)

    def test_a_path_that_names_no_file_is_refused(self):
        record = self.record()
        record["measures"].append("Core/Input/*.swift")
        self.write(record)
        self.refused('No file is at "Core/Input/*.swift"', measurement.check, self.app)

    def test_a_path_outside_the_app_is_refused(self):
        record = self.record()
        record["measures"].append("../other/*.swift")
        self.write(record)
        self.refused("not a path inside the app", measurement.check, self.app)

    def test_update_records_a_change_and_keeps_the_number(self):
        (self.app / "Core" / "Timing" / "Clock.swift").write_text("// a comment more\n", encoding="utf-8")
        self.assertEqual(0, self.quietly(measurement.update, self.app))
        self.assertEqual(0, self.check())
        self.assertEqual(1, self.record()["version"])
        self.assertEqual(1, len(self.record()["log"]))

    def test_raise_gives_the_next_number_in_the_code_and_in_the_log(self):
        (self.app / "Core" / "Timing" / "Clock.swift").write_text("// another clock\n", encoding="utf-8")
        self.assertEqual(0, self.quietly(measurement.update, self.app, " The onset is taken from another clock. ",
                                         today=date(2027, 1, 15)))
        self.assertEqual("public let measurementVersion = 2\n",
                         (self.app / "Core" / "Version.swift").read_text(encoding="utf-8"))
        record = self.record()
        self.assertEqual(2, record["version"])
        self.assertEqual({"version": 2, "date": "2027-01-15", "what": "The onset is taken from another clock."},
                         record["log"][-1])
        # The file with the number is one of those that measure, and is recorded as it is now.
        self.assertEqual(0, self.check())

    def test_raise_needs_words(self):
        self.refused("needs a sentence", measurement.update, self.app, "  ")
        self.assertEqual(1, self.record()["version"])

    def test_the_code_and_the_record_must_say_the_same_number(self):
        (self.app / "Core" / "Version.swift").write_text("public let measurementVersion = 3\n", encoding="utf-8")
        self.assertEqual(1, self.check())
        self.assertIn("The code says 3 and measurement.json says 1.", self.said)
        self.refused("put the code right first", measurement.update, self.app)

    def test_the_number_must_be_in_the_code_once(self):
        (self.app / "Core" / "Version.swift").write_text("// no number here\n", encoding="utf-8")
        self.refused("found 0 times", measurement.check, self.app)
        (self.app / "Core" / "Version.swift").write_text(
            "let measurementVersion = 1\nlet old = measurementVersion = 1\n", encoding="utf-8")
        self.refused("found 2 times", measurement.check, self.app)

    def test_the_log_has_one_entry_for_each_number(self):
        record = self.record()
        record["log"] = []
        self.write(record)
        self.assertEqual(1, self.check())
        self.assertIn("one entry for each number from 1 to 1", self.said)

    def test_a_file_that_is_not_the_record_is_refused(self):
        self.write({"format": "something else", "formatVersion": 1})
        self.refused("is not of the format", measurement.check, self.app)
        (self.app / "measurement.json").write_text("{", encoding="utf-8")
        self.refused("is not JSON", measurement.check, self.app)
        (self.app / "measurement.json").unlink()
        self.refused("There is no measurement.json", measurement.check, self.app)

    def test_a_number_that_is_not_a_whole_number_from_one_is_refused(self):
        for number in (0, -1, 1.5, "1", True, None):
            record = self.record()
            record["version"] = number
            self.write(record)
            self.refused("whole number from 1", measurement.check, self.app)

    def test_a_file_that_is_not_text_is_taken_as_it_is(self):
        record = self.record()
        record["measures"].append("Core/click.wav")
        self.write(record)
        (self.app / "Core" / "click.wav").write_bytes(bytes([0, 255, 254, 13, 10]))
        self.assertEqual(0, self.quietly(measurement.update, self.app))
        self.assertEqual(0, self.check())
        (self.app / "Core" / "click.wav").write_bytes(bytes([0, 255, 254, 10]))
        self.assertEqual(1, self.check())


if __name__ == "__main__":
    unittest.main()
