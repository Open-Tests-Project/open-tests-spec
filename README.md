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
  vectors/            seeds with the sheet each one must give
  reference/          the sheet generator in Python, written apart from any app
  features/           what the app does, as Gherkin scenarios
sources.json          where each file was taken from
scripts/              the check described below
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

## State on 23 December 2026

The files were copied, unchanged, from the two iOS apps: the IAT from the
`custom-tests` branch of `iat-ios` (commit `47e15b4`), trail making from
`tmt-ios` (commit `625edfa`). **Neither app reads from this repository yet:**
each still holds its own copy. Until that changes,

    python3 scripts/check_sources.py

compares every file here with the copy in the app, looked for in the folder
next to this one, and lists the ones that differ.

Also checked on that day: `trail-making/reference/reference_layout.py vectors`
reproduces `trail-making/vectors/layout-vectors.json` exactly from here.

## Known to be tied to one platform

Copied as they are, to be sorted out when an app is connected:

- `iat/spec.md` and `trail-making/spec.md` are the READMEs of the Swift
  packages `IATCore` and `TMTCore`. They describe the formats and the
  procedure, and also how to call the Swift code; the latter belongs in the
  apps.
- `iat/features/TestEditor.feature` ends with a scenario that runs the
  iPhone's accessibility audit. It belongs with the iOS app's own
  accessibility scenarios.
- The scenarios that keep pictures of every screen and the accessibility
  scenarios were left in the apps.
- Some steps use iOS words ("share sheet"). They can be carried out on
  Android as they stand; the wording may still change.

## Not here yet

- A JSON Schema for each format, and files that must be refused, each with
  the reason.
- The export: a description of every column, and saved sessions with the
  exact files they must produce.
- What the tests have in common (participant code, saved sessions, archive,
  time stamps, the seeded generator), described apart from the Swift package
  `OpenTestsKit`.
- The apps' own texts ("Start", "Settings"). The texts a participant reads
  during a test are already in the test files.
- Any app connected to this repository.

## Licence

MIT, see [`LICENSE`](LICENSE). Each test file names its own licence and its
sources.
