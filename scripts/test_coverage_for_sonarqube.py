#!/usr/bin/env python3
"""The tests of scripts/coverage_for_sonarqube.py: which lines it gives, and what it refuses.

    python3 scripts/test_coverage_for_sonarqube.py

scripts/test-data/swift-coverage.json holds one Swift file, what Swift's
coverage file said of it, and the lines LLVM's own report gave for the same
run. The first test holds the script to those lines. Swift writes no gaps and
no regions without a count for that file, so the two tests about them are
written by hand from LLVM's rule, and are not a comparison with LLVM.
"""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import coverage_for_sonarqube as script

EXAMPLE = json.loads((Path(__file__).resolve().parent / "test-data" / "swift-coverage.json").read_text(encoding="utf-8"))
RAN = [1, 1, 1, True, True, False]  # a region that begins on line 1 and ran once


class Lines(unittest.TestCase):
    def test_the_lines_are_those_of_llvms_own_report(self):
        lines = script.lines_of(EXAMPLE["segments"])
        self.assertEqual([tuple(line) for line in EXAMPLE["lines"]], lines)
        # What the example is there to show, said once more in words.
        ran = dict(lines)
        self.assertEqual(48, len(ran))
        self.assertEqual(37, sum(ran.values()))
        self.assertNotIn(1, ran, "a comment above the code")
        self.assertNotIn(27, ran, "the line that opens a struct")
        self.assertFalse(ran[6], "a branch the test never took")
        self.assertFalse(ran[22], "an empty line inside a function that never ran is counted with it")
        self.assertTrue(ran[15], "a closure over several lines")
        self.assertFalse(ran[48], "a closure that was made and never called")
        self.assertTrue(ran[57], "a call written over several lines")

    def test_the_lines_between_two_segments_take_the_count_before_them(self):
        self.assertEqual([(2, True), (3, True), (4, True)],
                         script.lines_of([[2, 1, 3, True, True, False], [4, 2, 0, False, False, False]]))
        self.assertEqual([(2, False), (3, False), (4, False)],
                         script.lines_of([[2, 1, 0, True, True, False], [4, 2, 0, False, False, False]]))

    def test_a_line_takes_the_largest_count_that_begins_on_it(self):
        self.assertEqual([(1, False), (2, True), (3, True)], script.lines_of([
            [1, 1, 0, True, True, False], [2, 5, 0, True, True, False], [2, 9, 4, True, True, False],
            [3, 1, 0, False, False, False]]))

    def test_a_line_that_begins_a_region_without_a_count_is_not_code(self):
        self.assertEqual([(1, True), (2, True)], script.lines_of([RAN, [3, 1, 0, False, True, False]]))

    def test_a_line_that_begins_without_a_count_and_goes_on_with_a_region_that_has_one_is_code(self):
        self.assertEqual([(1, True), (2, True)], script.lines_of([
            [1, 1, 0, False, True, False], [1, 10, 3, True, True, False], [2, 1, 0, False, False, False]]))

    def test_a_gap_does_not_count_for_the_line_it_begins_on(self):
        self.assertEqual([(1, False), (2, False), (3, True)], script.lines_of([
            [1, 1, 0, True, True, False], [2, 5, 7, True, True, True], [3, 1, 0, False, False, False]]))

    def test_no_segments_are_no_lines(self):
        self.assertEqual([], script.lines_of([]))

    def test_segments_that_swift_would_not_write_are_refused(self):
        for segments, said in (
            ([[5, 1, 1, True, True, False], [3, 1, 1, True, True, False]], "line 3 after line 5"),
            ([RAN, [script.LONGEST_FILE + 1, 1, 0, False, False, False]], "after line 1"),
            ([[0, 1, 1, True, True, False]], "line 0"),
            ([[-2, 1, 1, True, True, False]], "line -2"),
            ([["1", 1, 1, True, True, False]], "line '1'"),
            ([[True, 1, 1, True, True, False]], "line True"),
            ([[1.0, 1, 1, True, True, False]], "line 1.0"),
            ([[1, 1, 1]], "six values"),
            (["1,1,1,1,1,1"], "six values"),
        ):
            with self.assertRaises(ValueError) as refused:
                script.lines_of(segments)
            self.assertIn(said, str(refused.exception))

    def test_the_longest_file_there_can_be_is_taken(self):
        lines = script.lines_of([[script.LONGEST_FILE, 1, 1, True, True, False]])
        self.assertEqual([(script.LONGEST_FILE, True)], lines)


class OwnCode(unittest.TestCase):
    root = os.sep + os.path.join("work", "app")

    def own(self, *parts):
        return script.own_code(os.sep + os.path.join(*parts), self.root)

    def test_a_file_under_sources_is_named_from_the_apps_folder(self):
        self.assertEqual("Core/Sources/Core/Run.swift", self.own("work", "app", "Core", "Sources", "Core", "Run.swift"))

    def test_tests_and_what_the_build_writes_are_left_out(self):
        self.assertIsNone(self.own("work", "app", "Core", "Tests", "CoreTests", "RunTests.swift"))
        self.assertIsNone(self.own("work", "app", "Core", ".build", "Sources", "runner.swift"))

    def test_a_file_outside_the_app_is_left_out(self):
        self.assertIsNone(self.own("work", "other", "Sources", "Run.swift"))
        self.assertIsNone(self.own("work", "application", "Sources", "Run.swift"))
        self.assertIsNone(self.own("work", "app", "Core", "Sources", "..", "..", "..", "other", "Sources", "Run.swift"))
        self.assertIsNone(script.own_code(os.path.join("Core", "Sources", "Run.swift"), self.root))

    def test_a_name_that_goes_round_inside_the_app_is_put_straight(self):
        self.assertEqual("Core/Sources/Run.swift", self.own("work", "app", "Kit", "..", "Core", "Sources", "Run.swift"))

    def test_a_name_that_is_not_text_is_refused(self):
        for name in (7, None, ["Sources"]):
            with self.assertRaises(ValueError):
                script.own_code(name, self.root)


class Report(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        # The folder as the disk names it: a temporary folder is often reached through a link.
        self.app = Path(os.path.realpath(folder.name)) / "app"
        self.app.mkdir()
        before = os.getcwd()
        self.addCleanup(os.chdir, before)
        os.chdir(self.app)

    def coverage(self, name, files):
        """Writes a coverage file as Swift does, for {path from the app's folder: segments}."""
        entries = [{"filename": str(self.app / path), "segments": segments, "summary": {}} for path, segments in files.items()]
        (self.app / name).write_text(json.dumps({"version": "3.0.1", "type": "llvm.coverage.json.export", "data": [{"files": entries}]}), encoding="utf-8")
        return name

    def run_script(self, *names):
        """(exit code, what was printed, what was said as an error)."""
        printed, said = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(said):
            code = script.main(["coverage_for_sonarqube.py", *names])
        return code, printed.getvalue(), said.getvalue()

    def files(self, printed):
        """{path: {line: covered}} as SonarQube would read the report."""
        root = ET.fromstring(printed)
        self.assertEqual("coverage", root.tag)
        self.assertEqual({"version": "1"}, root.attrib)
        report = {}
        for file in root:
            self.assertEqual("file", file.tag)
            self.assertNotIn(file.attrib["path"], report, "a file is there once")
            numbers = [int(line.attrib["lineNumber"]) for line in file]
            self.assertEqual(sorted(set(numbers)), numbers, "the lines are in order, each once")
            report[file.attrib["path"]] = {int(line.attrib["lineNumber"]): line.attrib["covered"] for line in file}
        return report

    def test_the_example_is_reported_line_for_line(self):
        name = self.coverage("Sample.json", {"Sample/Sources/Sample/Sample.swift": EXAMPLE["segments"]})
        code, printed, said = self.run_script(name)
        self.assertEqual((0, ""), (code, said))
        self.assertTrue(printed.startswith('<?xml version="1.0" encoding="UTF-8"?>\n<coverage version="1">\n'))
        self.assertEqual({"Sample/Sources/Sample/Sample.swift": {line: "true" if ran else "false" for line, ran in EXAMPLE["lines"]}},
                         self.files(printed))

    def test_only_the_packages_own_code_is_reported_and_in_the_order_of_the_names(self):
        name = self.coverage("Core.json", {
            "Core/Sources/Core/Run.swift": [RAN],
            "Core/Sources/Core/Clock.swift": [RAN],
            "Core/Tests/CoreTests/RunTests.swift": [RAN],
            "Core/.build/derived/Sources/runner.swift": [RAN],
        })
        code, printed, _ = self.run_script(name)
        self.assertEqual(0, code)
        self.assertEqual(["Core/Sources/Core/Clock.swift", "Core/Sources/Core/Run.swift"], list(self.files(printed)))

    def test_a_file_two_packages_use_is_reported_once_and_a_line_ran_if_it_ran_in_either(self):
        # One package's file knows lines 1 and 3 of the file, the other's knows 1, 2 and 3.
        never = [[1, 1, 0, True, True, False], [1, 5, 0, False, False, False], [3, 1, 0, True, True, False], [3, 9, 0, False, False, False]]
        partly = [[1, 1, 2, True, True, False], [2, 10, 0, True, False, False], [3, 2, 0, False, False, False]]
        self.assertEqual([(1, False), (3, False)], script.lines_of(never))
        first = self.coverage("Core.json", {"Kit/Sources/Kit/CSV.swift": never, "Core/Sources/Core/Run.swift": never})
        second = self.coverage("Kit.json", {"Kit/Sources/Kit/CSV.swift": partly})
        for names in ((first, second), (second, first)):
            code, printed, _ = self.run_script(*names)
            self.assertEqual(0, code)
            self.assertEqual({
                "Core/Sources/Core/Run.swift": {1: "false", 3: "false"},
                "Kit/Sources/Kit/CSV.swift": {1: "true", 2: "true", 3: "false"},
            }, self.files(printed))

    def test_a_name_with_signs_xml_keeps_for_itself_is_still_read_back(self):
        path = 'Core/Sources/Core/A & B <"quoted">.swift'
        code, printed, _ = self.run_script(self.coverage("Core.json", {path: [RAN]}))
        self.assertEqual(0, code)
        self.assertEqual([path], list(self.files(printed)))

    def test_a_file_without_code_is_named_with_no_lines(self):
        code, printed, _ = self.run_script(self.coverage("Core.json", {"Core/Sources/Core/Empty.swift": []}))
        self.assertEqual(0, code)
        self.assertEqual({"Core/Sources/Core/Empty.swift": {}}, self.files(printed))

    def test_the_app_may_be_reached_through_a_link(self):
        link = self.app.parent / "link"
        os.symlink(self.app, link)
        os.chdir(link)
        # Swift names the files as the disk does, whatever the folder was called when it was entered.
        code, printed, _ = self.run_script(self.coverage("Core.json", {"Core/Sources/Core/Run.swift": [RAN]}))
        self.assertEqual(0, code)
        self.assertEqual(["Core/Sources/Core/Run.swift"], list(self.files(printed)))

    def test_no_code_of_the_packages_is_no_report(self):
        name = self.coverage("Core.json", {"Core/Tests/CoreTests/RunTests.swift": [RAN]})
        (self.app / "Other.json").write_text(json.dumps({"data": [{"files": [
            {"filename": str(self.app.parent / "elsewhere" / "Sources" / "Run.swift"), "segments": [RAN]}]}]}), encoding="utf-8")
        (self.app / "Empty.json").write_text(json.dumps({"data": []}), encoding="utf-8")
        for names in ((name,), ("Other.json",), ("Empty.json",), (name, "Other.json")):
            code, printed, said = self.run_script(*names)
            self.assertEqual((1, ""), (code, printed))
            self.assertIn("none of the packages' own code", said)

    def test_a_file_that_is_not_a_coverage_file_is_refused_in_words_and_nothing_is_printed(self):
        good = self.coverage("Good.json", {"Core/Sources/Core/Run.swift": [RAN]})
        damaged = {
            "NotJSON.json": "not json",
            "NoData.json": json.dumps({"other": 1}),
            "AList.json": json.dumps([1, 2]),
            "NoFiles.json": json.dumps({"data": [{}]}),
            "NoName.json": json.dumps({"data": [{"files": [{"segments": [RAN]}]}]}),
            "NoSegments.json": json.dumps({"data": [{"files": [{"filename": str(self.app / "Core/Sources/Core/Run.swift")}]}]}),
            "NameIsANumber.json": json.dumps({"data": [{"files": [{"filename": 7, "segments": [RAN]}]}]}),
            "SegmentsAreANumber.json": json.dumps({"data": [{"files": [{"filename": str(self.app / "Core/Sources/Core/Run.swift"), "segments": 7}]}]}),
            "NotText.json": None,
        }
        for name, text in damaged.items():
            if text is None:
                (self.app / name).write_bytes(bytes([255, 254, 0, 200]))
            else:
                (self.app / name).write_text(text, encoding="utf-8")
        self.coverage("OutOfOrder.json", {"Core/Sources/Core/Run.swift": [[5, 1, 1, True, True, False], [3, 1, 1, True, True, False]]})
        for name in [*damaged, "OutOfOrder.json", "Missing.json"]:
            for names in ((name,), (good, name), (name, good)):
                code, printed, said = self.run_script(*names)
                self.assertEqual((1, ""), (code, printed), name)
                self.assertIn(f"No report: {name} is not a coverage file of Swift", said)

    def test_as_a_command_it_names_the_files_from_the_folder_it_is_run_in(self):
        name = self.coverage("Core.json", {"Core/Sources/Core/Run.swift": [RAN]})
        ran = subprocess.run([sys.executable, script.__file__, name], cwd=self.app, capture_output=True, text=True)
        self.assertEqual((0, ""), (ran.returncode, ran.stderr))
        self.assertEqual({"Core/Sources/Core/Run.swift": {1: "true"}}, self.files(ran.stdout))
        # From another folder the same file holds none of that folder's code.
        elsewhere = self.app.parent / "elsewhere"
        elsewhere.mkdir()
        ran = subprocess.run([sys.executable, script.__file__, str(self.app / name)], cwd=elsewhere, capture_output=True, text=True)
        self.assertEqual((1, ""), (ran.returncode, ran.stdout))
        self.assertIn("none of the packages' own code", ran.stderr)

    def test_without_a_file_the_script_says_how_it_is_used(self):
        code, printed, said = self.run_script()
        self.assertEqual((2, ""), (code, said))
        self.assertIn("coverage_for_sonarqube.py", printed)


if __name__ == "__main__":
    unittest.main()
