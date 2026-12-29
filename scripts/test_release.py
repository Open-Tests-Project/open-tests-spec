#!/usr/bin/env python3
"""The tests of scripts/release.py: what check notices, what the notes say and what publish runs.

    python3 scripts/test_release.py
"""
import contextlib
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import release

PROJECT = ("MARKETING_VERSION = {version};\nCURRENT_PROJECT_VERSION = {build};\n"
           "MARKETING_VERSION = {version};\nCURRENT_PROJECT_VERSION = {build};\n")
GRADLE = 'android {{\n    defaultConfig {{\n        versionCode = {build}\n        versionName = "{version}"\n    }}\n}}\n'
SHARED = "27837bf7628397ec47395e2f664f98dcc7674442"
# A stand-in for GitHub's "gh": it writes down what it was asked, with the notes it was given, and
# knows only the releases listed in the file "there".
GH = """#!/bin/sh
here="$(dirname "$0")"
echo "$@" >> "$here/asked"
if [ "$2" = view ]; then grep -q -x "$3" "$here/there" 2>/dev/null; exit $?; fi
while [ $# -gt 0 ]; do
    if [ "$1" = --notes-file ]; then cat "$2" >> "$here/notes"; fi
    shift
done
[ ! -f "$here/refuse" ]
"""


class Release(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.app = Path(folder.name) / "app"
        self.tools = Path(folder.name) / "tools"
        (self.app / "app.xcodeproj").mkdir(parents=True)
        self.tools.mkdir()
        self.git("init", "-q", "-b", "main")
        # The repository's own identity: a machine without one, as GitHub's are, could not make a tag.
        self.git("config", "user.name", "A test")
        self.git("config", "user.email", "test@example.org")
        self.first = self.commit("1.0", "3")
        (self.app / "measurement.json").write_text(json.dumps({"version": 2}), encoding="utf-8")
        (self.app / "shared.json").write_text(json.dumps({"repository": "open-tests-spec", "commit": SHARED}),
                                              encoding="utf-8")
        self.second = self.commit("1.0.1", "6")
        self.write("1.0", commit=self.first, submitted="2026-12-20", inStore="2026-12-22")
        self.write("1.0.1", commit=self.second)

    def git(self, *args):
        ran = subprocess.run(["git", "-C", str(self.app), "-c", "user.name=A test", "-c", "user.email=test@example.org",
                              *args], capture_output=True)
        self.assertEqual(0, ran.returncode, ran.stderr.decode())
        return ran.stdout.decode().strip()

    def commit(self, version, build, text=PROJECT, where="app.xcodeproj/project.pbxproj"):
        (self.app / where).parent.mkdir(parents=True, exist_ok=True)
        (self.app / where).write_text(text.format(version=version, build=build), encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", f"Version {version}")
        return self.git("rev-parse", "HEAD")

    def write(self, version, text="What the version brings.\n", **header):
        lines = {"title": f"An app for iOS {version}", "commit": self.second, "store": "App Store",
                 "submitted": "2026-12-29", "inStore": ""}
        lines.update(header)
        (self.app / "releases").mkdir(exist_ok=True)
        (self.app / "releases" / f"{version}.md").write_text(
            "---\n" + "".join(f"{key}: {value}\n" for key, value in lines.items() if value is not None)
            + "---\n\n" + text, encoding="utf-8")

    def quietly(self, function, *args, **more):
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            result = function(*args, **more)
        self.said = said.getvalue()
        return result

    def check(self):
        return self.quietly(release.check, self.app)

    def refused(self, words, function, *args, **more):
        with self.assertRaises(release.Wrong) as caught:
            self.quietly(function, *args, **more)
        self.assertIn(words, str(caught.exception))

    def notes(self, version):
        return release.notes(self.app, release.one(self.app, version))

    def with_gh(self, there=()):
        (self.tools / "gh").write_text(GH, encoding="utf-8")
        (self.tools / "gh").chmod(0o755)
        (self.tools / "there").write_text("".join(tag + "\n" for tag in there), encoding="utf-8")
        before = os.environ["PATH"]
        os.environ["PATH"] = f"{self.tools}{os.pathsep}{before}"
        self.addCleanup(os.environ.__setitem__, "PATH", before)
        self.on_github(True)

    def on_github(self, there):
        before = os.environ.get("GITHUB_ACTIONS")
        if there:
            os.environ["GITHUB_ACTIONS"] = "true"
        else:
            os.environ.pop("GITHUB_ACTIONS", None)
        self.addCleanup(lambda: os.environ.pop("GITHUB_ACTIONS", None) if before is None
                        else os.environ.__setitem__("GITHUB_ACTIONS", before))

    def asked(self):
        path = self.tools / "asked"
        return path.read_text(encoding="utf-8").splitlines() if path.is_file() else []

    # check

    def test_files_that_name_the_code_of_their_versions_pass(self):
        self.assertEqual(0, self.check())
        self.assertIn("2 release files", self.said)
        self.assertIn("the latest is 1.0.1", self.said)

    def test_a_folder_without_a_release_is_refused(self):
        for path in (self.app / "releases").glob("*.md"):
            path.unlink()
        self.refused("There is no release file", release.check, self.app)

    def test_a_file_not_named_after_a_version_is_refused(self):
        (self.app / "releases" / "next.md").write_text("---\n---\n", encoding="utf-8")
        self.refused("named after its version", release.check, self.app)

    def test_a_header_that_is_not_the_five_lines_is_refused(self):
        (self.app / "releases" / "1.0.1.md").write_text("What the version brings.\n", encoding="utf-8")
        self.refused("must begin with its header", release.check, self.app)
        self.write("1.0.1", store=None)
        self.refused('has no "store"', release.check, self.app)
        self.write("1.0.1", tag="v9")
        self.refused('it has "tag: v9"', release.check, self.app)
        self.write("1.0.1", title="")
        self.refused('"title" is empty', release.check, self.app)
        self.write("1.0.1", title="An app for iOS 1.0")
        self.refused("must end with the version, 1.0.1", release.check, self.app)
        self.write("1.0.1", commit=self.second[:7])
        self.refused("whole commit id", release.check, self.app)
        self.write("1.0.1", store="A shop")
        self.refused('"store" must be one of', release.check, self.app)
        self.write("1.0.1", text="")
        self.refused("does not say what the version brings", release.check, self.app)

    def test_a_day_that_is_not_a_day_is_refused(self):
        for submitted in ("", "29 December 2026", "2026-12-32", "2026-1-5"):
            self.write("1.0.1", submitted=submitted)
            self.refused('"submitted" must be a day', release.check, self.app)
        self.write("1.0.1", inStore="soon")
        self.refused('"inStore" must be a day', release.check, self.app)
        self.write("1.0.1", inStore="2026-12-28")
        self.refused('"inStore" is before "submitted"', release.check, self.app)

    def test_a_commit_of_another_version_is_noticed(self):
        self.write("1.0.1", commit=self.first)
        self.assertEqual(1, self.check())
        self.assertIn(f"the code at commit {self.first[:7]} is version 1.0", self.said)

    def test_a_commit_that_is_not_here_is_refused(self):
        self.write("1.0.1", commit="0" * 40)
        self.refused("commit 0000000 is not in this repository", release.check, self.app)

    def test_a_commit_outside_the_branch_is_noticed(self):
        self.git("checkout", "-q", "-b", "aside", self.first)
        aside = self.commit("1.0.1", "7")
        self.git("checkout", "-q", "main")
        self.write("1.0.1", commit=aside)
        self.assertEqual(1, self.check())
        self.assertIn("is not in the history of this branch", self.said)

    def test_a_tag_on_another_commit_is_noticed(self):
        self.git("tag", "v1.0.1", self.first)
        self.assertEqual(1, self.check())
        self.assertIn(f"the tag v1.0.1 is on commit {self.first[:7]}, and the file names {self.second[:7]}", self.said)

    def test_a_project_with_two_versions_is_refused(self):
        both = self.commit("1.0.2", "8", text=PROJECT + "MARKETING_VERSION = 9.9;\n")
        self.write("1.0.2", commit=both)
        self.refused("must have one value for MARKETING_VERSION", release.check, self.app)

    def test_a_commit_with_no_place_for_the_version_is_refused(self):
        self.git("rm", "-q", "-r", "app.xcodeproj")
        self.git("commit", "-q", "-m", "No project")
        self.write("1.0.2", commit=self.git("rev-parse", "HEAD"))
        self.refused("one Xcode project or one app/build.gradle.kts", release.check, self.app)

    def test_a_link_into_the_shared_repository_must_be_at_the_commit_of_the_shared_files(self):
        link = "See [the description](https://github.com/Open-Tests-Project/open-tests-spec/blob/{}/iat/spec.md).\n"
        self.write("1.0.1", text=link.format(SHARED))
        self.assertEqual(0, self.check())
        self.write("1.0.1", text=link.format("main"))
        self.assertEqual(1, self.check())
        self.assertIn('a link into open-tests-spec is at "main"', self.said)
        self.write("1.0.1", text=link.format("0" * 40))
        self.assertEqual(1, self.check())
        # A version from before the app took shared files has no commit to hold a link to.
        self.write("1.0", text=link.format("main"), commit=self.first, submitted="2026-12-20")
        self.write("1.0.1")
        self.assertEqual(0, self.check())

    def test_a_note_in_the_gradle_file_sets_no_version(self):
        self.git("rm", "-q", "-r", "app.xcodeproj")
        noted = ('// versionName = "9.9"\n/* versionCode = 99\n   versionName = "8.8" */\n'
                 + GRADLE + '// see https://example.org for versionCode = 7\n')
        android = self.commit("2.1.0", "11", text=noted, where="app/build.gradle.kts")
        self.write("2.1.0", commit=android, title="An app for Android 2.1.0", store="Google Play")
        self.assertEqual(0, self.check())
        self.assertIn("| Version | 2.1.0, version code 11 |", self.notes("2.1.0"))
        only_noted = self.commit("2.2.0", "12", text='// versionName = "2.2.0"\n// versionCode = 12\n',
                                 where="app/build.gradle.kts")
        self.write("2.2.0", commit=only_noted, title="An app for Android 2.2.0", store="Google Play")
        self.refused("must have one value for versionName", release.check, self.app)

    def test_records_that_are_not_what_they_should_be_are_refused(self):
        for file, content, words in (
                ("measurement.json", json.dumps({"version": {"major": 2}}), "is not a whole number from 1"),
                ("measurement.json", json.dumps({"version": True}), "is not a whole number from 1"),
                ("shared.json", json.dumps({"repository": "open-tests-spec", "commit": "27837bf"}),
                 "is not a whole commit id"),
                ("shared.json", json.dumps({"repository": "open-tests-spec"}), 'has no "commit" to read')):
            before = (self.app / file).read_bytes()
            (self.app / file).write_text(content, encoding="utf-8")
            self.write("1.0.2", commit=self.commit("1.0.2", "8"))
            self.refused(words, release.check, self.app)
            (self.app / file).write_bytes(before)
        (self.app / "measurement.json").write_bytes(bytes([0xff, 0xfe, 0x00]))
        self.write("1.0.2", commit=self.commit("1.0.2", "9"))
        self.refused("is not text in UTF-8", release.check, self.app)

    def test_a_clone_without_history_checks_the_form_only(self):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "The releases")
        shallow = self.app.parent / "shallow"
        subprocess.run(["git", "clone", "-q", "--depth", "1", self.app.as_uri(), str(shallow)], check=True,
                       capture_output=True)
        self.assertEqual(0, self.quietly(release.check, shallow))
        self.assertIn("has no history", self.said)
        (shallow / "releases" / "1.0.1.md").write_text("no header\n", encoding="utf-8")
        self.refused("must begin with its header", release.check, shallow)

    # notes

    def test_the_notes_say_where_the_version_stands_and_what_the_code_says(self):
        notes = self.notes("1.0.1")
        self.assertTrue(notes.startswith(
            "**Sent to Apple for review on 29 December 2026. Once the App Store has this version, this page says "
            "since when.**\n\nWhat the version brings.\n\n"))
        self.assertIn("| Version | 1.0.1, build 6 |", notes)
        self.assertIn(f"| Built from | {self.second} |", notes)
        self.assertIn("| Measurement version | 2 |", notes)
        self.assertIn(f"| Shared files | Open-Tests-Project/open-tests-spec@{SHARED} |", notes)

    def test_a_version_the_store_has_says_since_when(self):
        notes = self.notes("1.0")
        self.assertTrue(notes.startswith("**In the App Store since 22 December 2026.**\n"))
        self.assertIn("| Version | 1.0, build 3 |", notes)

    def test_a_commit_without_the_two_records_leaves_their_rows_out(self):
        notes = self.notes("1.0")
        self.assertNotIn("Measurement version", notes)
        self.assertNotIn("Shared files", notes)

    def test_an_app_for_android_names_its_version_code_and_google(self):
        self.git("rm", "-q", "-r", "app.xcodeproj")
        android = self.commit("2.1.0", "11", text=GRADLE, where="app/build.gradle.kts")
        self.write("2.1.0", commit=android, title="An app for Android 2.1.0", store="Google Play")
        notes = self.notes("2.1.0")
        self.assertTrue(notes.startswith("**Sent to Google for review on 29 December 2026. Once Google Play has this "
                                         "version, this page says since when.**"))
        self.assertIn("| Version | 2.1.0, version code 11 |", notes)
        self.write("2.1.0", commit=android, title="An app for Android 2.1.0", store="Google Play",
                   inStore="2026-12-30")
        self.assertTrue(self.notes("2.1.0").startswith("**On Google Play since 30 December 2026.**"))

    def test_shared_files_without_their_repository_are_refused(self):
        (self.app / "shared.json").write_text(json.dumps({"commit": SHARED}), encoding="utf-8")
        nameless = self.commit("1.0.2", "8")
        self.write("1.0.2", commit=nameless)
        self.refused('has no "repository" to read', release.check, self.app)

    def test_a_version_without_a_file_is_refused(self):
        self.refused("There is no releases/3.0.md", release.one, self.app, "3.0")

    # tag

    def test_tag_puts_the_tag_on_the_commit_and_does_it_once(self):
        self.assertEqual(0, self.quietly(release.tag, self.app, "1.0.1"))
        self.assertIn("It is not pushed", self.said)
        self.assertEqual(self.second, self.git("rev-parse", "v1.0.1^{commit}"))
        self.assertEqual("An app for iOS 1.0.1: the code of build 6",
                         self.git("tag", "-l", "--format=%(contents:subject)", "v1.0.1"))
        self.assertEqual(0, self.quietly(release.tag, self.app, "1.0.1"))
        self.assertIn("already on commit", self.said)

    def test_tag_refuses_a_release_that_check_would_not_pass(self):
        self.write("1.0.1", commit=self.first)
        self.refused("is version 1.0", release.tag, self.app, "1.0.1")
        self.assertEqual("", self.git("tag", "-l"))

    # publish

    def test_publish_makes_what_is_not_there_and_brings_up_to_date_what_is(self):
        self.git("tag", "v1.0", self.first)
        self.git("tag", "v1.0.1", self.second)
        self.with_gh(there=["v1.0"])
        self.assertEqual(0, self.quietly(release.publish, self.app))
        asked = self.asked()
        self.assertEqual(4, len(asked))
        self.assertEqual("release view v1.0 --json tagName", asked[0])
        self.assertTrue(asked[1].startswith("release edit v1.0 --title An app for iOS 1.0 --notes-file "))
        self.assertTrue(asked[1].endswith(" --prerelease=false --latest=true"))
        self.assertTrue(asked[3].startswith("release create v1.0.1 --verify-tag --title An app for iOS 1.0.1 "))
        self.assertTrue(asked[3].endswith(" --prerelease=true --latest=false"))
        self.assertEqual(self.notes("1.0") + self.notes("1.0.1"), (self.tools / "notes").read_text(encoding="utf-8"))
        self.assertIn("brought up to date  v1.0 ", self.said)
        self.assertIn("made  v1.0.1  An app for iOS 1.0.1  (pre-release)", self.said)

    def test_only_the_last_version_a_store_has_is_the_latest(self):
        third = self.commit("1.1", "9")
        self.write("1.0.1", commit=self.second, inStore="2026-12-30")
        self.write("1.1", commit=third, submitted="2027-01-10")
        for tag, commit in (("v1.0", self.first), ("v1.0.1", self.second), ("v1.1", third)):
            self.git("tag", tag, commit)
        self.with_gh()
        self.assertEqual(0, self.quietly(release.publish, self.app))
        made = [line for line in self.asked() if line.startswith("release create")]
        self.assertEqual([("v1.0", "--prerelease=false", "--latest=false"), ("v1.0.1", "--prerelease=false", "--latest=true"),
                          ("v1.1", "--prerelease=true", "--latest=false")],
                         [(line.split()[2], line.split()[-2], line.split()[-1]) for line in made])

    def test_publish_refuses_a_version_without_its_tag_and_asks_nothing(self):
        self.git("tag", "v1.0", self.first)
        self.with_gh()
        self.refused("the tag v1.0.1 is not on GitHub", release.publish, self.app)
        self.assertEqual([], self.asked())

    def test_publish_refuses_what_check_would_not_pass_and_asks_nothing(self):
        self.git("tag", "v1.0", self.first)
        self.git("tag", "v1.0.1", self.first)
        self.with_gh()
        self.refused("the tag v1.0.1 is on commit", release.publish, self.app)
        self.assertEqual([], self.asked())

    def test_publish_says_when_github_does_not_take_a_release(self):
        self.git("tag", "v1.0", self.first)
        self.git("tag", "v1.0.1", self.second)
        self.with_gh()
        (self.tools / "refuse").write_text("", encoding="utf-8")
        self.refused("GitHub did not take the release", release.publish, self.app)

    def test_publish_runs_on_github_only_and_a_dry_run_anywhere(self):
        self.git("tag", "v1.0", self.first)
        self.git("tag", "v1.0.1", self.second)
        self.with_gh()
        self.on_github(False)
        self.refused("publish is for GitHub's own machines", release.publish, self.app)
        self.assertEqual([], self.asked())
        self.assertEqual(0, self.quietly(release.publish, self.app, dry_run=True))

    def test_a_dry_run_asks_nothing_and_prints_the_notes(self):
        self.git("tag", "v1.0", self.first)
        self.git("tag", "v1.0.1", self.second)
        self.with_gh()
        self.assertEqual(0, self.quietly(release.publish, self.app, dry_run=True))
        self.assertEqual([], self.asked())
        self.assertIn("would make or bring up to date  v1.0.1  An app for iOS 1.0.1  (pre-release)", self.said)
        self.assertIn(self.notes("1.0.1"), self.said)


if __name__ == "__main__":
    unittest.main()
