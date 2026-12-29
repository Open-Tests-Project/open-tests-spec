# Decision tasks: the test file, the choices, the scores, what is saved

**A draft of 25 December 2026.** A first app for iPhone and iPad follows it
and is not published. "Decision Tasks" is a working name. The section "Not
settled" at the end lists what can still change.

All three procedures have schemas (`schema/`), cases (`cases/`, `vectors/`),
saved sessions with their tables (`export/`) and references in Python
(`reference/`). Only `adjusting-amount` has a test (`definitions/`). The other
two have an example each (`examples/`), whose amounts and delays are made up:
see "Not settled".

Decision tasks ask a person to choose, many times, between two options. This
first version is about **time preferences**: a smaller amount of money sooner
against a larger one later. How fast a reward loses value as it moves away in
time is called its discount rate, `k`: the higher, the faster.

What is described here is everything that decides a result, without any
screen. An app shows the choices and passes the answers. Paths are given from
this folder, `decision-tasks/` in the shared repository.

**The rewards are hypothetical, and the participants are adults.** Nobody is
paid for a choice, no draw is made, and no app handles money. The
instructions have to say so before the first choice.

## The three procedures

| `procedure` | What changes from one choice to the next | What it gives |
|---|---|---|
| `fixed-choices` | Nothing depends on the answers: a list of choices written in the file, such as a questionnaire of 27 | A rate for each group of choices, and their geometric mean |
| `adjusting-delay` | The delay of the later amount; the two amounts stay the same. Five choices, less than a minute | One rate |
| `adjusting-amount` | The sooner amount, separately for each of several delays | The value of the later amount at each delay, the area under those values, a fitted rate, and two checks of the answers |

They are three tests. A rate from one is not a rate from another: in the
studies the short task and the long one give different averages for the same
people (Koffarnus & Bickel, 2014; Dwyer et al., 2023).

The model behind every rate is the hyperbola `V = A / (1 + k × D)` (Mazur,
1987): `V` is what an amount `A` is worth today when it comes after `D` days.
`k` is therefore per day. `1 / k`, called ED50, is the delay in days after
which the amount is worth half.

## Test file (`open-tests/decision-definition`, version 1)

| Field | Meaning |
|---|---|
| `format`, `formatVersion` | `open-tests/decision-definition`, `1` |
| `id`, `version`, `name`, `license`, `sources` | Identity, the licence of the texts and where the content comes from |
| `defaultLanguage` | Used when none of the participant's languages is available |
| `rewards` | `hypothetical`, the only value of this version. It must be there, so that a file says it and every saved session repeats it |
| `parts` | In order. Each has an `id`, a `procedure` and the fields of that procedure, below |
| `texts` | Per language, below |

**Names that look alike.** An accented letter can be stored as one character
or as a letter followed by its accent, and nobody sees the difference. The
ids of two parts, or the names of two groups, that differ only in that are
the same name (they are compared in the Unicode form NFC). In the results and
in the tables a group has its name as the file writes it first.

Every part can also have:

- `practice`: a list of choices shown first, written like those of
  `fixed-choices` but without a group. They are saved and never scored.
- `sides`: `random` (when left out), `sooner-left` or `sooner-right`: where
  the sooner option stands. The place is saved for every choice.

**Amounts** are whole numbers from 1 to 1,000,000,000, without a currency. The
currency is in the texts, and the number is the same in every language: 55
is "$55" in one and "55 €" in another. It is not converted.

**Delays** are written `{"count": 3, "unit": "weeks"}`. The unit is `hours`,
`days`, `weeks`, `months` or `years`; the count is a whole number or a whole
number and a half, from 0.5 to 1,000. To compare and to calculate, each unit is a fixed length:

| Unit | Quarters of an hour | Days |
|---|---|---|
| hour | 4 | 1/24 |
| day | 96 | 1 |
| week | 672 | 7 |
| month | 2,922 | 30.4375 |
| year | 35,064 | 365.25 |

In quarters of an hour every delay is a whole number, so two delays are
compared exactly. A month is a twelfth of a year of 365.25 days. The paper on
the 5-trial task does not say what lengths it used; with these, its table of
32 results comes out to the figures printed.

### `fixed-choices`

| Field | Meaning |
|---|---|
| `choices` | In order. Each has `sooner` and `later` (two amounts, the later one larger), `delay`, and `group`, the name of the group it is scored in |
| `order` | `fixed` (when left out) or `random` |

In a group no two choices may have the same rate (see Scoring), and there
are at least two. Rates are compared exactly: `(later − sooner) / (sooner ×
delay)`, with the delay in quarters of an hour, is brought to its lowest
terms, and two rates are the same when both numbers are. A group cannot be
named `composite`, which is the name of a score.

### `adjusting-delay`

| Field | Meaning |
|---|---|
| `laterAmount` | An even number, at least 2. The sooner amount is always half of it |
| `delays` | From the shortest to the longest, no two alike. Their number is 3, 7, 15, 31 or 63, which makes 2, 3, 4, 5 or 6 choices |

### `adjusting-amount`

| Field | Meaning |
|---|---|
| `laterAmount` | At least 2 multiplied by itself `trials` times (64 for six trials), so that no amount shown is below 1 |
| `delays` | From the shortest to the longest, no two alike, at least three |
| `order` | `random` (when left out) or `fixed`: the order in which the delays are asked |
| `trials` | Choices for each delay, from 4 to 8; 6 when left out |

The published studies ask 5 or 6 to 8 choices for each delay and do not use the same
delays. The test that comes with the apps is to have six, and the seven
delays of Dwyer and colleagues (2023): 1 day, 1 week, 1 month, 3 months, 1
year, 5 years, 25 years.

### Texts

| Field | Meaning |
|---|---|
| `about` | What the test is, for the researcher |
| `thousands` | The sign between groups of three digits: `","` gives 1,000 and `"."` gives 1.000. One character, or nothing. It is written in the file because devices do not agree on it for the same language |
| `amount` | How an amount is written: `"${amount}"`, `"{amount} €"` |
| `sooner`, `later` | The two options: `"{amount} now"`, `"{amount} in {delay}"` |
| `delays` | For each unit the file uses, `one` and `other`: `{"weeks": {"one": "1 week", "other": "{count} weeks"}}`. `one` serves a count of exactly 1. A half is written with the sign ½: "1½ weeks", and "½ days" for a half alone |
| `question` | The words above every pair, such as "Which would you prefer?" |
| `parts` | For each part a `title`, the `instructions`, shown before the choices that are scored, and `practice`, shown before the practice choices when there are some. In both, `{choices}` is replaced by the number of choices that are scored |
| `finished` | Shown at the end |

An app shows no rate, area or check to the participant.

What an app has to find wrong in a test file is in
`cases/definition-cases.json`, with a code for each problem.

## A session

### Order and sides

Everything left to chance is drawn before the first choice, from the
session's seed (a number from 0 to 4,294,967,295), so that no draw depends on
an answer. The generator is the SplitMix64 of
`trail-making/reference/reference_layout.py`, started with the seed; `unit()`
is its number from 0 up to, and not including, 1. For each part, in the
file's order:

1. When its `order` is `random`, shuffle its choices or its delays, starting
   from the file's order: for `i` from the last place down to the second
   (counting places from 0, down to 1), swap place `i` with place
   `floor(unit() × (i + 1))`.
2. When its `sides` is `random`, draw once for every choice in the order
   shown, practice first: below 0.5 the sooner option is on the left.

The number of choices never depends on the answers, so all of them can be
drawn at once. The same seed gives the same order and sides in every app.

### An answer

- The participant touches one of the two options. That is the answer: there
  is no "neither", no time limit and no way back to an earlier choice.
- **A touch counts when the finger is lifted on the option it began on.** A
  finger that slides off and is lifted anywhere else, also just beside the
  option, chooses nothing, and the participant can touch again: an answer
  cannot be taken back, so a slip must not become one. In the other tests a
  touch counts as soon as it begins, because they measure speed. Two options
  touched together are not two answers: only the first touch counts.
- An answer cannot be left out. A session that is stopped has choices
  without one: the choice that was on the screen is saved without an answer,
  and those that were never shown are not saved. One stopped on a page of
  instructions has no choice on the screen, and an answer to every choice
  shown before.
- **After an answer no pair is on the screen for 0.4 seconds**, in the
  practice too: the places of the two options stay empty, so that a second
  touch does not answer the next pair. A touch that begins in the pause chooses
  nothing, wherever it is lifted. The pause is not part of any time saved.
  There is none before a page of instructions or before the end.
- A session stopped during the pause is saved as one stopped at the choice
  that was to come next: that choice is there, without an answer.
- `responseMs` is the time from the appearance of the pair to the beginning of
  the touch that gave the answer, not to the moment the finger was lifted. It
  is to a tenth of a millisecond, rounded as in trail making. An option chosen
  without a touch, as with a screen reader, has the time at which it was
  chosen. No answer is refused for being fast; the time is saved, and a
  researcher can judge.
- When the app is out of sight during a choice, the interruption is saved
  with the choice, as in trail making. One that lasts beyond the beginning of
  the touch is saved up to that moment.

### `adjusting-delay`: which delay comes next

With `n` delays, counted from 1, the first choice is at place `(n + 1) / 2`.
After "later" the place goes up, after "sooner" it goes down: by
`(n + 1) / 4` after the first choice, then by half the step before, down to
1; the last answer moves nothing. With 31 delays: place 16, then steps of 8, 4, 2 and 1. The last choice is
always at an odd place.

### `adjusting-amount`: which amount comes next

For each delay on its own:

1. The first sooner amount is half the later one.
2. After "sooner" the amount goes down, after "later" it goes up: by a
   quarter of the later amount after the first choice, then by half the
   change before.
3. After the last choice one more change is made, by the same rule. The
   result is the **indifference point** of that delay: what the later amount
   is worth now.

For $1,000 and six choices the changes are 250, 125, 62.5, 31.25, 15.625 and
7.8125, and there are 64 possible points, from 7.8125 to 992.1875.

The amount is kept exact and **shown** as a whole number: the nearest one, and
a half goes up (62.5 is shown as 63). Both are saved. The next amount and the
indifference point come from the exact one. What is shown is never more than
half a unit away from it, which for $1,000 is 0.05%.

## Scoring

A part is scored only from its own choices, practice left out. **A missing
answer is never filled in:** the group, or the delay, that lacks one has no
result, and neither has anything calculated from it. The reason is saved as
`unanswered`.

Every number is calculated in double precision. Two apps agree when a rate
differs by less than one part in a thousand million (10⁻⁹).

### `fixed-choices`

The rate of one choice is the one at which the two options are worth the
same: `k = (later / sooner − 1) / delay in days`. It is used as calculated,
not rounded.

For each group:

1. Put its choices in order of rate, lowest first. Someone with a rate of
   their own should choose "sooner" on every choice with a lower rate, and
   "later" on the others.
2. With `m` choices there are `m + 1` places where the answers can change
   from "sooner" to "later": before the first, between two, after the last.
   For each, count the answers that agree with it.
3. The group's rate is that of the place with the most agreement: between two
   choices the geometric mean of their rates; before the first, the rate of
   the first; after the last, the rate of the last.
4. When several places agree equally, the geometric mean of their rates.
5. `consistency` is the agreement of the best place divided by `m`.
6. `laterShare` is the number of "later" answers divided by `m`. It needs no
   model.

`limit` is `lowest` when every answer in the group is "later", and `highest`
when every answer is "sooner": the person's rate is then somewhere beyond
the choices asked, and the value given is only the end of the range.

The **composite** is the geometric mean of the groups' rates, when every group
has one.

**There is no score from all the choices together.** The published tools put
choices of nearly equal rate in different orders there, and give different
rates for the same answers as soon as a few of them do not fit. Every answer
is saved, so it can still be calculated.

**Exact rates and rounded ones.** The questionnaire's paper (Kirby, Petry &
Bickel, 1999), as later papers report it, scores with nine rounded rates. The
published tools use the exact ones, as here. In 100 made-up sets of answers
the two never differed by more than 1.7% on a group, or 1.2% on the
composite.

**How this was checked.** The reference here and the R package
`beezdiscounting` 0.3.2 were given the same 100 sets of answers to the
questionnaire. That package cuts each choice's rate to nine decimals: with
the same cut, all 300 group rates and all 100 composites agree to one part in
10⁷, and without it to 1.5 parts in a million. Consistency and the share of
"later" are the same in all 300.

### `adjusting-delay`

1. After "later" on the last choice, take the last delay and the next longer
   one; after "sooner", the last delay and the next shorter one. ED50 is
   their geometric mean, in days.
2. When there is no such neighbour, ED50 is the last delay itself, and
   `limit` is `highest` (always "sooner", at the shortest delay) or `lowest`
   (always "later", at the longest).
3. `k = 1 / ED50`.

With 31 delays there are 32 results. The five answers cannot show whether a
person answered with care: any five answers give a rate. The 32 results were
compared with the table printed in the paper; no published tool that scores
the task from its answers was found to compare with.

### `adjusting-amount`

Each indifference point is divided by the later amount, which gives a value
between 0 and 1. From the values, in order of delay and not in the order
asked:

- **`area`**, the area under the curve (Myerson, Green & Warusawitharana,
  2001). Each delay is divided by the longest. The curve starts at delay 0
  with value 1, and each piece between two points has the area `(x2 − x1) ×
  (y1 + y2) / 2`. The sum goes from 0 (the future counts for nothing) to 1
  (waiting costs nothing). Some tools leave out the start at delay 0; with
  a first delay of 1 day and a last of 25 years that changes the area by
  about 0.0001 at most.
- **`k`**, the rate whose hyperbola passes closest to the values: the one
  with the smallest sum of squared differences between the values and `1 /
  (1 + k × D)`. How it is searched is part of the rule, below.
- **`rises`**: whether any value is higher than the one before it by more
  than 0.2.
- **`flat`**: whether the first value minus the last is less than 0.1.

The last two are the checks of Johnson and Bickel (2008) for answers that do
not follow the delay. An app reports them and leaves nothing out because of
them. The authors chose the two limits by looking at their own data, with
delays up to 25 years, and say that others may suit other studies.

**The search for `k`.** Some sets of answers have more than one hyperbola that is the best
in its own neighbourhood, and a search from a single start can stop at the
wrong one: it did so in 47 of 100 sets of random answers, and in none of 200
sets of plausible ones. So the whole range is looked at:

1. Each value `v` at delay `D` has a rate of its own, `(1 / v − 1) / D`. The
   best rate is never below the smallest of these or above the largest. When
   they are all equal, that is `k`.
2. Divide the range between the two into 1,000 equal steps of `ln k`, which
   makes 1,001 points with both ends, and take the point with the smallest
   sum of squares (the lowest rate, when several are equal).
3. Take the interval from the point before it to the point after it, or to
   the point itself where there is none. Halve it 100 times: in the middle,
   work out the sum over the delays of `(v − 1 / (1 + x)) × x / (1 + x)²`,
   with `x = k × D`. Below 0 the sum of squares is still falling, and the
   upper half is kept; otherwise the lower one. The middle of what is left
   is `ln k`.

**How this was checked.** `vectors/curve-vectors.json` holds 54 sets of
points. For these, and for 12 sets of answers in `cases/answer-cases.json`,
the same rate was found with 60 digits by a search over a wider range
(differences below one part in 10¹³) and by a search in R (below one in 10⁶,
the precision of that search); the area agrees with the same formula in R,
and the two checks with the R package `tempodisco` 2.1.0 in all 66.

## What is saved (`open-tests/decision-session`, version 1)

Each session is one JSON file, with the fields the other tests have for the
same things: `id`, `startedAt`, `finishedAt`, `participant`, `test` (id,
version, name, language, and the file's SHA-256 when it was loaded from
one) and `environment` (the app, its measurement version, the device, the
system, how time was measured, the size of the window and of the text).
Besides these:

- `rewards`, as in the test file;
- `timePoint`, the researcher's label for when in a study the session took
  place, when there is one, as in the IAT;
- `settings`: the `seed`, and whether the researcher set it (`seedFixed`);
- `parts`, what the test asked, so that a session can be scored without the
  test file: for each part its `id`, its `procedure` and that procedure's
  fields (`choices`; or `laterAmount` and `delays`, with `trials` for
  `adjusting-amount`), how many `practice` choices it has, its `sides` and
  its order as the test file gives them (`sides`, `orderSetting`), and the
  order drawn (`order`: the places of the choices or of the delays, from 1).
  `adjusting-delay` has no order;
- `choices`, every choice in the order shown;
- `results`, one entry for each part, in the same order.

What a result holds, besides its `part`. Where a score cannot be given, its
`reason` stands in place of the numbers:

| Procedure | Fields |
|---|---|
| `fixed-choices` | `groups`, in the order in which they first come in the list: each has its name (`group`), `k`, `ed50Days`, `limit` when there is one, `consistency` and `laterShare`. `composite`: `k` and `ed50Days` |
| `adjusting-delay` | `k`, `ed50Days`, and `limit` when there is one |
| `adjusting-amount` | `points`, the indifference points in the order of the part's delays, `null` for a delay without all its answers; `k`, `ed50Days`, `area`, `rises` and `flat` |

A choice holds:

| Field | Meaning |
|---|---|
| `part`, `practice`, `number` | The part's id; whether it is practice; its place in the session, from 1 |
| `item` | For `fixed-choices` and practice, the place of the choice in the file's list, from 1 |
| `trial` | For the two adjusting procedures, the number of the choice within its part or its delay, from 1 |
| `delayPlace` | For the two adjusting procedures, the place of the delay in the part's list, from 1 |
| `sooner`, `soonerShown` | The exact sooner amount and the one on the screen |
| `later`, `delay` | The later amount and its delay, as in the test file |
| `soonerSide` | `left` or `right` |
| `answer` | `sooner` or `later`; absent when the session was stopped before it |
| `responseMs`, `interruptions` | As above |

With the choices saved whole, every score can be calculated again, by another
rule too. `schema/decision-session.schema.json` says how a session is built.
`reference/reference_export.py` works it out again from its parts, its seed
and its answers, and stops when an amount, a side, a point or a score does
not fit. An app that reads a saved session does the same, and refuses one
that does not fit. It also refuses a session with a part that no test file can
have, such as one whose delays are not in order, or with more than 100,000
practice choices in a part. A whole number may be written `53` or `53.0`, and
a field that is not described here is passed over, wherever it stands.

`cases/session-cases.json` fixes this: 105 files made from the ten saved
sessions of `export/sessions.json`, 80 to refuse and 25 to read, with what the
tables then hold. Of the 80, 44 have every field as it should be and are
refused because the choices, the order, the sides or the scores are not those
that the parts, the seed and the answers give.

### The tables

An app exports the saved sessions as three CSV files, and every app writes the
same three, byte for byte, from the same sessions. They are written by the
rules of `trail-making/spec.md`, "How the files are written": UTF-8, line
feeds, sessions oldest first, a fixed count of decimals rounded from the
shortest text and an exact half to the even digit, `1` or `0` for a yes or no,
empty for what is not known. `export/` holds ten sessions as examples, with
their tables: a complete one with an interruption; one in Italian with a rise;
one stopped in the third delay, with two interruptions that overlap; one with
two parts, of eight and of four choices for each delay; one stopped in the
practice; one that always takes the later amount; one of each example; and
two of a test with all three procedures, one complete and one stopped on the
instructions of its last part.

Each table starts with `session_id`, `participant`, `time_point`, `test_id`,
`test_version`, `language` and `started_at`.

**sessions**: one row for each session.

| Column | What it holds | Written as |
|---|---|---|
| `finished_at`, `duration_s` | When it ended; its length in seconds | 1 decimal, half a tenth rounds up |
| `rewards` | `hypothetical` | |
| `completed` | Whether every choice has an answer | `1` or `0` |
| `choices`, `answered` | How many choices the whole session has, and how many have an answer, practice included in both | |
| `interruptions` | How many in all | |
| `seed`, `seed_fixed` | The seed; whether the researcher set it | |
| `device_model`, `system`, `system_version`, `display_hz`, `app_version`, `app_build`, `window_width`, `window_height`, `text_scale`, `test_file_sha256` | As in the other tests | As in the other tests |
| `measurement_version` | The app's measurement version (see the README, "The measurement version"); empty when the session does not have it | whole number |

**scores**: one row for each score, also when there is none and `reason` says
why.

| Column | What it holds | Written as |
|---|---|---|
| `part`, `procedure` | | as in the test file |
| `score` | The group's name or `composite` for `fixed-choices`; `rate` for `adjusting-delay`; `curve` for `adjusting-amount` | |
| `k`, `ln_k` | The rate per day, and its natural logarithm. For a very low rate the logarithm keeps more digits | 9 decimals; 6 decimals, and no sign when it rounds to zero |
| `ed50_days` | `1 / k` | 4 decimals |
| `limit` | `lowest`, `highest`, or empty | |
| `consistency`, `later_share` | For a group | 4 decimals |
| `area` | For a curve | 6 decimals |
| `rises`, `flat` | For a curve | `1` or `0` |
| `reason` | `unanswered` when there is no score | |

**choices**: one row for each choice shown, practice included.

| Column | What it holds | Written as |
|---|---|---|
| `number`, `part`, `procedure`, `practice` | As saved | |
| `item`, `group`, `delay_place`, `trial` | As saved, and the name of the choice's group; empty where they do not apply | |
| `sooner`, `sooner_shown`, `later` | The exact sooner amount, the one on the screen, the later amount | `sooner` with 4 decimals; with more than six choices for a delay the JSON file has more |
| `delay_count`, `delay_unit`, `delay_days` | The delay as in the test file, and in days | 1 decimal for the count, 4 for the days |
| `sooner_side`, `answer` | `answer` is empty when the session was stopped at this choice | |
| `response_ms` | | 1 decimal |
| `interruptions`, `interrupted_ms` | How many, and for how long in all; time that two share is counted once | 1 decimal |
| `indifference_point` | The point of the delay, at its last choice | 4 decimals |

### The export

A researcher takes the saved sessions off the device as one zip. The app
hands it to the system's share sheet, and where it goes from there (mail, a
cloud folder, a cable to a computer) is the researcher's choice. The app
sends nothing by itself.

**Which sessions.** All of them, or a selection: the sessions of some tests,
those with some time points, those started within some days. A selection has a part for each of these, and a
part that is left out limits nothing. `tests` holds ids of
tests, `timePoints` time points (the empty text stands for a session that
has none), and a session is held from the instant `from` up to, and not
including, the instant `before`. What counts is the
instant a session started, not the day written in it: the app turns the days
a researcher picks into two instants, in the time zone of the device, the
second one at the start of the day after the last day picked.
`export/selection-cases.json` has the rule and 22 selections of the saved
sessions of `export/sessions.json`, each with the sessions it holds. A
selection that holds no session gives no export.

**The zip** is named `decision-tasks-export-<stamp>.zip`. The stamp is the
minute of the export in the time of the device, as `yyyyMMdd-HHmm`. It holds
these files, in this order, and nothing else:

| File | What it is |
|---|---|
| `decision-tasks-export-<stamp>.json` | What the export is: see below |
| `decision-tasks-sessions-<stamp>.csv` | The sessions table |
| `decision-tasks-scores-<stamp>.csv` | The scores table |
| `decision-tasks-choices-<stamp>.csv` | The choices table |
| `decision-tasks-sessions-<stamp>.json` | The sessions as they were saved, as one JSON array, oldest first |

The tables are those of the sessions held, byte for byte as described
above. The bytes of the two JSON files are not fixed, only what they say.

**The first file** says what the export is, so that a part is never taken
for the whole and a file that was cut short shows:

| Member | What it is |
|---|---|
| `format`, `formatVersion` | `open-tests/decision-export`, `1` |
| `app`, `appVersion`, `appBuild` | The app that made the export, as a saved session names it |
| `exportedAt` | When, as a saved session writes a time |
| `stamp` | The stamp of the names |
| `selection` | The selection as it was given; `{}` when every session was asked for |
| `sessions` | How many sessions this export holds: the rows of the sessions table |
| `savedSessions` | How many sessions were saved on the device at that moment, whether the export holds them or not. The two are the same when nothing was left out |
| `files` | For each of the other files, in the order they have in the zip: `name`, `bytes` and `sha256` (lowercase hexadecimal) |

**What the zip must be.** Each platform writes it with tools of its own, so
this is fixed: every file is stored as it is or deflated, and nothing else;
no encryption; no zip64; the checksum and the sizes stand before each file's
bytes, not after them; a name is plain ASCII with no folder and is there
once; there is no entry for a folder, no extra field and no comment; the
time of each file is the minute of the stamp; nothing stands before the
first file or after the list of files. Which bytes a zip has beyond that is
each platform's.

`scripts/check_zip.py` works the selections out again, and reads a zip: is
it such a zip, does its first file say truthfully what it holds, are its
tables what the reference writes from the sessions in it. It reads
`export/decision-tasks-export-20270119-0905.zip`, which the Swift core made
from three of the ten saved sessions, and any zip it is given, such as one an
app has just made.

### No interpretation

**There are no norms and no interpretation.** A rate says how someone answered
these questions on this day. It is not a diagnosis, and it is not a measure
of a person's self-control.

## Not settled

- **Whether two published lists can be in a test file here:** the 27 choices
  of the questionnaire and the 31 delays of the 5-trial task. A research
  catalogue, PhenX, says of the questionnaire "This protocol is freely
  available; permission not required for use"; for the delays no such statement
  was found. Neither list is written out in this folder. The two examples
  were made up to show the format, and have not been used in a study.
- **Three papers have not been read** in the original: Kirby, Petry and Bickel
  (1999), Myerson, Green and Warusawitharana (2001), and Du, Green and Myerson
  (2002), on the adjusting amount. What is said here of the first two comes
  from papers that cite them.
- **From what consistency a group's rate is doubtful.** The papers name 70%,
  75% and 80%. For now the figure is reported without a mark.
- **All the wording** of the instructions, in English and Italian. The one in
  `definitions/` is the project's own and a first proposal: the test is at
  version 0.1.0 until it is approved.
- **The practice choices.** Two of the published procedures have some and two
  do not say. The three in `definitions/` use another amount (50) and another
  delay (2 weeks) than the test.
- **How each option is read out** by a screen reader, and whether the amounts
  need another size for large text.
- **Languages with more than two forms** for a counted word, such as Polish:
  `one` and `other` are not enough for them. "½ days" does not read well in
  English or Italian either; no test file here uses it.
- **A study file**, a test editor and shared scenarios of the screens.

## References

- Frye, C. C. J., Galizio, A., Friedel, J. E., DeHart, W. B., & Odum, A. L.
  (2016). *Journal of Visualized Experiments*, 107, e53584.
- Du, W., Green, L., & Myerson, J. (2002). Cross-cultural comparisons of
  discounting delayed and probabilistic rewards. *The Psychological Record*,
  52, 479–492. (not read)
- Dwyer, C. L., Craft, W. H., Tegge, A. N., Yeh, Y.-H., & Bickel, W. K.
  (2023). *Experimental and Clinical Psychopharmacology*, 31(4), 786–792.
  https://doi.org/10.1037/pha0000623
- Gray, J. C., Amlung, M. T., Palmer, A. A., & MacKillop, J. (2016). *Journal
  of the Experimental Analysis of Behavior*, 106, 156–163.
- Johnson, M. W., & Bickel, W. K. (2008). *Experimental and Clinical
  Psychopharmacology*, 16(3), 264–274.
- Kaplan, B. A., et al. (2016). *The Behavior Analyst*, 39, 293–304.
- Kirby, K. N., Petry, N. M., & Bickel, W. K. (1999). *Journal of Experimental
  Psychology: General*, 128, 78–87. https://doi.org/10.1037/0096-3445.128.1.78
  (abstract only)
- Koffarnus, M. N., & Bickel, W. K. (2014). *Experimental and Clinical
  Psychopharmacology*, 22(3), 222–228.
- Mazur, J. E. (1987). The hyperbola, as cited in the papers above. (not read)
- Myerson, J., Green, L., & Warusawitharana, M. (2001). *Journal of the
  Experimental Analysis of Behavior*, 76(2), 235–243.
  https://doi.org/10.1901/jeab.2001.76-235 (abstract only)
