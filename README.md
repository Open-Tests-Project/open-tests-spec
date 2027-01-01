# Open Tests Project: what the apps share

[![Checks](https://github.com/Open-Tests-Project/open-tests-spec/actions/workflows/checks.yml/badge.svg)](https://github.com/Open-Tests-Project/open-tests-spec/actions/workflows/checks.yml)
[![Quality gate status](https://sonarcloud.io/api/project_badges/measure?project=Open-Tests-Project_open-tests-spec&metric=alert_status)](https://sonarcloud.io/summary/new_code?id=Open-Tests-Project_open-tests-spec)
[![Coverage](https://sonarcloud.io/api/project_badges/measure?project=Open-Tests-Project_open-tests-spec&metric=coverage)](https://sonarcloud.io/summary/new_code?id=Open-Tests-Project_open-tests-spec)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Everything that makes a test the same test on every platform, kept in one
place: the test files, the description of each format and procedure, the
cases every implementation has to reproduce, and the scenarios every app has
to pass. One folder per test.

An app for iOS, Android or the web is written in its own language. What it
must not have of its own is a second opinion about what the test is.

## What is where

```
iat/                  the Implicit Association Test
  spec.md             the test file, the study file, the procedure, the scoring, what is saved
  definitions/        the tests the apps ship with
  texts/              what those tests and the IAT's apps say, in Markdown; the tests' texts are written from here
  templates/          the files a researcher starts a new test from
  examples/           tests and a study written by hand, and a test with pictures, all valid
  schema/             the JSON Schemas of the test file, of the study file and of a saved session
  cases/              test and study files an app must refuse, with the reason, and files it must accept;
                      tests being written in an editor, and what each must be afterwards;
                      saved sessions an app must read or refuse;
                      participant codes with the pairing order each gives
  vectors/            trial data with the score each one must give
  export/             saved sessions, and the three tables every app must write from them;
                      selections of them, and a zip as a researcher takes it away
  reference/          the export and the pairing order from a participant code in Python, written apart from any app
  features/           what the app does, as Gherkin scenarios
trail-making/         the trail making test
  spec.md             the test file, how a sheet is generated, what a touch means, what is saved
  definitions/        the 25-circle test and the short form
  schema/             the JSON Schemas of the test file and of a saved session
  cases/              test files an app must refuse, with the reason, and files it must accept;
                      sheets with scripted touches, what each touch gives and what the sheet saves
  vectors/            seeds with the sheet each one must give
  export/             saved sessions, and the two tables every app must write from them;
                      selections of them, and a zip as a researcher takes it away
  reference/          the sheet generator, the touches and the export in Python, written apart from any app
  features/           what the app does, as Gherkin scenarios
  sounds/             the two sounds an app may play, and the script that wrote them
decision-tasks/       choices between money sooner and money later; a working name, no published app has it yet
  spec.md             a draft of the test file, the procedures, the scoring and what is saved
  definitions/        the adjusting-amount test, a first proposal (0.1.0)
  examples/           a list of fixed choices and an adjusting delay, with made-up amounts and delays
  schema/             the JSON Schemas of the test file and of a saved session
  cases/              test files an app must refuse, with the reason, and files it must accept;
                      answers, every choice they lead to and what they give;
                      saved sessions an app must read or refuse
  vectors/            sets of points with the rate, the area and the checks each must give
  export/             saved sessions, and the three tables every app must write from them;
                      selections of them, and a zip as a researcher takes it away
  reference/          the check of a test file, the choices, the scoring and the export in Python, written apart from any app
biofeedback/          reading a heart-rate sensor; a draft, nothing published follows it yet
  spec.md             how the packet of a heart-rate sensor is read, three measures of the times between beats,
                      which times are faults of the sensor, and the measures of a recording once they are left out;
                      the protocol a session is run from and the session as it is saved, both a first proposal
  definitions/        the first protocol: breathing paced at six breaths a minute
  examples/           two more protocols, written as examples
  schema/             the JSON Schemas of the protocol file and of a saved session
  sessions/           two saved sessions, both made up
  cases/              packets with what each gives, or why it is refused; runs of intervals with their measures
                      with their marks, with those far from the pace around them, and with
                      what is left out between marks that are close;
                      recordings in several runs with their measures, and with their beats against the clock;
                      protocol files and session files to refuse, with the reason, and to accept
  reference/          the reading of a packet, the measures and the marks in Python, written apart from any app,
                      the check of a protocol file, the reading of a saved session,
                      the comparison of the measures with NeuroKit2, and the trials on made-up series
speech/               how alike the repetitions of a phrase are; a draft, nothing published follows it yet
  spec.md             the spatiotemporal index of a set of repetitions, with every choice of the calculation named,
                      and the record that lies between two marks in a recording
  cases/              sets of repetitions with the index each gives, and recordings with two marks
                      and the record between them, or why each is refused; all made up
  reference/          the index and the cut in Python, written apart from any app
texts/                what every app says alike, in Markdown
design/               the colours and sizes of the apps, each named by its role, their check, and the icons
editor/               web pages that write and check a test file, one folder a test:
  iat/                the IAT's, held to the cases of iat/
r/                    the R package `opentests`, which reads what the apps export and works out the figures of a validation study
sources.json          where each file of an app that is not connected was taken from
scripts/              what an app uses to take the files, to keep its measurement version and to make its releases, and the checks described below
workflows/            what an app asks GitHub to do, the same in every app: the releases
```

## Rules

- **The copy here is the one that counts.** A change to a test file, a
  format, a vector or a shared scenario is made here first, and the apps
  follow.
- **A test file that changes gets a new `version`.** Every saved session
  names the id and the version of the test it ran, which is what lets data
  from two platforms be put together or kept apart.
- **Vectors are not edited to make an implementation pass.** A vector changes
  only when the method changes, and then every implementation changes with it.
- **Scenarios say what a person does and sees,** not which control is used.
  The code behind each step is written once per platform, in the app. A
  scenario that only one platform can run stays in that app's repository.

## The measurement version

A saved session names the version and the build of the app that ran it. An
app's version changes for many reasons that leave the measurement alone (a
translation, a new screen in the settings, a fix to the export), so from the
version a researcher cannot tell which sessions were measured in the same
way, and a study that lasts months sees several.

Each app therefore has a second number, its **measurement version**: a whole
number that starts at 1, is saved in every session as
`environment.measurementVersion`, and is exported as the column
`measurement_version` of the sessions table. An app raises it by one with a
change that touches what is measured, and with no other:

- **the timing**: which clock gives the moment something appears and the
  moment of an answer, when a stimulus or a sheet is shown, the pauses;
- **what is shown during a trial or a sheet, and where**: the sizes, places,
  fonts and colours of what the participant answers to and answers with;
- **the procedure**: the order and count of what is shown, what happens on a
  mistake, what counts as an answer;
- **how an answer is taken**: the handling of a touch, a key or a pencil.

Not with a change to a test file, which has its own `version`, nor to the
scoring, which a session carries with it and which can be worked out again
from what is saved.

The number is one app's on one platform: 2 on iOS and 2 on Android say
nothing about each other, and the session names the app and the system
beside it. It says that the app's maintainer judged two sessions to be
measured alike; it does not say that two devices measure alike.

So that the judgment is not skipped by forgetting it, each app has
`measurement.json` in its top folder: the number, the place in the code
where the same number is written, the files of the app that measure, each
with its SHA-256, and a log with one entry for each number, saying what
changed. [`scripts/measurement.py`](scripts/measurement.py), which the app
copies, does the work:

    python3 scripts/measurement.py check                    # in the app: are the measuring files the ones recorded?
    python3 scripts/measurement.py update                   # a measuring file changed, and what is measured did not
    python3 scripts/measurement.py update --raise "what changed"    # it did: the next number, with its entry in the log

The app runs `check` with its tests, and it fails when a measuring file is
not the one recorded, when one named is missing, or when the code's number
is not the file's. Whoever changed the file then decides, and the decision is
in the history of `measurement.json`. A session saved before an app had the
number does not have it, and its column is empty.

## The R package

[`r/`](r/README.md) is `opentests`, an R package for whoever analyses the
data: it reads the zip a researcher exports from an app, checks each file
against the size and the SHA-256 the app wrote down, gives the tables with
the right types, and works out what a validation study reports. It has a
kit for such a study: a preregistration to fill in, the script of its
analysis, a script for the sample size and a sheet for an ethics board.

    remotes::install_github("Open-Tests-Project/open-tests-spec", subdir = "r")

It lives here because it reads what this repository describes: a change to
the export and the change to its reader are one commit. A package must
hold its files inside its own folder, so `r/` has copies of the three
example exports and of their tables; `r/copies.json` lists them, and
[`scripts/check_r.py`](scripts/check_r.py) says whether each is still the
file it comes from (`--update` writes them again).

## The releases

Every version of an app that is sent to a store has a **release** on
GitHub, which says in plain words what the version brings and, for whoever
runs a study, what it was built from. A release is a file in the app's
folder `releases/`, named after the version (`releases/2.1.1.md`): a header
with the title, the commit the version was built from, the store, the day
it was submitted and the day from which the store has it, empty until
then; and below it, in Markdown, what the version brings, where to get it
and what was checked. The file is written once, when the version is sent,
and changed once, when the store has it.

[`scripts/release.py`](scripts/release.py), which the app copies, does the
rest:

    python3 scripts/release.py check          # in the app: do the files name commits whose code has their versions?
    python3 scripts/release.py notes 2.1.1    # the text of the release on GitHub
    python3 scripts/release.py tag 2.1.1      # the tag v2.1.1 on the release's commit, here; pushing it is a step of its own

The text on GitHub begins with where the version stands with the store and
ends with a table read from the code at the release's commit, not typed:
the build, the commit, the measurement version and the commit of this
repository the app's shared files were taken at. The app runs `check` with
its tests. [`workflows/releases.yml`](workflows/releases.yml), which the
app copies to `.github/workflows/`, asks GitHub to make the releases
whenever a release file changes on the main branch: a version the store
does not have yet is a pre-release, and when its file gets the day from
which the store has it, the same release is brought up to date. The tag
must be on GitHub before the file.

## The texts

A sentence is written once, in English and Italian, in a Markdown file a
person can read and correct. Each file says only what the one before it does
not:

| File | What it holds |
|---|---|
| `texts/common.md` | What every app says alike: Settings, Cancel, Export |
| `iat/texts/app.md` | What the IAT's apps say outside a test, on every platform |
| in the app | What only that app says, and any shared text it has to say in its own way, with the reason |
| `iat/texts/tests.md` | What the three IAT tests say alike, instructions first |
| `iat/texts/<test>.md` | What one test says of its own |

[`scripts/texts.py`](scripts/texts.py) puts them where they are used, and its
first lines describe the form of the files:

    python3 scripts/texts.py tests            # here: write the texts into iat/definitions
    python3 scripts/texts.py app              # in the app: write its file of texts
    python3 scripts/test_texts.py             # the script's own tests

With `--check` it writes nothing and says whether a file is the one its texts
give. An app cannot replace a text of a test: a participant reads the same
words on every device. The labels and the words to sort are in the test files.
The two IAT apps take their texts from here; the two trail making apps do
not yet.

## How an app takes the files

An app holds its own copy of each file it needs, because test files, vectors
and scenarios are built into it. The copies come from one commit of this
repository and are never edited in the app. `shared.json` in the app's top
folder records the commit, where each file goes and its SHA-256, and
[`scripts/shared_files.py`](scripts/shared_files.py), which the app also
copies, does the work:

    python3 scripts/shared_files.py check     # in the app: are the copies those of the recorded commit?
    python3 scripts/shared_files.py update    # in the app: take the files of this repository's latest commit

The app runs `check` with its tests. A change is made and committed here
first, then taken into each app with `update`, and the app's tests are run.

## State on 24 December 2026

The files were copied from the two iOS apps: the IAT from `iat-ios` (the scenarios as they are at commit
`1b43779` of the `swift-rewrite` branch; since 25 December 2026 at
`168b17b`, where the Italian instructions of the three tests and of the
example with pictures say "commettere" and not "commmettere", and the
tests are version 1.1.1 and the example 1.0.1; since 27 December 2026 at
`2fd5767`, where the instructions say green and black, the colours on the
screen, and "commetterete", and the tests are version 1.1.2 and the example
1.0.2; the three tests are written here since version 1.2.0 of the same day,
which went through every text), trail making from `tmt-ios`
(commit `625edfa`). The IAT's schemas, cases, saved sessions and reference
exporter were written here. So was its description, `iat/spec.md`: it began
as the README of the Swift package `IATCore` and was rewritten for every
platform, without the Swift calls and with what the saved sessions and the
tables had settled since (the rounding, the reasons for a missing score,
what a session was answered with).

- **Trail making for iOS is connected:** it takes `trail-making/` and the
  script at a recorded commit. `trail-making/spec.md` and the header of the
  reference script were rewritten here so that they no longer speak of the
  Swift package's folders.
- **The IAT for iOS is connected in part:** it takes the three tests, the
  cases of the editor, the texts and the two scripts at a recorded commit. It
  still holds the originals of the scenarios, the examples, the blank tests
  and the vectors in `iat/`. Until that changes,

      python3 scripts/check_sources.py

  compares each of those with the app's copy, looked for in the folder
  next to this one, and lists the ones that differ. The app's tests hold
  copies of the cases of test files and of the saved sessions with their
  tables, taken by hand.
- **The IAT for Android is connected** (`iat-android`, a core without
  screens): it takes the description, the
  definitions, the examples, the vectors, the cases, the saved sessions with
  their tables and the script at a recorded commit.
- **Biofeedback for the web is connected**
  ([biofeedback-web](https://github.com/Open-Tests-Project/biofeedback-web),
  pages in the browser for a heart-rate strap, public since 1 January
  2027): it takes `biofeedback/spec.md`, the files of cases of the
  rules and of the two formats, the first protocol and the script at a recorded commit, and its own tests hold its
  JavaScript to every case. Its paced-breathing page runs a session from
  the protocol file and saves it as a session file, both a first proposal.

Checked: `trail-making/reference/reference_layout.py vectors` reproduces
`trail-making/vectors/layout-vectors.json` exactly from here.

    python3 scripts/check_cases.py     # needs: pip install jsonschema

checks a test's schemas against its definitions, its examples and its cases.
Trail making has 50 cases, 39 to refuse and 11 to accept. The Kotlin core
finds exactly the listed problems in every one, in its own tests, and so
does the Swift core of the iOS app in its own (`tmt-ios` since `809bbf8`)
for the 47 that were there first; the three about a zero-width space and
a unit separator were run through it from outside the app, at `7e40ae6`.
The last five (a format that is not text, a version that is
text, a time limit of half a second and of one, a band for the trail's
length that the first sheet meets and the second does not) were written
with the Kotlin core, after faults put into it showed that no case noticed
them. The IAT
has 153, 116 to refuse and 37 to accept, for test files and study files; the
Kotlin core finds exactly the listed problems in every one, in its own
tests. The Swift core does so for the 91 that were there before pictures
(since `c41343d`; since `c3a3c81` it names each problem by its code and its
place), and for the rest when it has taken this file: 148 were run
through it from outside the app, at `3f0a30b`, and none differs; the four
added last (a category id that starts with a hyphen, and three words made
of one character that cannot be seen) at `1b43779`, the same way.

**Pictures as stimuli** came on 24 December 2026, from the iOS core
(`365e67b`): a test file of version 2 carries its pictures inside it, PNG or
JPEG in base64, and a category lists them by name beside its words. 57 of
the cases are about them, with ten new codes; the schema reads versions 1
and 2; `iat/examples/shapes-pictures.json` is a test with ten drawn shapes;
a file may now be 10 MB. Two older cases that stood for "a later version"
with version 2 now use version 3. A case can hold a picture of a megabyte
without holding its bytes: a change `toBase64` writes them from a few
bytes in hexadecimal and a count of zeros. In what is saved only one
sentence changed: the codebook's line for the stimulus, "The word that was
shown, or the name of the picture." One code no case asks for,
`unreadablePicture`: whether a device can draw a picture is for the app.

The same script checks `iat/cases/draft-cases.json`: 77 tests being written
in an editor, each with where it starts, the steps, and the id, the issues
and the file it must have afterwards; 19 names with the id each gives; 11
typed lists of words. What each case expects was taken from the Swift
editor core (`TestDraft` of `iat-ios` at `52766fc`, the five with pictures at `3f0a30b`), run from outside the
app. The 21 in which a picture is added, removed, renamed or described
were taken from the Kotlin core; the Swift core's steps for the same
(`iat-ios` `12db056`) were run from outside the app and give
the same for all 21. Three cases, two names and five typed lists are about
what a space and a line break are: the two cores drew that line in
different places (a zero-width space, the next-line character and the
separators U+001C to U+001F), the Kotlin core now follows the Swift one,
and the description of the test file says where the line is. A file in those cases is given whole in base64, or
by its first bytes and its size. The script holds the cases to their own description, has the schema
accept every whole file they expect, and works the ids and the word lists
out again from the rule in words, which agrees with the Swift core on all
of them. The Kotlin core runs these cases in its own tests and gives what
every one of them says. So does the Swift core in its own for the 48 that
were there before pictures (`iat-ios` `d8d6503`).

And `iat/cases/session-cases.json`: 58 files made from the five saved
sessions, 20 that an app must refuse and 38 that it must read; for 19 of
them what the trials give when they are scored again, and for 25 some
values the tables must hold. What each of the first 51 expects was taken
from the Swift core (`SessionRecord` and `DScore` of `iat-ios` at
`d8d6503`), run from outside the app; the seven about the size of the
window and of the text were written with the Kotlin core. The script holds
the schema to each case, never lets it accept a file an app refuses, and
works the scores, the reasons and the table values out again with the
reference in Python. Both cores run these
cases in their own tests (`iat-android` `a8ee4f3`, `iat-ios` `3f0a30b`).

Trail making also has 42 cases of touches on a sheet, 27 drawn and 15
tapped, 334 events in all: what each touch gives, whether the line then has
to go back, and what the sheet saves. The script works every one out again
with `trail-making/reference/reference_touches.py`, a second implementation
of the touch rules, in Python. The Kotlin core gives and saves exactly what
the cases say, in its own tests, and so does the Swift core, run from
outside the iOS app at `tmt-ios` `809bbf8`; the iOS app's own tests do not
read the file yet. Of 71 faults put into the touch rules of the Kotlin core,
one at a time, the cases alone notice 65; the other six change nothing that
can be seen (a guard that cannot be met, circles that would have to
overlap). Ten of those were noticed only after cases were written for them:
touches exactly on an edge, a time exactly half way between two tenths of a
millisecond, one interruption inside another, the order tools were first
used in.

Decision tasks, a draft that no published app has, has 172 cases of test files, 124 to
refuse and 48 to accept, 61 cases of answers with every choice they lead to,
and 54 sets of points. The script works everything out again with the
references in Python. The Swift core of the iOS app, which is not published
yet, gives what all of them say and writes the same three tables;
`decision-tasks/spec.md` says what the scoring was compared with. Ten saved
sessions give a sessions table, a scores table of 21 rows and a choices table
of 341; the reference works each session out again from its seed and its
answers before it writes. `decision-tasks/cases/session-cases.json` has 105
files made from the ten saved sessions, 80 to refuse and 25 to read; 44 of
those to refuse have every field as it should be and do not fit together. To
find them, 19,245 broken copies of the ten sessions were made and read by the
Swift core and by the schema with the reference. That run found three faults
in the reference, now corrected: it refused a field the format does not name
inside a choice or a result, and it did not write a time without milliseconds
or an identifier in small letters as the tables have them. The Swift core
refuses what the two refuse, and reads 139 copies more: a size or a refresh
rate that is not above zero, a window's width without its height, a file's
hash that is not one, a time with an offset or a space after it. The broken copies are not
kept here. Of 123 faults put into the check of a
file, the choices and the scoring, one at a time, the cases notice 120; the
other three change nothing that can be met (a draw of exactly a half, and two
places the adjusting delay cannot end next to). All 27 put into the export
change a table.

    python3 scripts/check_export.py

checks that a test's reference exporter writes its example tables, and that
the saved sessions are valid by the test's schema for them, when it has one
(that part needs `jsonschema` too). For trail
making, four saved sessions give a sessions table and a targets table of 195
rows; the Swift core writes the same two files byte for byte, and the
touches scripted in its tests give exactly the four saved sessions. One of
the four has a sheet 620.45 points wide, which the rounding rule below
writes as `620.4` and C would write as `620.5`.

Trail making's saved session has a schema too,
`trail-making/schema/trail-session.schema.json`, and the four saved sessions
are valid by it. It says how a session is built and which values a field can
hold; it does not check that the numbers agree with one another. To see
whether it says what the apps do, 4,857 broken copies of the four sessions
were made (every field in turn removed, emptied or given a value of another
kind or size) and read by the Kotlin core, by the Swift core at `tmt-ios`
`7bf5675` and by the schema. The two cores agree on every one. The schema
refuses everything they refuse, and 176 more that they read: a size or a
count below zero, a window's width without its height, a file's hash that is
not one. The run found one difference between the cores, a seed below zero
or above 4,294,967,295, which the Kotlin core read and now refuses as the
Swift core does. The broken copies are not kept here as cases.

For the IAT, five saved sessions (`iat/export/sessions.json`) give a trials
table of 892 rows, a sessions table and a codebook, which says what every
column holds. The five are there for different things:

1. an ordinary session of a study file on an iPhone, with a time point, a
   few wrong and hasty answers and one answer slower than ten seconds; it
   does not say what it was answered with, as sessions saved by version 2.0
   do not, and the tables say touch for it;
2. a session on Android with the reversed pairing first, a participant code
   that has a comma and quotes in it, and a length that ends on half a tenth
   of a second;
3. a session with too many hasty answers, which is not valid and has no
   score, no participant code and no known refresh rate;
4. a single-target session with the target on the right, one ratio for all
   blocks and answers under 400 ms left out, answered on an iPad with a
   hardware keyboard;
5. a session stopped before the last block, which has no score and says why.

The sessions were made by a script in the Kotlin core's tests
(`ExportExamplesTest` in `iat-android`), which gives exactly these five
again. Three implementations write the same three tables from them, byte
for byte: the Kotlin core in its own tests, the reference in Python, and
the Swift core of the iOS app in its own tests (since `52766fc`). Each also
computes the saved scores again from the trials and gets the same.

**What a session was answered with** was added to the format the same day,
here first: `environment.responseInput` in a saved session (`touch` or
`keyboard`, left out by older sessions) and the column `response_input` in
both tables, which says `touch` for a session that leaves it out. The Swift
core has it since `00eec5e`. `iat/spec.md` describes it.

**How large the window and the text were** was added on 24 December 2026,
for both tests: `windowWidth`, `windowHeight` and `textScale` in a saved
session's `environment`, all three optional, and the columns
`window_width`, `window_height` and `text_scale` in each test's sessions
table, after `app_build`. The window is in points on iOS and in dp on
Android; the text size setting is the factor the system applies to ordinary
body text. The format's version stays 1: a reader passes over a field it
does not know, and a session without the three is read as before. Three of
the IAT's five saved sessions and two of trail making's four have them.
Seven session cases say what an app makes of them (left out, null, more
decimals than the table gives, a width without its height, a size that is
text). The two Kotlin cores and the references in Python write the new
tables. The Swift core of the IAT gives what all 58 cases say and writes
the same sessions table and codebook since `iat-ios` `837844d`; the Swift
core of trail making has the fields and the columns since `tmt-ios`
`809bbf8`.

Two rules had to be found out for that. They hold for both tests, and are
written at the top of
[`iat/reference/reference_export.py`](iat/reference/reference_export.py)
and in [`trail-making/spec.md`](trail-making/spec.md):

- **How a decimal number is rounded.** From the shortest decimal text that
  reads back as the same number, to the nearest, and exactly half to the
  even digit: 864.55 is `864.6` and 498.85 is `498.8`. This is what the iOS
  core writes; it was measured on macOS 27.3.1 only, and not on older
  versions of iOS. C and Java each round some of these numbers the other
  way, so an app cannot use its language's usual formatting: of the 2676
  times in the trials table, 816 lie on half a tenth of a millisecond, C's
  `printf` would write 298 of them differently and a rule that rounds half
  up 406.
- **The length of a session** is worked out in whole milliseconds and half a
  tenth rounds up, as in trail making.

    python3 scripts/check_zip.py

checks what a researcher takes away when the sessions are exported: one zip,
of all the saved sessions or of a selection. It works out again which
sessions each selection of `export/selection-cases.json` holds (21 for the
IAT, 19 for trail making, 22 for decision tasks), and it reads the example zip of each test: is it
a zip any reader opens, does its first file say truthfully what it holds,
are its tables what the reference writes from the sessions in it. Given the
name of a zip, it reads that one instead, so an app's own export can be
held to the same. The example zips of the IAT and of trail making were made by
the Kotlin cores, which write the zip themselves, byte by byte, and the one of
decision tasks by the Swift core; Python's reader, Java's and the
`unzip` of macOS read them. Fourteen ways of spoiling one (the sizes after
the data, a folder, a comment, a count that is not true, a selection that
does not hold the sessions, a table cut short with its checksum put right)
are each noticed. The iOS apps make the zip too, with one piece of Swift that
is the same in all three.

## The checks on GitHub

`.github/workflows/checks.yml` asks GitHub to run the four scripts above at
every push to `main` and at every pull request: the cases, the saved
sessions with their tables, the selections and the zip of an export, and
the comparison with the IAT for iOS; and it asks
`trail-making/sounds/make_sounds.py --check` whether the two sounds are
still the ones that script writes. For
the last one it fetches the commit of `iat-ios` that `sources.json` records
and puts it next to this repository. `.github/workflows/design.yml` runs the
check of `design/`, which its README describes, and
`.github/workflows/editor.yml` runs the tests of `editor/iat/`, and
`.github/workflows/r.yml` runs `scripts/check_r.py`, builds the R package
and runs R's own check on it, with its tests.

The Python packages the workflows install are listed in
`.github/requirements/`, each with its version and its hash fixed, so that
what is installed changes only when those files are changed. The command
that writes them is at the top of each `.in` file.

`.github/workflows/code-scanning.yml` is a trial, begun on 30 December 2026.
It asks GitHub to read the Python, the JavaScript and the workflows for
likely faults and security weak points (GitHub's code scanning), at every
push, at every pull request and once a week. What it finds is under the
repository's "Security" tab; it stops nothing, and it says nothing on
whether a score is right.

`.github/workflows/sonarqube.yml` is a trial of the same kind, begun the
same day. It sends the code to
[SonarQube Cloud](https://sonarcloud.io/organizations/open-tests-project/projects),
which reads it for likely faults, security weak points and repeated code,
and it sends which lines the editor's tests, the Python checks and the R
package's tests reach.
`sonar-project.properties` says what is read. No token is kept among the
repository's secrets, and a pull request from a copy of the repository
under another account is not sent.

The apps send their own code in the same way. Swift says which lines its
tests reach in a form SonarQube does not read, and
[`scripts/coverage_for_sonarqube.py`](scripts/coverage_for_sonarqube.py)
writes it as the one it does:

    swift test --package-path TMTCore --enable-code-coverage
    python3 open-tests-spec/scripts/coverage_for_sonarqube.py "$(swift test --package-path TMTCore --show-codecov-path)" > coverage/swift.xml
    python3 scripts/test_coverage_for_sonarqube.py        # here: the script's own tests

An iOS app keeps no copy of it: the script is no part of the app. The app's
SonarQube workflow fetches this repository at a commit it names and runs the
script from there. `scripts/test-data/swift-coverage.json` holds one Swift
file with the lines LLVM's own report gave for it, and the tests hold the
script to them.

## Known to be tied to one platform

Copied as they are, to be sorted out when an app is connected:

- `iat/features/TestEditor.feature` ends with a scenario that runs the
  iPhone's accessibility audit. It belongs with the iOS app's own
  accessibility scenarios.
- The scenarios that keep pictures of every screen and the accessibility
  scenarios were left in the apps.
- Some steps use iOS words ("share sheet"). They can be carried out on
  Android as they stand; the wording may still change.

## Not here yet

- Names in other scripts than the Latin one: the iOS app turns them into
  Latin letters with the system's rules, which another platform does not
  have as they are; on Android such a name gives `new-test`.
- A case for a test of version 2 whose lists of pictures are all empty,
  saved by the editor. Both editors write it as version 1 without the lists
  (the Swift one since `iat-ios` `f6d515e`); no case holds them to it.
- How large an app shows a picture. The description says in a frame of one
  size, whole, with its proportions; the size is each app's.
- A time saved with more than milliseconds that lies exactly halfway
  between two of them: the Swift core and the Kotlin core round it to
  different milliseconds. No app writes such a time.
- The words an app shows for each problem in a test file. The cases fix the
  codes; each app still has its own sentences.
- Touches to replay: the saved sessions hold every tap and every point of a
  drawn line, so an app could be required to reach the same circles, mistakes
  and lifts from them. Nothing asks for that yet.
- What the tests have in common (participant code, saved sessions, archive,
  time stamps, the seeded generator), described apart from the Swift package
  `OpenTestsKit`.
- The texts of the trail making apps, and those of the IAT's editor for iOS,
  which are still in the apps. The words of the blank tests in
  `iat/templates` are not written from `iat/texts` either.
- The IAT for iOS connected to this repository for every file it shares.

## Licence

MIT, see [`LICENSE`](LICENSE). Each test file names its own licence and its
sources. The two sounds in `trail-making/sounds` are the project's own:
each is one sine tone written by the script beside it, not a recording and
not taken from anywhere.
