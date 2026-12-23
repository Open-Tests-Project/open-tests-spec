# IATCore

The UI-free core of the IAT app: it reads a test from a JSON definition, plans a
session, records responses and computes the D-score. It has no dependencies
beyond Foundation and runs on iOS 17+ and macOS 14+.

```sh
swift test --package-path IATCore
```

## Using it

```swift
import IATCore

let definition = try TestDefinition.bundled("gender-career")
let language = definition.language(for: Locale.preferredLanguages)   // "it-IT" → "it"
var session = Session(definition: definition,
                      plan: SessionPlan(definition: definition, language: language))

// For each block: show session.currentBlock?.instructions, then
session.startBlock()
// For each trial: draw session.currentTrial?.stimulus, then report when it
// actually reached the screen and when the participant answered, on the same
// monotonic clock (seconds), e.g. CACurrentMediaTime() and UITouch.timestamp.
session.stimulusShown(at: frameTimestamp)
switch session.respond(.left, at: touch.timestamp) {
case .correct: break        // next trial after definition.interTrialIntervalMs
case .incorrect: break      // show the red X; the trial waits for the other side
case .ignored: break
}

// When session.isFinished:
let result = try session.score()      // valid?, D, band
let sentence = session.interpretation(for: result)
```

The session never reads a clock itself, so timing can be tested exactly and the
UI can use the most precise timestamps it has.

## Test definition format (`open-tests/iat-definition`, version 1)

One JSON file describes a complete IAT. Three are bundled, in
`Sources/IATCore/Definitions/`, each in English and Italian:

| Id | Targets | Attributes | A positive D means |
|---|---|---|---|
| `gender-career` | Male, Female | Career, Family | Male with Career |
| `gender-science` | Male, Female | Science, Liberal Arts | Male with Science |
| `flowers-insects` | Flowers, Insects | Good, Bad | a preference for Flowers |

`TestDefinition.bundledIDs` lists them and `TestDefinition.allBundled()` loads
them. To add a test, add a JSON file to that folder: `swift test` checks every
bundled file. Only add stimuli and texts with a licence that allows
redistribution, and record them in `THIRD_PARTY_NOTICES.md`.

| Field | Meaning |
|---|---|
| `id`, `version`, `name`, `license`, `sources` | Identity, licence of the content and where it comes from |
| `defaultLanguage` | Used when none of the participant's languages is available |
| `categories` | Two with `role: "target"` (or one, for a [single-target test](#single-target-tests)) and two with `role: "attribute"`, each with a `label` and `stimuli` per language. A stimulus may appear in only one category |
| `reference` | The pairing a **positive D** refers to: `target` sharing a side with `attribute` (for Gender–Career, Male with Career) |
| `counterbalancing` | `randomSides`: each session shuffles, independently, which target (`T1`) and which attribute (`A1`) start on the left. `randomPairingOrder`: the attributes keep the definition's sides and only the targets are shuffled, which draws the pairing that comes first. `fixed`: always the definition's order |
| `interTrialIntervalMs` | Pause between a correct response and the next stimulus |
| `blocks` | In order. `left`/`right` list slots (`T1`, `T2`, `A1`, `A2`); `trials` must divide evenly over the categories shown |
| `scoring` | `greenwald2003` with `pairs` of 1-based block numbers (first pairing, reversed pairing), the drop and fast limits, the allowed proportion of fast responses, `population` or `sample` standard deviation, and the band `thresholds`. Optional: `dropBelowMs` leaves the fastest trials out of the score, and `pooling: "pooled"` computes one ratio over all first blocks against all second blocks instead of the mean of one ratio per pair |
| `texts` | Per language: interface texts, an optional `about` sentence for lists of tests, one `instructions` text per block, and `2 × thresholds + 1` `interpretation` texts from strongest in the reference direction to strongest in the opposite direction |

### Single-target tests

A definition with **one** target is a Single-Target IAT (also called
Single-Category IAT): the target is sorted together with one attribute, then
with the other. It measures the associations of one category on its own, for
topics that have no natural opposite.

The second target slot is empty. Blocks are written as for a standard IAT,
with `T1` on one side and `T2` on the other; the side that gets the empty slot
shows its attribute alone. The session decides which of the two slots is the
empty one, and with it the side the target starts on.

```json
"counterbalancing": "randomPairingOrder",
"blocks": [
  { "left": ["A1"],       "right": ["A2"],       "trials": 20 },
  { "left": ["T1", "A1"], "right": ["T2", "A2"], "trials": 48,
    "proportions": { "target": 7, "pairedAttribute": 7, "otherAttribute": 10 } },
  { "left": ["T1", "A1"], "right": ["T2", "A2"], "trials": 48, "proportions": { "…": 0 } },
  { "left": ["T2", "A1"], "right": ["T1", "A2"], "trials": 48, "proportions": { "…": 0 } },
  { "left": ["T2", "A1"], "right": ["T1", "A2"], "trials": 48, "proportions": { "…": 0 } }
],
"scoring": { "method": "greenwald2003", "pairs": [[2, 4], [3, 5]], "pooling": "pooled",
             "dropAboveMs": 10000, "dropBelowMs": 400, "fastBelowMs": 150,
             "maxFastProportion": 0.1, "standardDeviation": "sample",
             "thresholds": [0.15, 0.35, 0.65] }
```

`proportions` builds the block from mini-blocks (here 24 trials: 7 of the
target, 7 of the attribute on its side, 10 of the attribute alone on the other
side), each shuffled on its own. The extra trials of the lone attribute keep
the two responses at 58% and 42%; with equal shares they would be 67% and 33%.
A block that shows the target must name both `T1` and `T2`, on different
sides, and every side needs an attribute.

`examples/coffee-single-target.json` is this procedure. It follows the
Single-Target IAT of Project Implicit's Minno scripts (`stiat6.js`), the
procedure of Bar-Anan & Nosek (2014): no response deadline, errors are
corrected, an attribute-only practice block and two blocks of 48 trials for
each pairing.

The score is D as that paper defines it: the difference between the mean
latencies of the two pairings, divided by "the standard deviation of the
participant's response latencies across both critical performance
conditions". With the example's rules that means trials between 400 and
10,000 ms, error trials with the time to the corrected response, one ratio
over all trials of each pairing, and the standard deviation with n − 1.

Where this differs from the script and from the paper:

- **The script's standard deviation.** `stiat6.js` uses the same limits and
  one ratio, but its scorer takes the deviations around a mean that also
  includes the trials of the practice block. Its divisor is therefore a
  little larger than the standard deviation of the scored trials, and the
  score it shows a little closer to zero than the one computed here. IATCore
  does not reproduce this.
- **Parcels.** The paper averaged two D scores, from trials 1 to 24 and 25 to
  48 of each block; the script and the example use one. `pooling: "perPair"`
  gives the mean of two ratios, but its parcels are whole blocks (2 with 4,
  3 with 5), not half blocks.
- **Too fast.** Here: trials under 150 ms as a share of all trials not dropped
  as too slow. In the script: trials of 150 ms or less, practice block
  included, as a share of the trials inside the limits. The paper excluded
  participants with more than 10% of trials under 300 ms.
- **Stimuli.** A category's words are drawn without repeats until all were
  shown; the script draws them at random.

This is **not** the original Single Category IAT of Karpinski & Steinman
(2006), which has a 1,500 ms response deadline, no error correction and its
own scoring. Bar-Anan & Nosek report that their modification made no
difference to the psychometric qualities in two large samples. Say which
procedure you used when you report results.

### Writing a test in an editor

`TestDraft` is a definition being written or changed by hand, for an editor
such as the one in the app. It starts blank from a template
(`TestDraft(new: .standard, language: "en")` or `.singleTarget`), as a copy of
a test, or from a test to change in place, and it keeps the definition
coherent while it is edited:

- the test's id follows its name until someone types an id, and never takes
  an id listed in `takenIDs`;
- a category's id follows its label in the default language, because the id
  is what the data files show; the reference pairing follows;
- the seven result texts are written from the category labels, and rewritten
  when a label changes, until one of them is edited by hand
  (`writeResultTexts(language:)` starts that again);
- `issues` lists what is still to put right as values an app can put into
  words in its own language, and `isReady` is true exactly when the file
  would pass the checks below;
- `fileData()` gives the file: JSON with sorted keys, so the same definition
  always has the same fingerprint.

The templates are in `Sources/IATCore/Templates`: a blank definition of each
kind with its texts in English and Italian, and the patterns of the result
texts. Their instructions were written for this project. To add a language to
the blank tests, add it to both template files.

### Checking a file someone wrote

`TestImport.read(_:)` reads a definition or a study file a researcher supplied
and reports everything wrong with it at once, in words meant for the person
who wrote the file:

```swift
do {
    let test = try TestImport.read(data, reservedIDs: Set(TestDefinition.bundledIDs))
    test.definition        // checked and ready to run
    test.study             // the study's settings, when the file was a study file
    test.sha256            // SHA-256 of the file, as `shasum -a 256` prints it
} catch let error as ImportError {
    error.messages         // ["In “texts”, “en”: “title” is missing."]
}                          // ["block 4: 42 trials can't be split evenly over 4 categories", …]
```

Beyond the table above, a definition must have:

- an `id` of 1 to 64 lowercase letters, digits or hyphens (it becomes a file
  name), and the same for category ids;
- language codes of two or three lowercase letters, a name in the default
  language, and no empty label or stimulus;
- at most 400 trials in a block and an `interTrialIntervalMs` of 0 to 5000;
- `proportions` only in single-target blocks that show the target, with a
  number of trials that fills whole mini-blocks;
- scoring pairs whose second block reverses the pairing of the first, all
  starting from the same pairing, with no block in two pairs;
- `dropAboveMs` above `fastBelowMs`, `maxFastProportion` between 0 and 1, and
  positive, ascending thresholds.

A file may be up to 1 MB. `TestDefinition.problems()` gives the same list for a
definition already in memory. `ImportedTestStore` keeps imported files in a
folder, one `<id>.json` each, exactly as they came.

Which files are refused, and for what, is fixed by 90 cases shared with the
project's other apps: `Tests/IATCoreTests/Resources/definition-cases.json`, a
copy of `iat/cases/definition-cases.json` of the
[shared repository](https://github.com/Open-Tests-Project/open-tests-spec),
which describes its format. Each case is a bundled test or an example with a
few changes, and the problems to find in it, named by a code.
`DefinitionCasesTests` builds every file, reads it with `TestImport.read` and
compares; a table in that test gives each sentence of the list above its code.
Change a case in the shared repository first, then copy the file here.

### Study file (`open-tests/iat-study`, version 1)

A test definition together with the research settings of a study:

```json
{
  "format": "open-tests/iat-study",
  "formatVersion": 1,
  "name": "Coffee and tea, pilot",
  "showScoreToParticipant": false,
  "pairingOrder": "referenceFirst",
  "definition": { "format": "open-tests/iat-definition", "…": "…" }
}
```

`name`, `showScoreToParticipant` and `pairingOrder` (`random`,
`referenceFirst`, `referenceLast`) are optional; a missing one leaves the
device's setting as it is. See `examples/` at the top of the repository.

### Pairing order

Which pairing comes first shifts the D-score a little, so studies usually
balance it across participants. `SessionPlan(definition:language:pairingOrder:)`
takes `.random` (the default: the definition's `counterbalancing` decides),
`.referenceFirst` or `.referenceLast`. Left and right stay random.

### Stimulus selection

Every category shown in a block gets the same share of its trials. Each
category's stimuli are shuffled; when the share is larger than the list, the
same shuffled list is used again from its start. Then the whole block is
shuffled. This reproduces the original app's selection: 10 trials per category
in 20-trial single blocks, 5 per category in 20-trial combined blocks, and 10
per category in 40-trial combined blocks.

### Scoring

The improved algorithm of Greenwald, Nosek & Banaji (2003), with latencies
measured to the correct response (built-in error penalty):

1. Drop trials slower than `dropAboveMs`.
2. Not valid when more than `maxFastProportion` of the remaining scored trials are faster than `fastBelowMs`.
3. For each pair: (mean of the second block − mean of the first) / standard deviation of both blocks together.
   `standardDeviation` chooses the divisor: `sample` (n − 1) or `population` (n).
4. The raw D is the mean of those ratios: positive when the first block's pairing was faster.
5. D is the raw D multiplied by the session's **orientation**: +1 when the first scored block put the reference target with the reference attribute, −1 otherwise. A positive D therefore always means the reference pairing was easier, whichever sides the session used.

The bundled tests use `sample` since their version 1.1.0. This is what the
reference implementations do: with it, `IATCore` gives the same D as the R
packages `IAT` 0.3 and `IATscores` 0.2.8 on 300 sessions (largest difference
5 × 10⁻¹¹). Version 1.0.0 of the bundled tests, like the original app, used
`population`, which gives a D about 1% larger (a factor of 1.013 for a pair of
20-trial blocks, 1.006 for a pair of 40-trial blocks). A saved session records
the rules it was scored with, so the two can always be told apart.

One difference from those packages remains, in step 2. `IATCore` counts the
fast trials over all scored trials, as the paper's wording says; the `IAT`
package and the SAS macro it follows average the four blocks' percentages.
The two can disagree for a session with close to 10% fast trials.

Two optional rules change this, and the bundled tests use neither. With
`dropBelowMs`, trials faster than it are left out after step 2. With
`pooling: "pooled"`, step 3 computes a single ratio: all the second blocks
together against all the first blocks together, over the standard deviation of
all those trials. The [single-target example](#single-target-tests) uses both.

`Tests/IATCoreTests/Resources/dscore-vectors.json` holds conformance vectors
for steps 1–4 and the interpretation bands, computed by an independent Python
implementation with the sample standard deviation (format version 2; version 1
used the population one). Other clients (Android, web) should pass the same
vectors.

## Research data (`open-tests/iat-session`, version 1)

A `SessionRecord` is one finished session as data. It carries the side
assignment, the block layout and the scoring rules, so the score can be
recomputed from the record alone.

```swift
let record = SessionRecord(session: session, participant: "P01",
                           startedAt: start, finishedAt: Date(),
                           environment: environment)   // device, OS, app, how times were taken

let archive = SessionArchive(directory: sessionsFolder)
try archive.save(record)                 // one <id>.json per session
let all = archive.loadAll()              // newest first

SessionRecord.trialsCSV(all)             // one row per trial
SessionRecord.sessionsCSV(all)           // one row per session
try SessionRecord.jsonData(for: all)     // everything, as a JSON array
SessionRecord.codebookCSV(for: all)      // what every column of the two CSV files holds
```

IATCore writes files only where the app tells it to. It never sends anything.

Pass `testFileSHA256:` to record which file the test came from. It is stored
as `test.fileSHA256` in the JSON and as the column `test_file_sha256` of the
sessions CSV. Records written before this value existed do not have it.

Pass `timePoint:` to label when in a study the session took place ("before",
"after", "2"). It is stored trimmed as `timePoint` in the JSON, left out when
empty, and written to the column `time_point` of both CSV files.

### What is recorded for each trial

| Field (CSV column) | Meaning |
|---|---|
| `block`, `trial` | 1-based block number and position in the block |
| `stimulus`, `categoryID` (`category`), `role` | The word, its category and whether that is a target or an attribute |
| `correctSide` (`correct_side`) | `left` or `right` |
| `onsetMs` (`onset_ms`) | When the stimulus appeared, in ms since the session's first stimulus |
| `firstLatencyMs` (`first_latency_ms`) | From onset to the first response, right or wrong |
| `latencyMs` (`latency_ms`) | From onset to the correct response. The D-score uses this one |
| `errors` | Wrong responses before the correct one |

The trials file repeats the session's id, participant, test, language, start
time and `reference_pairing_first` on every row, and adds each block's layout
(`block_left`, `block_right`, for example `male+career`) and `block_scored`.

The sessions file has one row per session: duration (`duration_s`, worked out
in whole milliseconds, finished minus started, with half a tenth rounded up:
265.650 s is `265.7`), which target and attribute were on the left, `valid`, `d_score` (oriented to the reference pairing),
`raw_d`, `band`, the counts of scored, fast and wrong responses, and the device
model, OS, display refresh rate and app version. In a single-target test
`left_target` is empty when the target started on the right, and
`sides.targets` in the JSON file holds an empty string for the empty slot.
The count of scored responses is the number the score was computed from, so
it leaves out trials under `dropBelowMs` when the test has that rule.

Both files are UTF-8 with a header row and a dot as decimal separator. Dates
are ISO 8601 in UTC with milliseconds. Flags are `1` or `0`.

### Quality and reliability

The sessions file ends with figures that follow from the trials (`record.quality`
in Swift; they are not stored in the JSON file):

| Column | Meaning |
|---|---|
| `error_rate` | Share of the trials of the scored blocks with at least one wrong response, 0 to 1 |
| `slow_trials` | Trials of the scored blocks over `dropAboveMs`, which the score leaves out |
| `mean_latency_ms` | Mean latency of the trials the score is computed from |
| `d_odd`, `d_even` | D from the odd-numbered trials of each scored block (the first, the third, …) and from the even-numbered ones |
| `d_pair_1`, `d_pair_2`, … | The ratio of each pair of blocks on its own, in the order of `scoring.pairs`. With per-pair scoring, `d_score` is their mean. One column for each pair of the test with the most pairs, and never fewer than two |

The half scores and the pair ratios use the same rules as the score and point
in the reference direction. They are empty when the session is not valid;
whether it is valid is decided on all its trials, not on a half.

For the split-half reliability of a sample, correlate `d_odd` with `d_even`
over the sessions and step the correlation up to the full length of the test
with the Spearman–Brown formula, 2r / (1 + r). `SplitHalfReliability(records)`
does this for sessions of one test; it needs at least three sessions with
both half scores and gives nothing when a half does not vary. The app shows
the figure from ten scored sessions of a test on. Odd and even trials are one
way to split a test; others give somewhat different figures, so say in a
report which split was used.

### Codebook

`SessionRecord.codebookCSV(for:)` gives one row for every column of the trials
file and of the sessions file: `file` (`trials` or `sessions`), `column`,
`type` (`text`, `integer`, `number`, `flag`, `timestamp`) and `description`.
The app exports it next to the data. A test checks that no column is without
an entry.

### Timing

The app, not IATCore, measures time. It describes how in
`environment.onsetClock` and `environment.responseClock`, and the display
refresh rate in `environment.displayHz`: one frame at that rate is the
resolution of the onset times. Keep those fields truthful when changing the UI.
