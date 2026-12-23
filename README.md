# Open Tests Project: what the apps share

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
  templates/          the files a researcher starts a new test from
  examples/           tests and a study written by hand, all valid
  vectors/            trial data with the score each one must give
  features/           what the app does, as Gherkin scenarios
trail-making/         the trail making test
  spec.md             the test file, how a sheet is generated, what a touch means, what is saved
  definitions/        the 25-circle test and the short form
  schema/             the test file's JSON Schema
  cases/              test files an app must refuse, with the reason, and files it must accept
  vectors/            seeds with the sheet each one must give
  export/             saved sessions, and the two tables every app must write from them
  reference/          the sheet generator and the export in Python, written apart from any app
  features/           what the app does, as Gherkin scenarios
sources.json          where each file of an app that is not connected was taken from
scripts/              what an app uses to take the files, and the check described below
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

## State on 23 December 2026

The files were copied from the two iOS apps: the IAT from `iat-ios` (commit
`47e15b4`, on the `swift-rewrite` branch since the custom tests were merged
into it), trail making from `tmt-ios` (commit `625edfa`).

- **Trail making for iOS is connected:** it takes `trail-making/` and the
  script at a recorded commit. `trail-making/spec.md` and the header of the
  reference script were rewritten here so that they no longer speak of the
  Swift package's folders.
- **The IAT for iOS is not connected:** it still holds the originals of the
  files in `iat/`. Until that changes,

      python3 scripts/check_sources.py

  compares every file in `iat/` with the app's copy, looked for in the folder
  next to this one, and lists the ones that differ.

Checked: `trail-making/reference/reference_layout.py vectors` reproduces
`trail-making/vectors/layout-vectors.json` exactly from here.

    python3 scripts/check_cases.py     # needs: pip install jsonschema

checks a test's schema against its definitions and its cases: 42 cases for
trail making, 33 to refuse and 9 to accept. The Swift core of the iOS app
finds exactly the listed problems in every one of them.

    python3 scripts/check_export.py

checks that a test's reference exporter writes its example tables. For trail
making, four saved sessions give a sessions table and a targets table of 195
rows; the Swift core writes the same two files byte for byte, and the
touches scripted in its tests give exactly the four saved sessions.

## Known to be tied to one platform

Copied as they are, to be sorted out when an app is connected:

- `iat/spec.md` is the README of the Swift package `IATCore`. It describes
  the formats and the procedure, and also how to call the Swift code; the
  latter belongs in the app.
- `iat/features/TestEditor.feature` ends with a scenario that runs the
  iPhone's accessibility audit. It belongs with the iOS app's own
  accessibility scenarios.
- The scenarios that keep pictures of every screen and the accessibility
  scenarios were left in the apps.
- Some steps use iOS words ("share sheet"). They can be carried out on
  Android as they stand; the wording may still change.

## Not here yet

- For the IAT: a JSON Schema and files that must be refused, each with the
  reason. Trail making has them.
- The words an app shows for each problem in a test file. The cases fix the
  codes; each app still has its own sentences.
- For the IAT: the export, with a description of every column and saved
  sessions with the exact files they must produce. Trail making has them.
- Touches to replay: the saved sessions hold every tap and every point of a
  drawn line, so an app could be required to reach the same circles, mistakes
  and lifts from them. Nothing asks for that yet.
- What the tests have in common (participant code, saved sessions, archive,
  time stamps, the seeded generator), described apart from the Swift package
  `OpenTestsKit`.
- The apps' own texts ("Start", "Settings"). The texts a participant reads
  during a test are already in the test files.
- The IAT for iOS connected to this repository, and any Android app.

## Licence

MIT, see [`LICENSE`](LICENSE). Each test file names its own licence and its
sources.
