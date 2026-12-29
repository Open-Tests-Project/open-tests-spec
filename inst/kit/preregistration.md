# Preregistration: is the Implicit Association Test on a touch screen equivalent to the keyboard version?

> **How to use this file.** It is a draft to fill in, change and register
> (at OSF or AsPredicted, for example) before the first participant is
> tested. Text in square brackets is yours to write. Notes like this one
> explain a choice and are deleted before registering. The analysis it
> describes is `analysis.R`, in the same folder, which already runs on a
> simulated study: run it, read its output, and change both files together.
>
> The draft describes one design. It is a starting point, not a rule: a
> study of retest reliability alone, or of another test, needs fewer parts.
>
> Nothing here is advice on ethics or data protection. The study needs the
> approval of your ethics board like any other; `data-protection.md`, in
> this folder, is a sheet to fill in for it on what the apps do with the
> data.

## 1. Status of the data

No data have been collected for this study at the time of registration.

> If some have been, say exactly which and what has been looked at.

## 2. Question and hypotheses

Do scores of the [name of the test] Implicit Association Test taken on a
touch screen agree with scores of the same test taken with a keyboard, in
the same people?

- **H1 (confirmatory).** At the first time point, the mean D score on the
  touch screen is equivalent to the mean D score with the keyboard, within a
  margin of ±[margin] (section 8).
- **Descriptive, with no hypothesis tested:** the agreement of the two ways
  of answering for one person; the split-half reliability of each; the
  agreement of test and retest for each.

> One confirmatory test keeps the claim clear. If a hypothesis about
> reliability is wanted as well (for example, that the retest agreement on
> touch is not lower than with the keyboard by more than a stated amount),
> write it here with its own margin, and add its test to `analysis.R`.

## 3. Design

Within participants. Each participant takes the same test four times: with
the keyboard and on the touch screen, at two time points [number] days
apart (at least [number], at most [number]).

- **Order.** Half the participants answer with the keyboard first and half
  on the touch screen first, at both time points. The order is assigned
  [how: for example, alternately by order of arrival], before the
  participant is seen.
- **Between the two ways of answering** at one time point there is a break
  of [number] minutes.
- **Which pairing comes first** in the test. [The app takes it from the
  participant code (research settings, "First pairing": "From the
  participant code"; from version 2.1.1 of the IAT for iOS). A participant
  then has the same pairing first in all four sessions, and with codes
  numbered one after the other, `P01`, `P02`, ..., half the participants
  have each. / The app draws it in each session.]

> If the pairing comes from the code, do not also alternate the order of
> the two ways of answering from one participant to the next: every
> participant with the keyboard first would then have the same pairing
> first, and the two could not be told apart. Assign the order of answering
> two by two instead: `P01` and `P02` the keyboard first, `P03` and `P04`
> the touch screen first, and so on. Each of the four combinations then has
> a quarter of the participants.

> Taking the same IAT twice in a row changes the second score. The
> counterbalanced order keeps that from favouring one way of answering; it
> does not remove it. Say so in the report.

## 4. Participants

- **Who.** [Adults of 18 years or more, recruited from ... ]. They must
  [read the language of the test fluently; have normal or corrected vision].
- **How many.** [number] participants start the study.
- **Why that many.** [From `sample-size.R`: with the figures below, a study
  of this size finds equivalence within the margin in about [number]% of
  simulated studies when the true difference is [number], and estimates the
  retest agreement with a 95% interval about [number] wide.] The figures
  assumed, and where each comes from: [standard deviation of the scores;
  reliability; retest correlation; the share of sessions lost].
- **Stopping.** Data collection stops when [number] participants have
  started, or on [date], whichever comes first. The data are not analysed
  before it has stopped.

## 5. Materials

> Everything in this section is written into each exported session by the
> app. Fill it in from a pilot export, and check the real exports against
> it: `analysis.R` prints these values at its end.

- **App.** [Implicit Association Test (IAT) for iOS], version [number],
  build [number], measurement version [number], cited as [the citation of
  that version, with its DOI]. If the app is updated during the study, the
  sessions are still one set as long as the measurement version stays the
  same: the app raises that number only when it changes what it measures.
  [Automatic updates are off on the devices of the study.]
- **Test.** [name], id `[test id]`, version [number]. [It comes with the
  app. / It is a file of ours, with the SHA-256 `[fingerprint]`, shared at
  [where].] Its procedure and scoring are those of [the paper the test
  names], with the differences listed in the description of the format,
  `iat/spec.md` of
  [open-tests-spec](https://github.com/Open-Tests-Project/open-tests-spec),
  at commit [commit].
- **Language** of the test: [language].
- **Devices.** [Model], with [system and version]. Every participant uses
  the same model. The keyboard is [model, and how it is connected].
- **Settings.** Research mode on, with the way of answering and the time
  point set by the researcher before each session. [A study file fixes the
  other settings; it is shared at ... ]

## 6. Procedure

[Where the sessions take place and who is in the room. What the participant
is told before the first test. How the device stands or is held, and with
which fingers the participant answers on the touch screen and on the
keyboard. What happens in the break.]

Each participant has a code that names no person: [how codes are made]. The
researcher types the same code at all four sessions.

After each day of testing the sessions are exported from every device as
one zip, and the zips are kept unchanged at [where].

> The app sends the sessions nowhere and, from version 2.1.1 of the IAT for
> iOS, keeps them out of the device's backups as well. So a device that is
> lost or reset before an export loses them: export every day. Version 2.1
> left them in the device's backups, to iCloud or to a computer: with that
> version, decide whether the devices of the study make backups, and tell
> your ethics board which it is.

## 7. Measures

- **D score** (`d_score`): the score the app computes by the rules of the
  test file, an implementation of the improved scoring algorithm of
  Greenwald, Nosek & Banaji (2003). [The variant, in the words of the test
  file's `scoring` and of the paper.]
- **Half scores** (`d_odd`, `d_even`): the same score from the odd-numbered
  and from the even-numbered trials of each scored block.
- Recorded with every session and reported: the share of trials with an
  error, the mean latency, the device, the system and the refresh rate of
  the display.

## 8. The margin

Two scores are taken to be equivalent when their mean difference lies
within ±[margin] D.

[Why this margin: what difference would matter for the uses the test is put
to, and on what that judgement rests.]

> This is the decision the whole test depends on, and no software can make
> it. We know of no established margin for D scores. Ways people justify
> one: the smallest difference that would change a conclusion in the
> research the test is used for; a fraction of the standard deviation of
> the scores; the difference that a retest with the same method already
> shows. Write the reasoning down. A margin chosen after seeing the data
> is worth nothing.

## 9. Which sessions count

Decided now, and applied before any score is compared:

1. Only sessions of the test and version named in section 5.
2. A session the app marks as not valid (too many fast answers, by the rule
   of the test file) has no score and is not used. [No other rule removes a
   session for its answers.]
3. A session that was stopped before its end has no score and is not used.
4. When a participant has more than one session for the same way of
   answering at the same time point, [the first complete one counts,
   because ...].
5. A participant counts for a comparison when both of its scores are there.
   Nobody is removed for an unusual score.
6. [Sessions on a device or system other than the one named; sessions the
   researcher noted as disturbed, with the note written before the score
   was seen.]

The report gives the number of participants who started, and how many
sessions each rule removed.

## 10. Analyses

All with the R package `opentests`, version [number], by the script
`analysis.R` registered with this document.

1. **H1: equivalence.** Two one-sided paired t-tests (Schuirmann, 1987) of
   the difference touch minus keyboard at the first time point, each at
   α = [.05], with the margin of section 8 (`equivalence_test()`). H1 is
   supported when both are significant, which is when the [90]% confidence
   interval of the mean difference lies inside the margin.
2. **Agreement of the two ways of answering** at the first time point: the
   intraclass correlations for agreement, ICC(A,1), and for consistency,
   ICC(C,1) (McGraw & Wong, 1996), with 95% intervals (`icc()`); and the
   mean difference with the 95% limits of agreement (Bland & Altman, 1986)
   and their intervals (`limits_of_agreement()`).
3. **Split-half reliability** of each way of answering at each time point:
   the correlation of the odd and even half scores over the sessions,
   stepped up with the Spearman–Brown formula, with a 95% interval
   (`iat_split_half()`).
4. **Test and retest** of each way of answering: ICC(A,1) and ICC(C,1) of
   the scores at the two time points, with 95% intervals.

No correction for several tests is made: one test is confirmatory, and
points 2 to 4 are estimates with intervals.

> Before registering, look at the differences of the simulated study against
> the means of the pairs: the limits of agreement assume that the spread of
> the differences does not grow with the score. Say here what will be done
> if it does in the real data.

## 11. What is reported whatever the result

Every figure of section 10 with its interval and the number of participants
it rests on; the counts of section 9; the versions of the app, the test, R
and `opentests`; any departure from this document, with its reason.

## 12. Data, materials and code

After publication the following are shared at [where], under [licence]:
the exported zips as the apps wrote them [or: the tables without the
participant codes], the test file, the study file, this document and
`analysis.R`.

> An export holds no name, only the codes the researcher typed. Whether it
> can be shared still depends on what the participants agreed to and on the
> rules that apply to you.

## 13. Anything else

[Exploratory analyses that are planned, named as exploratory. Who the
authors are, and any interest to declare.]

## References

- Bland, J. M., & Altman, D. G. (1986). Statistical methods for assessing
  agreement between two methods of clinical measurement. *The Lancet,
  327*(8476), 307–310. https://doi.org/10.1016/S0140-6736(86)90837-8
- Greenwald, A. G., Brendl, M., Cai, H., Cvencek, D., Dovidio, J. F.,
  Friese, M., … Wiers, R. W. (2022). Best research practices for using the
  Implicit Association Test. *Behavior Research Methods, 54*(3), 1161–1180.
  https://doi.org/10.3758/s13428-021-01624-3
- Greenwald, A. G., Nosek, B. A., & Banaji, M. R. (2003). Understanding and
  using the Implicit Association Test: I. An improved scoring algorithm.
  *Journal of Personality and Social Psychology, 85*(2), 197–216.
  https://doi.org/10.1037/0022-3514.85.2.197
- McGraw, K. O., & Wong, S. P. (1996). Forming inferences about some
  intraclass correlation coefficients. *Psychological Methods, 1*(1), 30–46.
  https://doi.org/10.1037/1082-989X.1.1.30
- Schuirmann, D. J. (1987). A comparison of the two one-sided tests
  procedure and the power approach for assessing the equivalence of average
  bioavailability. *Journal of Pharmacokinetics and Biopharmaceutics,
  15*(6), 657–680. https://doi.org/10.1007/BF01068419
