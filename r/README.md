# opentests: the data of the Open Tests Project's apps, in R

An R package that reads what a researcher exports from an app of the
[Open Tests Project](https://github.com/Open-Tests-Project) and works out
what a validation study reports.

- **It reads the export**: the zip of the Implicit Association Test, of the
  trail making test or of Decision Tasks, as it comes off the device.
- **It checks the export**: every file is held against the size and the
  SHA-256 the app wrote down for it, so a file that was cut short or changed
  on the way is not analysed by mistake.
- **It gives the tables with the right types**: a participant code such as
  `007` stays text, a yes or no is `TRUE` or `FALSE`, a time is a time in
  UTC, and what was empty is `NA`.
- **It works out four figures** for two measurements of the same people:
  split-half reliability, the intraclass correlation, the limits of
  agreement and an equivalence test.
- **It has a kit for a validation study**: a preregistration to fill in,
  the script of its analysis, which runs on a simulated study before any
  participant is tested, and a sheet for an ethics board.

It computes no norms and no cut-offs, and it makes no diagnostic claim. Like
the apps, it sends nothing anywhere.

Version 0.1.0. It is not on CRAN.

## Install

The package needs R 3.6 or later and the package `jsonlite`. It is the
folder `r/` of the project's shared repository,
[`open-tests-spec`](https://github.com/Open-Tests-Project/open-tests-spec).
From GitHub, with the package `remotes`:

```r
install.packages("remotes")
remotes::install_github("Open-Tests-Project/open-tests-spec", subdir = "r")
```

Or from a copy of that repository:

```r
install.packages("jsonlite")
install.packages("path/to/open-tests-spec/r", repos = NULL, type = "source")
```

Checking the files' fingerprints needs R 4.5 or later, or the package
`digest`. Without either the sizes are still checked, and a warning says
that the fingerprints were not.

## Read an export

```r
library(opentests)

export <- read_export("iat-export-20270119-0905.zip")
export
#> Open Tests export: iat
#>   1 export file, made by Example app 1.0 (1)
#>   2 sessions, of the 5 saved on the device: a selection
#>   Other tables: trials (360 rows), and a codebook

export$sessions   # one row for each session, oldest first
export$trials     # one row for each trial
export$codebook   # what every column is
export$exports    # which app made the export, when, and how many sessions
```

A computer often opens a zip by itself and leaves a folder: `read_export()`
takes the folder as well. What the tables hold is described in the shared
repository, [`open-tests-spec`](https://github.com/Open-Tests-Project/open-tests-spec):
`iat/spec.md`, `trail-making/spec.md` and `decision-tasks/spec.md`.

| Export of | Tables |
|---|---|
| The Implicit Association Test | `sessions`, `trials`, and a `codebook` |
| The trail making test | `sessions`, `targets` |
| Decision Tasks | `sessions`, `scores`, `choices` |

The sessions of a study usually come as several zips, one from each device or
one for each day. Put them in one folder and read them together:

```r
study <- read_exports("exports/")
```

The folder is searched through: an export that a double click opened into a
folder of its own, inside the one you name, is read as well.

A session that is in more than one export is kept once. If two exports
disagree about a session, in its row or in any of its trials, the reading
stops and names it.

`read_export(file, json = TRUE)` also reads the sessions as the app saved
them, which hold everything, such as the line drawn in a trail making test.

### When the reading stops

| The message says | What happened |
|---|---|
| "cannot be opened as a zip file" | The zip was cut short, often by email or a chat. Export again, or send it another way |
| "is not the file the app wrote" | A table was opened and saved by a program such as a spreadsheet, which changes it. Use the zip as it was exported |
| "has … bytes and the export says …" | A file was cut short or changed |
| "which is not there" | A file of the export is missing |
| "Install a newer version of the package" | The app is newer than this package |

## Before pooling: what belongs together

Scores from two versions of a test, from two ways of answering or from two
systems are not the same measurement.

```r
count_sessions(study)
#>              test_id test_version response_input time_point system app_version measurement_version  n
#> 1 example-coffee-tea        1.0.0       keyboard          1    iOS       2.1.1                   1 48
#> 2 example-coffee-tea        1.0.0          touch          1    iOS       2.1.1                   1 48
```

The app's version changes for many reasons that leave the measurement alone:
a text, a page of the settings, the export. So the apps also save a
**measurement version**, a whole number that an app raises only when a
change touches what is measured: the timing, what is shown and where, the
procedure, how an answer is taken. Sessions of one app with one number were
measured in the same way, whatever the app's version, and a study that
updated the app half-way can say so. The number is each app's own: 1 on iOS
and 1 on Android are not the same measurement. Sessions saved before the
apps had the number have none (`NA`).

## Two measurements of the same people

A validation study compares two measurements of each participant: the first
session and the retest, the touch screen and the keyboard, drawing and
tapping. `pair_sessions()` puts them side by side, by the participant code:

```r
pairs <- pair_sessions(study$sessions, by = "response_input",
                       levels = c("keyboard", "touch"))
#> 46 participants have a score in both 'keyboard' and 'touch'. Left out: 2 with
#> a score in only one of the two, and 0 sessions without a participant code.
```

It says how many participants were left out and why, for the report. When a
participant has two sessions in one of the two, it stops and names them: which
session counts is the researcher's decision, written down before the data are
seen. When a participant's two sessions were taken on the same system with
two different measurement versions of the app, it warns and counts them: the
difference between the two sessions is then also a difference between two
ways of measuring.

Then the figures, each as a data frame with one row or two:

```r
icc(pairs$first, pairs$second)                             # agreement and consistency
limits_of_agreement(pairs$first, pairs$second)             # in the units of the score
equivalence_test(pairs$first, pairs$second, margin = 0.15) # the margin fixed in advance
iat_split_half(study$sessions, by = c("test_id", "response_input"))
```

| Function | What it gives | Method |
|---|---|---|
| `split_half()`, `iat_split_half()` | The correlation of the two halves of a test, stepped up with the Spearman–Brown formula | The halves are those the app made: for the IAT the odd and the even trials of each scored block |
| `icc()` | The intraclass correlation for a single measurement, for agreement, ICC(A,1), and for consistency, ICC(C,1), with their intervals | McGraw & Wong (1996) |
| `limits_of_agreement()` | The mean difference and the two limits between which 95% of the differences are expected, with intervals | Bland & Altman (1986, 1999) |
| `equivalence_test()` | Two one-sided tests for paired measurements | Schuirmann (1987) |

The differences are always the second measurement minus the first.
`equivalence_test()` has no default margin: the largest difference that would
not matter is a decision about the test, to be made and preregistered before
the data are seen.

## A validation study, before any data exist

```r
study_kit("my-study")
#> Written to 'my-study': analysis.R, data-protection.md, preregistration.md, sample-size.R.
#> Start with preregistration.md.
```

The kit is four files for one study: the same people take an Implicit
Association Test with a keyboard and on the touch screen, at two time points.

| File | What it is |
|---|---|
| `preregistration.md` | A draft to fill in and register before the first participant: the question, the design, who takes part and how many, which sessions count, the margin, the analyses. Its notes explain each choice |
| `analysis.R` | The analysis the draft describes. It runs as it is on a simulated study, and on the real exports once one line is changed |
| `sample-size.R` | For several sizes of the study, how often the equivalence test succeeds and how wide the interval of the retest agreement is |
| `data-protection.md` | One page for an ethics board or a data-protection officer: what the apps save, where it is kept, how it leaves the device and how it is deleted, with the places to fill in for your study. It covers the IAT and trail making, on iPhone, iPad and Android |

It is a starting point to change, not a rule, and it decides nothing that
only the researcher can decide: the margin has to be chosen and argued for.

The simulated study comes from `simulate_iat_study()`, which makes up a
sessions table with the columns of a real export:

```r
sessions <- simulate_iat_study(n = 100, seed = 1)
```

It makes up scores, not trials: what stays the same for a person, what a
person brings to one day, and the error of measurement, each with a standard
deviation that can be set, plus a shift between the two ways of answering
and between test and retest, sessions that are not valid and sessions that
never took place. Its defaults give a reliability of 0.80 and a retest
agreement of 0.53, round figures of the size reported for the IAT (Greenwald
et al., 2022). **What it gives are not data**, and every session of it has
the test id `simulated-iat`.

## What has been verified

**The statistics give what other people's packages give.**
[`validation/check.R`](validation/check.R) compares them with `irr`, `psych`,
`equivalence` and `BlandAltmanLeh` on the twelve pairs of the tests, on the
table of Shrout & Fleiss (1979) and on 2,000 samples drawn at random. The
largest difference anywhere is 5 × 10⁻¹⁵, which is the rounding of the
computer's arithmetic; the full output is in
[`validation/results.txt`](validation/results.txt). The table of Shrout &
Fleiss gives the .29 and .71 printed in their paper.

**One figure has no second package to compare with**: the confidence
intervals of the limits of agreement, by the approximate formula of Bland &
Altman (1999). They were checked for what they promise instead. In 20,000
simulated samples each, the 95% interval held the true limit 93.3% of the
time with 10 pairs, and 94.7% with 30 and with 100. So with few pairs they
are a little too narrow.

**The reader is held to the shared examples.** The three zips in
`inst/extdata` and the tables in `tests/shared` are copies of files of this
repository, which a package must hold inside its own folder; `copies.json`
lists them, and `python3 scripts/check_r.py`, run from the repository's top
folder and on GitHub, says whether each is still the file it comes from. A test fails when the apps write a column whose
type has not been decided here.

**The simulated study gives what its model says.** In a simulated study of
20,000 participants the reliability, the retest agreement, the agreement of
two conditions on one day, the two shifts and the shares of lost and invalid
sessions each come out at the figure the model implies.

**The tests notice faults.** 51 faults were put into the code, one at a time
(a fingerprint not compared, a flag turned round, a formula changed, the
difference taken the other way round, and so on): the tests failed for every
one.

**Not verified:** nothing here has been used on the data of a real study or
read by a statistician outside the project. The preregistration draft has
not been read by a researcher who has registered such a study, and nobody
has filled it in. No export from a real device has
been read with it, only the shared examples. It was run on R 4.6.2 on a Mac,
and on no other version or system.

## Tests

The tests are plain R scripts in `tests/` and need no package beyond this one:

```sh
R CMD build . && R CMD check opentests_0.1.0.tar.gz
```

To repeat the comparison with the other packages, install `irr`, `psych`,
`equivalence` and `BlandAltmanLeh` and run
`Rscript validation/check.R`.

## Not there yet

- Kits for other studies: retest alone, and trail making by drawing and by
  tapping.
- A simulation of trials, not only of scores.
- A report that puts the figures of a validation study into its tables.
- Split-half reliability from many random splits of the trials. It needs the
  IAT's scoring in R, held to the shared vectors like the apps' cores.
- Codebooks for trail making and Decision Tasks: only the IAT's export
  carries one today, so their columns take their types from this package.

## References

- Bland, J. M., & Altman, D. G. (1986). Statistical methods for assessing
  agreement between two methods of clinical measurement. *The Lancet,
  327*(8476), 307–310. <https://doi.org/10.1016/S0140-6736(86)90837-8>
- Bland, J. M., & Altman, D. G. (1999). Measuring agreement in method
  comparison studies. *Statistical Methods in Medical Research, 8*(2),
  135–160. <https://doi.org/10.1177/096228029900800204>
- Greenwald, A. G., Brendl, M., Cai, H., Cvencek, D., Dovidio, J. F., Friese,
  M., … Wiers, R. W. (2022). Best research practices for using the Implicit
  Association Test. *Behavior Research Methods, 54*(3), 1161–1180.
  <https://doi.org/10.3758/s13428-021-01624-3>
- Lakens, D. (2017). Equivalence tests: A practical primer for t tests,
  correlations, and meta-analyses. *Social Psychological and Personality
  Science, 8*(4), 355–362. <https://doi.org/10.1177/1948550617697177>
- McGraw, K. O., & Wong, S. P. (1996). Forming inferences about some
  intraclass correlation coefficients. *Psychological Methods, 1*(1), 30–46.
  <https://doi.org/10.1037/1082-989X.1.1.30>
- Parsons, S., Kruijt, A.-W., & Fox, E. (2019). Psychological science needs
  a standard practice of reporting the reliability of cognitive-behavioral
  measurements. *Advances in Methods and Practices in Psychological Science,
  2*(4), 378–395. <https://doi.org/10.1177/2515245919879695>
- Schuirmann, D. J. (1987). A comparison of the two one-sided tests procedure
  and the power approach for assessing the equivalence of average
  bioavailability. *Journal of Pharmacokinetics and Biopharmaceutics, 15*(6),
  657–680. <https://doi.org/10.1007/BF01068419>
- Shrout, P. E., & Fleiss, J. L. (1979). Intraclass correlations: Uses in
  assessing rater reliability. *Psychological Bulletin, 86*(2), 420–428.
  <https://doi.org/10.1037/0033-2909.86.2.420>

## Licence

MIT. See [`LICENSE.md`](LICENSE.md).
