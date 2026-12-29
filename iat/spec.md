# The IAT: the test file, the session, the score, what is saved

The Implicit Association Test without any screen: what a test file holds, how
a session is laid out, what a response means, how the score is worked out, and
what is saved. An app shows the words and the pictures and passes the responses; everything
that decides a result is described here, and every app has to do the same.

Paths are given from this folder, `iat/` in the shared repository. The app for
iOS has all of this in Swift, in its package `IATCore`; the app for Android
has it in Kotlin, in its module `iatcore`.

## Test file (`open-tests/iat-definition`, versions 1 and 2)

One JSON file describes a complete test. Three come with every app, in English
and Italian, in `definitions/`:

| Id | Targets | Attributes | A positive D means |
|---|---|---|---|
| `gender-career` | Male, Female | Career, Family | Male with Career |
| `gender-science` | Male, Female | Science, Liberal Arts | Male with Science |
| `flowers-insects` | Flowers, Insects | Good, Bad | a preference for Flowers |

Only stimuli and texts with a licence that allows them to be passed on may go
into a test that comes with an app.

| Field | Meaning |
|---|---|
| `id`, `version`, `name`, `license`, `sources` | Identity, the licence of the content and where it comes from |
| `defaultLanguage` | Used when none of the participant's languages is available |
| `categories` | Two with `role: "target"` (or one, for a [single-target test](#single-target-tests)) and two with `role: "attribute"`, each with an `id`, and a `label` and `stimuli` for each language: the words to sort. A word may appear in only one category. A category may also list [pictures](#pictures) |
| `reference` | The pairing a **positive D** refers to: `target` sharing a side with `attribute` (for Gender–Career, Male with Career) |
| `counterbalancing` | `randomSides`: each session shuffles, independently, which target (`T1`) and which attribute (`A1`) start on the left. `randomPairingOrder`: the attributes keep the file's sides and only the targets are shuffled, which draws the pairing that comes first. `fixed`: always the file's order |
| `interTrialIntervalMs` | Pause between a correct response and the next stimulus |
| `blocks` | In order. `left` and `right` list slots (`T1`, `T2`, `A1`, `A2`); `trials` must divide evenly over the categories shown |
| `scoring` | `greenwald2003` with `pairs` of block numbers counted from 1 (first pairing, reversed pairing), the limits `dropAboveMs` and `fastBelowMs`, the allowed share of fast responses `maxFastProportion`, `standardDeviation` (`population` or `sample`), and the band `thresholds`. Optional: `dropBelowMs` leaves the fastest trials out of the score, and `pooling: "pooled"` works out one ratio over all first blocks against all second blocks instead of the mean of one ratio for each pair |
| `texts` | For each language: the texts the screens show (`title`, `testType`, `enterParticipantName`, `participantName`, `unknownParticipant`, `start`, `continue`, `left`, `right`, `or`, `yourScore`, `whichSuggests`, `notValid`, `moreInfo`), an optional `about` sentence for lists of tests, one `instructions` text for each block, and `2 × thresholds + 1` `interpretation` texts, from the strongest in the reference direction to the strongest in the opposite direction |

The format is also written as a schema, `schema/iat-definition.schema.json`.
The schema checks the shape of a file; the rules further down that tie one
part of a file to another are beyond it.

A file with [pictures](#pictures) is version 2 of the format. Every other
file is version 1, so that an app that knows only version 1 still reads it.

### Pictures

A stimulus can be a picture. The pictures travel inside the test file, so
one file is still one complete test:

```json
"formatVersion": 2,
"categories": [
  { "id": "round", "role": "target", "label": { "en": "Round" },
    "stimuli": { "en": [] }, "pictures": ["circle", "ring"] }
],
"pictures": {
  "circle": { "type": "image/png", "data": "iVBORw0KGgo…",
              "description": { "en": "A circle" } }
}
```

- **`pictures` at the top** holds each picture under its name: its `type`,
  `image/png` or `image/jpeg`; the picture's file as `data`, in base64; and,
  if wished, a `description` by language, for screen readers and for lists.
  A description need not be in every language of the test, nor only in
  those.
- **A category lists its pictures by name**, in `pictures`. They are the same
  in every language. `stimuli` stays the words by language and may be an
  empty list: in a language a category shows its words of that language,
  then its pictures, as one list. It needs at least one of either.
- **A name** is 1 to 64 lowercase letters, digits or hyphens, starting with
  a letter or digit. It is what a saved session and the tables give as the
  stimulus of a picture trial, so it may not also be one of the test's
  words, letter for letter, in any category or language.
- **The data** is base64 as RFC 4648 writes it, and the rule is on the text,
  so that every platform refuses the same files: only the 64 characters
  `A`–`Z`, `a`–`z`, `0`–`9`, `+` and `/`, in groups of four, the last group
  padded with `=`, with no line break or space. Decoded, a picture may be up
  to 1 MB (1,048,576 bytes), and its first bytes must be those of its type:
  `89 50 4E 47 0D 0A 1A 0A` for PNG, `FF D8 FF` for JPEG.
- **Every picture is listed by exactly one category, once.** A category may
  not list a picture the file does not hold, and the file may not hold a
  picture no category lists.
- **Versions.** A file of version 1 has no `pictures`, at the top or in a
  category, not even empty. A file of version 2 need not have any; but an
  app writes version 1 for a test without pictures.

These rules are on the bytes. Whether a picture can be drawn takes the
device, and the app sees to it:

- when a file is imported, the app tries to decode every picture, and a
  picture it cannot draw refuses the file, as any other problem does
  (`unreadablePicture`);
- the pictures of a session are decoded before its first block, never during
  a trial: the onset of a trial must not include decoding;
- a picture is decoded to no more than the size it is shown at;
- every picture is shown whole, with its proportions, in a frame of the same
  size, where a word would be.

A picture is best at least 720 pixels on its longer side: a smaller one is
enlarged on the screen and looks soft. This is advice and not a rule; no
file is refused for the size of its pictures in pixels.

`examples/shapes-pictures.json` is a test with pictures: round and angular
shapes sorted with good and bad words. Its ten shapes, each 720 pixels
square, are drawn by a script of the iOS app
(`scripts/draw-shapes-example.py` there), so nobody else has rights in
them.

### Single-target tests

A file with **one** target is a Single-Target IAT (also called
Single-Category IAT): the target is sorted together with one attribute, then
with the other. It measures the associations of one category on its own, for
topics that have no natural opposite.

The second target slot is empty. Blocks are written as for a standard test,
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
  score it shows a little closer to zero than the one worked out here. The
  score described here does not reproduce this.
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

### What a file must also hold

An app reads a file a researcher supplied and reports everything wrong with
it at once, not only the first thing. Beyond the table above, a test must
have:

- an `id` of 1 to 64 lowercase letters, digits or hyphens (it becomes a file
  name), and the same for category ids;
- language codes of two or three lowercase letters, a name in the default
  language, and no empty label or word; in every language, each category
  has a word or a picture;
- at most 400 trials in a block and an `interTrialIntervalMs` of 0 to 5000;
- `proportions` only in single-target blocks that show the target, with a
  number of trials that fills whole mini-blocks;
- scoring pairs whose second block reverses the pairing of the first, all
  starting from the same pairing, with no block in two pairs;
- `dropAboveMs` above `fastBelowMs`, `maxFastProportion` between 0 and 1, and
  positive, ascending thresholds.

A file may be up to 10 MB (10,485,760 bytes), a study file too; a larger one is refused
as `tooLarge` before it is read. A file may not take the id of a
test that comes with the app.

A name, a label, a word, a version or a button's text is empty when it holds
nothing but spaces and line breaks. A space is a tab, a space of any width
(the characters Unicode calls space separators, the no-break space among
them) or a zero-width space (U+200B). A line break is one of U+000A to
U+000D, the next-line character (U+0085), the line separator (U+2028) or the
paragraph separator (U+2029). Nothing else is a space. A programming
language's own idea of "blank" is rarely this one: the cases hold a word
that is a zero-width space, one that is a next-line character, and one that
is a unit separator (U+001F), which is a word. A number written with a fraction where a whole
number belongs (`20.5` trials) is refused, not rounded.

Which files are refused, and for what, is fixed by the cases in
`cases/definition-cases.json`: 153 files, 116 to refuse and 37 to accept. Each
case is one of the tests or examples of this folder with a few changes, or a
text that is not a test at all, and the problems an app must find in it. A
problem is named by a code (`unevenTrials`, `sharedStimulus`, …) and by where
it is: a block counted from 1, a category, a language, a word, a picture. The file lists
every code with its meaning. The codes and the places are the same in every
app; the sentence an app shows for a problem is its own.

### Study file (`open-tests/iat-study`, version 1)

A test together with the research settings of a study:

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
`referenceFirst`, `referenceLast`, `byParticipant`) are optional; a missing one leaves the
device's setting as it is. An app from before `byParticipant` refuses a
study file that asks for it, as it refuses any order it does not know. The test inside may be of version 1 or 2.
`examples/coffee-tea-study.json` is one; the schema is
`schema/iat-study.schema.json`.

### Writing a test in an editor

`templates/` holds a blank test of each kind, standard and single-target,
with its texts in English and Italian and the patterns the result texts are
written from. Their instructions were written for this project. An app that
lets a researcher write a test starts from these, from a copy of a test, or
from a test that exists, to change it in place.

How an editor looks is the app's own. What it makes of what the researcher
does is the same in every app, so that the same work gives the same file:

- **The test's id follows its name** in the default language, until someone
  types an id. The id made from a name is its lowercase letters without
  their accents, its digits, and one hyphen for whatever lies between them:
  "Tè e caffè" gives `te-e-caffe`. Nothing is added once it has 56
  characters. It never ends in a hyphen, because a hyphen comes together
  with the letter or digit after it; so an id that had 55 characters gets
  57. A name that gives
  nothing is `new-test`. An id another test has gets `-2`, `-3` and so on. A
  test that exists keeps its id.
- **A category's id follows its label** in the default language, because the
  id is what the data files show, and the reference pairing follows with it.
  A label that gives nothing is `target-1` or `attribute-2`, by the
  category's role and its place among those of its role.
- **The result texts are written from the labels**, with the patterns of the
  blank tests, and written again when a label or the reference changes,
  until one of them is edited by hand. They can be asked for again. In a
  copy and in a test that exists they are left as they are until asked for.
  There are patterns for English and Italian.
- **A language is added** with names, labels and words copied from the
  default language, to be translated. The other texts are those of the
  blank test when the test started blank and the templates have the
  language; otherwise they are copies too. The only language cannot be
  removed; when the default language goes, the first of the others, in the
  order of their codes, takes its place.
- **A copy** has the app's word for a copy after every name, version 1.0.0,
  and one more source that names the test it was made from.
- **What is still to put right** is listed by code and place, as the
  problems of a test file are: a missing name, an id that cannot be one or
  that another test has, a missing version, a category without a label or
  with neither words nor pictures, a word listed twice or in two
  categories, a start or continue button without words, a picture whose
  name is also a word. A test can be saved when nothing is
  listed and its file passes every check above.
- **The file** has names, labels, words, the version and the licence
  without the spaces around them, and no description when it is empty.
- **Pictures are kept.** A test with pictures keeps them through every
  step, and its file is of version 2; a test without is saved as version 1,
  also when its last picture has just been removed.
- **A picture is added** to a category from a file, at the end of the
  category's pictures. Its name is made from a text, such as the name of
  the file, as an id is made from a name; it is `picture` when the text
  gives none, and gets `-2`, `-3` and so on while a picture or a word of
  the test, in any language, has that name. The type is read from the
  first bytes of the file. A file is not added when it does not begin as a
  PNG or a JPEG or is empty (`notAPicture`), when it is larger than
  1,048,576 bytes (`pictureTooLarge`), or when the files of the test's
  pictures would be more than 6,291,456 bytes with it (`tooManyPictures`):
  6 MB of files are 8 MB in base64, which leaves room for the rest of a
  file that may be 10 MB. Making a picked photo fit these limits is the
  app's: its size, its direction, what a camera wrote into it.
- **A picture is removed** from the test and from the category that lists
  it. A category left with neither pictures nor words is to put right.
- **A picture is renamed** with the name made from a text. It keeps its
  place in the list and its description. It is not renamed when the text
  gives no name, or when another picture or a word of the test has the
  name.
- **A picture is described** in each language of the test, for screen
  readers and lists. A blank description is left out, and the file has
  descriptions without the spaces around them. A language that is removed
  takes its descriptions with it; a language that is added has none.
- **A word that is a picture's name** is listed among what is still to put
  right (`pictureNamedAsWord`), after everything else. It can only come
  about when the word is typed after the picture was named.

`cases/draft-cases.json` fixes all of this: 77 tests being written, each
with where it starts, what is done to it, and what its id, its issues and
its file must be afterwards; and a table of names with the id each gives.
Not fixed: a name in another script than the Latin one, which the iOS app
turns into Latin letters with the system's own rules. The scenarios in
`features/TestEditor.feature` describe the screens of the iOS app.

## A session

### Language

The session runs in the first of the participant's languages the file has
texts for. Only the language itself is compared: `it-IT` is `it`. With none of
them, it runs in `defaultLanguage`.

### Sides and pairing order

A session first decides which category is in which slot: the targets in `T1`
and `T2`, the attributes in `A1` and `A2`. The file's `counterbalancing` says
what is left to chance (see the table above). In a single-target test the
empty slot is drawn like a target.

Which pairing comes first shifts the D score a little, so studies usually
balance it across participants. A session can therefore be asked for
`referenceFirst` or `referenceLast`, in place of `random`, where the file's
`counterbalancing` decides. The order is met by swapping two categories and
leaving the rest to chance: the two targets when the file says
`randomPairingOrder`, the two attributes otherwise.

A researcher who balances the order by hand has to remember, for each
participant, which one comes next, and a participant tested twice should
have the same order both times. With `byParticipant` the app takes the
order from the participant code, so neither has to be remembered:

- the code is taken as it is saved, without the spaces and line breaks
  around it (those of "Test file", and no others: a zero-width space goes, a
  unit separator stays), in Unicode's normalization form C; small and
  capital letters are different;
- a code whose last character (its last Unicode code point) is one of the
  digits `0` to `9` has the reference pairing first when that digit is odd,
  and last when it is even: codes numbered one
  after the other (`P01`, `P02`, …) take turns, and a sample numbered that
  way is balanced to within one participant;
- any other code is decided by the SHA-256 of its UTF-8 bytes: the reference
  pairing is first when the first byte of the hash is even. That is a coin
  the code tosses, the same every time; over a sample it comes close to
  half and half and promises no more;
- with an empty code there is nothing to go by, and the order is drawn as
  with `random`.

The same code gives the same order in every test and on every device, so
the order of a session can be worked out again from its participant code.
What was shown is saved as always, in `referencePairingFirst`.
`cases/pairing-order-cases.json` has 27 codes with their order, and
`reference/reference_pairing.py` works them out in Python, apart from any
app.

The pairing that comes first is the **reference pairing** when the first
scored block (the first block of the first scoring pair) has the reference
target on the same side as the reference attribute.

### Which words a block shows

Every category shown in a block gets the same share of its trials. A
category's stimuli are its words in the session's language and then its
pictures, as one list. Each category's stimuli are shuffled; when the share is larger than the list, the
same shuffled list is used again from its start. Then the whole block is
shuffled. For the tests that come with the apps this gives 10 trials for each
category in the 20-trial single blocks, 5 in the 20-trial combined blocks and
10 in the 40-trial combined blocks.

A block with `proportions` is built from mini-blocks instead. Each mini-block
takes the given number of trials of the target, of the attribute on its side
and of the attribute on the other side, and is shuffled on its own. A
category's shuffled list runs on from one mini-block to the next.

The rule is shared; the draws are not. Two apps given the same seed do not
show the same words in the same order, because each draws its random numbers
in its own way.

### What a response means

The app measures time, and it reports two moments for each trial, both on one
clock that never goes back: when the word actually appeared on the screen,
and when the participant answered.

- A response before the word has appeared is ignored.
- A response on the wrong side counts as an error. The app shows the error
  mark and the trial waits for the other side.
- A response on the right side ends the trial. The next word comes after
  `interTrialIntervalMs`; after the last trial of a block come the
  instructions of the next block, and after the last block the session is
  finished.

For each trial this gives:

| Value | Meaning |
|---|---|
| `onsetMs` | When the word appeared, in milliseconds since the first word of the session |
| `firstLatencyMs` | From the word's appearance to the first response, right or wrong |
| `latencyMs` | From the word's appearance to the correct response. It includes the time taken to correct an error, and it is the latency the score uses |
| `errors` | Wrong responses before the correct one |

A response stamped before its word's appearance counts as 0 ms, never as a
negative time.

## Scoring

The improved algorithm of Greenwald, Nosek & Banaji (2003), with latencies
measured to the correct response (the error penalty is built in). It uses
the trials of the blocks the scoring pairs name.

1. Leave out the trials slower than `dropAboveMs`.
2. Count the trials left, and those among them faster than `fastBelowMs`. The
   session is **not valid** when the fast ones are more than
   `maxFastProportion` of the count, in whole trials rounded down: with 120
   trials and 0.1, up to 12 fast trials are allowed. A session that is not
   valid has no D.
3. With `dropBelowMs`, leave out the trials faster than it. The tests that
   come with the apps do not have this rule.
4. For each pair: (mean of the second block − mean of the first) / standard
   deviation of both blocks together. `standardDeviation` chooses the
   divisor: `sample` (n − 1) or `population` (n).
5. The raw D is the mean of those ratios: positive when the first block's
   pairing was faster. With `pooling: "pooled"` it is a single ratio instead:
   all the second blocks together against all the first blocks together, over
   the standard deviation of all those trials.
6. D is the raw D multiplied by the session's **orientation**: +1 when the
   reference pairing came first, −1 otherwise. A positive D therefore always
   means the reference pairing was easier, whichever sides the session used.

A mean adds its values in the order of the trials, so that every app gets the
same last digit.

The **band** of a D is its place among the `interpretation` texts, counted
from 0. With the thresholds 0.15, 0.35 and 0.65: D of 0.65 or more is band 0,
0.35 or more is 1, 0.15 or more is 2, −0.15 or more is 3 (little or none),
−0.35 or more is 4, −0.65 or more is 5, and anything below is 6. A D exactly
on a threshold belongs to the stronger band on the positive side and to the
weaker one on the negative side.

Two things leave a session without any score, valid or not:

- a scored block has no trials at all, because the session was stopped
  before it. The reason is saved as `missingBlock(7)`, with the lowest such
  block;
- the trials of a ratio do not differ, or there are fewer than two of them,
  so there is nothing to divide by. The reason is saved as
  `noVariance(blocks: [3, 6])`, with the blocks of that ratio: of the first
  pair that gives none, in the order of the rules, or of every pair when one
  ratio is worked out for all.

The tests that come with the apps use `sample` since their version 1.1.0.
This is what the reference implementations do: with it, the iOS core gives
the same D as the R packages `IAT` 0.3 and `IATscores` 0.2.8 on 300 sessions
(largest difference 5 × 10⁻¹¹), and the Android core gives the same D as
the iOS core on those sessions (largest difference 5 × 10⁻¹¹ again).
Version 1.0.0 of those tests, like the first apps, used `population`, which
gives a D about 1% larger (a factor of 1.013 for a pair of 20-trial blocks,
1.006 for a pair of 40-trial blocks). A saved session holds the rules it was
scored with, so the two can always be told apart.

One difference from those packages remains, in step 2. Here the fast trials
are counted over all scored trials, as the paper's wording says; the `IAT`
package and the SAS macro it follows average the four blocks' percentages.
The two can disagree for a session with close to 10% fast trials.

`vectors/dscore-vectors.json` holds sessions with the score each must get,
for steps 1 to 5 and the bands, worked out by an independent Python
implementation with the sample standard deviation (format version 2; version
1 used the population one). Every app has to pass them.

## What is saved (`open-tests/iat-session`, version 1)

One session is one JSON object. It holds the sides, the layout of the blocks
and the scoring rules, so the score can be worked out again from the saved
session alone. An app writes its files only where it is told to; saving a
session sends nothing anywhere.

| Field | Meaning |
|---|---|
| `format`, `formatVersion` | `open-tests/iat-session`, 1 |
| `id` | A UUID, in capitals |
| `participant` | The code the researcher typed. May be empty |
| `timePoint` | The researcher's label for when in a study the session took place ("before", "after", "2"). Saved without spaces around it, and left out when empty |
| `startedAt`, `finishedAt` | ISO 8601 in UTC with milliseconds: `2027-01-15T08:00:00.000Z` |
| `test` | `id`, `version`, `name`, `language` and `reference` of the test. `fileSHA256` is the SHA-256 of the file the test was read from, in lowercase hexadecimal, as `shasum -a 256` prints it; left out for the tests that come with the app |
| `sides` | `targets` and `attributes`: the category ids in the slots `T1`, `T2` and `A1`, `A2`. In a single-target test the empty slot is an empty text |
| `referencePairingFirst` | Whether the reference pairing came first |
| `blocks` | For each block: `number` from 1, the category ids on the `left` and on the `right`, the count of `trials`, and `isScored` |
| `trials` | The trials answered, in order: `block`, `trial` (its place in the block, from 1), `stimulus` (the word, or the name of the picture), `categoryID`, `role`, `correctSide`, and the four values of [What a response means](#what-a-response-means) |
| `scoring` | The scoring rules of the test, as in its file |
| `score` | `isValid`; `trialCount`, the trials the score is worked out from (so without those under `dropBelowMs`; for a session that is not valid, the count of step 2); `fastCount`; and for a valid session `rawD`, `d` and `band`. Left out when no score could be worked out |
| `scoreError` | Then, the reason, as written under Scoring |
| `environment` | `app`, `appVersion`, `appBuild`, `deviceModel`, `system`, `systemVersion`; `displayHz`, the highest refresh rate of the display, when known; `onsetClock` and `responseClock`, in words, how the two moments were taken; `responseInput`, `windowWidth`, `windowHeight` and `textScale`, see below; `measurementVersion`, the app's measurement version, a whole number from 1 (see the README, "The measurement version"), left out by a session saved before the apps wrote it |

A session stopped before its end is saved with the trials it has.

`responseInput` says what the participant answered with: `touch`, the two
buttons on the screen, or `keyboard`, two keys of a hardware keyboard. A
session saved before there was a choice does not have it, and was answered by
touch. An app that reads such a session and writes it again leaves the field
out; it does not add it.

`windowWidth` and `windowHeight` are the size of the app's window when the
session started, in points on iOS and in dp on Android: a size of the
layout, not millimetres, and not always the whole screen. An app writes both
or neither. `textScale` is the system's text size setting at that moment, as
the factor it applies to ordinary body text: 1 when the setting was not
touched, written to two decimals. A system may scale larger text by less, so
it does not say how much larger the stimulus was; it says whether the
participant had changed the setting, and how far. A session saved before the
apps wrote these three does not have them.

The schema is `schema/iat-session.schema.json`. An app's own JSON file need
not match another app's byte for byte: the fields may come in another order
and a number may be written in another way. Read back, the values are the
same.

### Reading a saved session

An app reads a session as it was saved:

- **Another format or another version.** A file that says it is of another
  `format`, or of a `formatVersion` other than 1, is not read, and the app
  says which format and which version the file names. It is left where it
  is: it may be a session of a later version of the app.
- **What cannot be read.** A file that is not JSON, that lacks a field of
  the table above not marked as left out, or that holds a value of another
  kind (a role that is neither `target` nor `attribute`, a time that is not
  a time, a count that is not whole) is not read either.
- **What is read all the same.** A field this version does not know is
  passed over. An `id` in small letters is the same id. A time without
  milliseconds, or with more of them, is that moment to the millisecond. A
  time with an offset from UTC is the same moment; no app writes one, and
  the schema does not accept it. A whole number written as `3.0` is 3. A
  window's width without its height is read as it is; no app writes one,
  and the schema does not accept it.
- **The score is not worked out again.** `score` and `scoreError` are taken
  as they are, also when the trials would give something else. The tables
  show the saved values.

`cases/session-cases.json` fixes this: 58 files made from the five saved
sessions, each with what an app makes of it; for 19 of them, what the trials
give when they are scored again; for 25, values the tables must hold.

### The three tables

An app exports the sessions it has saved as two tables and a codebook.
`export/sessions.json` holds five saved sessions, and `export/trials.csv`,
`export/sessions.csv` and `export/codebook.csv` are what every app must write
from them, byte for byte.

How the files are written:

- UTF-8 without a byte-order mark; a header row; each row ends with a line
  feed, the last one too. A field that holds a comma, a quote or a line break
  is put in quotes, with the quotes inside it doubled (RFC 4180).
- Sessions oldest first, by `startedAt`, whatever order they were saved in.
- A number has a fixed count of decimals and a dot. It is rounded from the
  shortest decimal text that reads back as the same number, to the nearest,
  and when it lies exactly between two, to the even digit: a latency of
  864.55 ms is `864.6`, one of 498.85 is `498.8`. This is what the iOS app
  writes. C's `printf` and Java's `String.format` each round some numbers
  that end in a 5 the other way, so an app on another platform needs its own
  rounding. A negative number that rounds to zero keeps its sign.
- `duration_s` has its own rule: it is worked out in whole milliseconds,
  finished minus started, and half a tenth rounds up: 239.650 s is `239.7`.
- A yes or no is `1` or `0`. What is not known or does not apply is empty.
- Times of day as in the JSON file, always with milliseconds.

**trials**: one row for each trial.

| Columns | What they hold |
|---|---|
| `session_id`, `participant`, `test_id`, `test_version`, `language`, `started_at`, `reference_pairing_first` | The session, repeated on every row |
| `block`, `block_scored`, `block_left`, `block_right` | The block and its layout; the category ids of a side are joined by `+` (`male+career`) |
| `trial`, `stimulus`, `category`, `role`, `correct_side` | The trial; the stimulus is the word, or the name of the picture |
| `onset_ms`, `first_latency_ms`, `latency_ms` | One decimal |
| `errors` | Wrong responses before the correct one |
| `time_point`, `response_input` | Of the session. `response_input` is `touch` for a session without the field |

**sessions**: one row for each session.

| Columns | What they hold |
|---|---|
| `session_id`, `participant`, `test_id`, `test_version`, `language`, `started_at`, `finished_at`, `duration_s` | The session; the duration with one decimal |
| `reference_pairing_first`, `left_target`, `left_attribute` | The categories that started on the left. `left_target` is empty in a single-target test whose target started on the right |
| `valid`, `d_score`, `raw_d`, `band` | The score; D and raw D with six decimals. `valid` is empty when no score could be worked out, and the others are empty when the session is not valid |
| `scored_trials`, `fast_trials` | `trialCount` and `fastCount` of the saved score |
| `errors` | Wrong responses in the whole session, all blocks |
| `score_error` | The reason there is no score |
| `device_model`, `system`, `system_version`, `display_hz`, `app_version`, `app_build` | Where the session ran; the refresh rate without decimals |
| `window_width`, `window_height`, `text_scale` | The size of the app's window with one decimal, and the text size setting with two; empty when the session does not have them |
| `test_file_sha256`, `time_point`, `response_input` | As in the saved session |
| `error_rate`, `slow_trials`, `mean_latency_ms`, `d_odd`, `d_even` | See Quality and reliability |
| `measurement_version` | The app's measurement version, as in the saved session; empty when the session does not have it |
| `d_pair_1`, `d_pair_2`, … | See Quality and reliability |

**codebook**: one row for every column of the two tables: `file` (`trials`
or `sessions`), `column`, `type` (`text`, `integer`, `number`, `flag`,
`timestamp`) and `description`. An app exports it next to the data. The
descriptions are part of what is shared, word for word.

`reference/reference_export.py` writes the three tables from a file of saved
sessions. It was written apart from any app, and it works every session's
score out again from its trials before it writes anything.

### The export

A researcher takes the saved sessions off the device as one zip. The app
hands it to the system's share sheet, and where it goes from there (mail, a
cloud folder, a cable to a computer) is the researcher's choice. The app
sends nothing by itself.

**Which sessions.** All of them, or a selection: the sessions of some tests, those with some time points,
those started within some days. A selection has a part for each of these, and a
part that is left out limits nothing. `tests` holds ids of
tests, `timePoints` time points (the empty text stands for a session that
has none), and a session is held from the instant `from` up to, and not
including, the instant `before`. What counts is the
instant a session started, not the day written in it: the app turns the days
a researcher picks into two instants, in the time zone of the device, the
second one at the start of the day after the last day picked.
`export/selection-cases.json` has the rule and 21 selections of the saved
sessions of `export/sessions.json`, each with the sessions it holds. A
selection that holds no session gives no export.

**The zip** is named `iat-export-<stamp>.zip`. The stamp is the minute of
the export in the time of the device, as `yyyyMMdd-HHmm`. It holds these
files, in this order, and nothing else:

| File | What it is |
|---|---|
| `iat-export-<stamp>.json` | What the export is: see below |
| `iat-trials-<stamp>.csv` | The trials table |
| `iat-sessions-<stamp>.csv` | The sessions table |
| `iat-sessions-<stamp>.json` | The sessions as they were saved, as one JSON array, oldest first |
| `iat-codebook-<stamp>.csv` | The codebook of those two tables |

The tables are those of the sessions held, byte for byte as described
above. The bytes of the two JSON files are not fixed, only what they say.

**The first file** says what the export is, so that a part is never taken
for the whole and a file that was cut short shows:

| Member | What it is |
|---|---|
| `format`, `formatVersion` | `open-tests/iat-export`, `1` |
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
`export/iat-export-20270119-0905.zip`, which the Kotlin core made from two of
the five saved sessions, and any zip it is given, such as one an app has just
made.

### Quality and reliability

The sessions table ends with figures that follow from the trials. They are
not kept in the saved session.

| Column | Meaning |
|---|---|
| `error_rate` | Share of the trials of the scored blocks with at least one wrong response, from 0 to 1; six decimals |
| `slow_trials` | Trials of the scored blocks over `dropAboveMs`, which the score leaves out |
| `mean_latency_ms` | Mean latency of the trials the score is worked out from; one decimal |
| `d_odd`, `d_even` | D from the odd-numbered trials of each scored block (the first, the third, …) and from the even-numbered ones; six decimals |
| `d_pair_1`, `d_pair_2`, … | The ratio of each pair of blocks on its own, in the order of `scoring.pairs`; six decimals. With a ratio for each pair, `d_score` is their mean. One column for each pair of the test with the most pairs among the sessions exported, and never fewer than two |

The half scores and the pair ratios use the same rules as the score, without
step 2, and point in the reference direction. They are empty when the session
is not valid: whether it is valid is decided on all its trials, not on a
half.

For the split-half reliability of a sample, correlate `d_odd` with `d_even`
over the sessions and step the correlation up to the full length of the test
with the Spearman–Brown formula, 2r / (1 + r). It needs at least three
sessions of one test with both half scores, and there is none when a half
does not vary. Odd and even trials are one way to split a test; others give
somewhat different figures, so say in a report which split was used.

### Timing

How exact the times are depends on the app and the device, and the saved
session says how they were taken: `environment.onsetClock` and
`environment.responseClock` describe the two sources in words, and
`environment.displayHz` gives the display's refresh rate. One frame at that
rate is the resolution of the onset times. These fields have to stay true
when an app's screens change.

The iOS app takes the onset from the display's frame time and the response
from the time of the touch, or of the key going down; the delay of a
keyboard itself is not measured.

## What holds an app to this

| Shared files | What an app shows with them |
|---|---|
| `definitions/`, `examples/`, `templates/` | It reads every one of them |
| `cases/definition-cases.json` | It refuses and accepts the same files, for the same reasons |
| `cases/draft-cases.json` | Its editor makes the same test of the same steps |
| `cases/session-cases.json` | It reads and refuses the same saved sessions, and gives the same reason when the trials give no score |
| `vectors/dscore-vectors.json` | It gives the same scores |
| `export/` | It reads the five saved sessions and writes the three tables byte for byte |
| `features/` | Scenarios of the screens, written for the iOS app |

The README at the top of the repository says how the files are checked here
and which apps take them.

## References

- Bar-Anan, Y., & Nosek, B. A. (2014). A comparative investigation of seven
  indirect attitude measures. *Behavior Research Methods, 46*(3), 668–688.
- Greenwald, A. G., McGhee, D. E., & Schwartz, J. L. K. (1998). Measuring
  individual differences in implicit cognition: The Implicit Association
  Test. *Journal of Personality and Social Psychology, 74*(6), 1464–1480.
- Greenwald, A. G., Nosek, B. A., & Banaji, M. R. (2003). Understanding and
  using the Implicit Association Test: I. An improved scoring algorithm.
  *Journal of Personality and Social Psychology, 85*(2), 197–216.
- Karpinski, A., & Steinman, R. B. (2006). The Single Category Implicit
  Association Test as a measure of implicit social cognition. *Journal of
  Personality and Social Psychology, 91*(1), 16–32.
