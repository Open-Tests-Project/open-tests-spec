# Speech: how alike the repetitions of a phrase are

**A draft, begun on 1 January 2027.** Two rules so far, both of that day
and both changed the same day after a second reading found records they
allowed and could not work out, each with a reference and cases: the spatiotemporal index of a set of
records that are already cut, and the record that lies between two marks
in a recording. Where the marks come from, how a signal is filtered, and
how a camera or a microphone gives a signal at all are not written yet.
Nothing that is published follows this yet, and no app measures it. The
section "Not settled" at the end lists what can still change.

A person says the same short phrase several times. Each time the lips
open and close in nearly the same pattern, and never in exactly the same
one. The **spatiotemporal index**, STI, is one number for how much the
repetitions differ from one another once each has been brought to the same
length and the same size. It was described in 1995 by Anne Smith and
colleagues at Purdue University for the movement of the lower lip, and it
has been used since in studies of how speech develops, of stuttering and of
other conditions.

The index is a few sums, and it has been written down in more than one
way. Papers that name the same source take 100, 101 or 1000 points, stretch
a record along a straight line or along a curve, and add 50 deviations or
20; none that was read says what a deviation is divided by. Each of these
moves the number. On 1 January 2027 no implementation that anyone can
download and test was found. This is one way, with every choice named.

What is described here decides a result, without any screen. Paths are
given from this folder, `speech/` in the shared repository. Each rule has
cases in `cases/` and a reference in Python in `reference/`, written apart
from any app.

The rules are written in the order they were decided, which is not the
order they are used in. A recording is cut into records first ("The record
between two marks"), and the index is taken from the records after.

## The index of a set of records

A **record** is one repetition: the values of one signal from the start of
the phrase to its end, evenly spaced in time, the earliest first. The signal
may be the height of the lower lip, the opening between the lips, the
loudness of the voice or another; the rule does not know which, nor how
many values a second there are. A **set** is the records of one phrase said
by one person on one occasion. The records of a set need not be of the same
length, and they seldom are.

1. **Each record is stretched to the same number of points** (`points`),
   along straight lines. The first point is the record's first value and the
   last point its last, and the points between are evenly spaced along it. A
   point that falls between two values lies on the straight line from one to
   the other.

2. **Each record is brought to the same size.** Its mean is taken away from
   every point, and every point is divided by the record's own standard
   deviation. After this every record has a mean of 0 and a standard
   deviation of 1, whether the movement was large or small and wherever it
   sat.

3. **At some of the points the records are held against one another.** The
   points are counted from 1. Starting at `firstPoint` and going on every
   `step` points for as long as there are points, the standard deviation of
   the records' values at that point is taken: across the records, one
   value from each. These are the **deviations**.

4. **The index is the sum of the deviations.**

With *x* a record of *n* values counted from 0, and *P* points counted from
0, the same in signs:

    place of point j    j × (n − 1) / (P − 1) = k + f,  k whole, 0 ≤ f < 1
    value at point j    xₖ + (xₖ₊₁ − xₖ) × f          and xₖ where f is 0
    size                zⱼ = (value at j − mean) / standard deviation
    deviation at j      standard deviation of zⱼ across the records
    index               the sum of the deviations at the points that are taken

The place of a point is worked out in whole numbers: *j* × (*n* − 1) is
divided by *P* − 1, the whole part is *k* and what is left over, divided by
*P* − 1, is *f*. Taken this way no rounding decides which two values a
point lies between.

### The five settings

Every setting is stated where the rule is used. None has a value of its own
when it is left out: a set without all five is refused.

| Setting | What it is | The usual value |
|---|---|---|
| `points` | how many points a record is stretched to, a whole number from 2 to 10000 | 1000 |
| `firstPoint` | the first point at which a deviation is taken, counted from 1, a whole number from 1 to `points` | 20 |
| `step` | how many points lie from one deviation to the next, a whole number from 1 to `points` | 20 |
| `order` | `time-first`: stretched, then brought to size, as the steps above say. `size-first`: brought to size as it came, then stretched | `time-first` |
| `divisor` | what a standard deviation is divided by, both a record's own and the one across the records. `one-less`: the number of values less one. `count`: the number of values | `one-less` |

The usual values give 50 deviations, at points 20, 40 and so on to 1000:
one at every 2 % of the record, from 2 % to 100 %.

Where the usual values come from, and how sure each is:

- **1000 points, straight lines, 50 deviations at every 2 %** are the
  words of the laboratory the index comes from: "Time normalization was
  achieved by linearly interpolating all records to 1000 points. Amplitude
  normalization was achieved by subtracting the mean and dividing by the
  standard deviation (SD) of each record. For each set of 6-10 normalized
  LA signals, SDs were calculated at 2% intervals in relative time
  (Figure 1, bottom panel). These 50 SDs were then summed" (MacPherson and
  Smith 2013).
- **The time first** follows the order of those sentences, and of the same
  laboratory's paper of 2010. Another group says the other order in as many
  words: "first amplitude normalized", then 101 points "resampled from each
  amplitude-normalized waveform" (Chen and colleagues 2010).
- **From point 20 and not from point 1** is a reading, and no paper that
  was read says it of 1000 points. Chen and colleagues, on 101 points, say
  "There were 50 (from 2% to 100%) standard deviations computed", which is
  this choice; starting at the first point would run from 0 % to 98 %.
- **One less** is what MATLAB, which these laboratories work in, divides
  by when nothing else is asked for. No paper that was read says which it
  is. It is the least sure of the five.

### What the settings move

The cases hold ten made-up repetitions of 54 to 67 values each, as a camera
might give them, under several settings:

| Settings | Deviations | Index |
|---|---|---|
| the usual five | 50 | 7.553 |
| `firstPoint` 1 | 50 | 7.540 |
| `divisor` `count` | 50 | 7.169 |
| `firstPoint` 50 and `step` 50 | 20 | 3.032 |

So where the deviations start barely matters, the divisor moves the index
by a twentieth with ten records, and adding 20 deviations where others add
50 gives a number two and a half times smaller. **An index is not to be
held against one that was worked out with other settings.** Whoever
reports an index reports the five settings with it.

Two more rows say what a set does to the number apart from any setting.
The first five of the ten give 7.602. The ten with the last replaced by one
repetition that went another way give 16.240: one record that does not
belong more than doubles the index.

### What is refused

The settings are looked at first, in the order of the table, and then the
records, the first first. The first fault that is found is the reason.

| Reason | What is wrong |
|---|---|
| `settings` | the settings are not the five of the table and nothing else |
| `points` | `points` is not a whole number from 2 to 10000 |
| `first-point` | `firstPoint` is not a whole number from 1 to `points` |
| `step` | `step` is not a whole number from 1 to `points` |
| `order` | `order` is neither `time-first` nor `size-first` |
| `divisor` | `divisor` is neither `one-less` nor `count` |
| `records` | the records are not a list |
| `too-few-records` | there are fewer than two records: nothing to differ from |
| `record` | a record is not a list |
| `short-record` | a record has fewer than two values |
| `value` | a value is not a number, or lies further from zero than 1,000,000 |
| `flat-record` | all the values of a record are the same: it has no size to be brought to. Or, with the time first, the record keeps less than a thousandth of its height on its points |

Inside one record its length is looked at first, then its values, then
whether it is flat. A whole number is a number written without a fraction:
10.0 is not one here, and neither is the text "10". `true` and `false` are
not numbers.

**A record can be flat only once it is stretched.** With the time first, a
record is brought to size by what its points hold, and few points can
miss what a record does: 0, 1, 0 on two points is 0 and 0, and there is
no size to divide by. Short of that, points that hold only a sliver of the
record hold little but the rounding of the arithmetic. So the **height**
of the record, its largest value less its smallest, is held against the
height of its points, the largest point less the smallest: a record whose
points keep less than a thousandth of its height is refused as flat. With
the size first the record is sized as it came, and this is not looked at.
A thousandth is a choice made here. With the usual 1000 points no
recording of a movement comes near it; it is there for the few points of
a case worked by hand, and for a record with one wild value in it.

The limit of a million is there so that the sums do the same in every
language; a movement in millimetres, in pixels or as a share of the face is
far inside it.

### How near is right

The count of records is exact. The deviations and the index go through
sums and square roots, and the order in which a sum is taken changes its
last digits. A deviation is right when it differs from the one in the
cases by less than a thousand-millionth (0.000000001). The index is a sum
of deviations, and is right when it differs by less than a
thousand-millionth for each deviation it adds: 50 thousand-millionths
under the usual settings.

Where the records do not differ at all once stretched and sized, the index
is 0 in exact arithmetic. In the arithmetic of a computer it comes out as 0
or as a number far smaller than a thousand-millionth, and both are right.

Two kinds of record are allowed and break a program that works the steps
out just as they are written. Values that are **large and close
together**, such as 999999.0001 and 999999.0004, lose the digits of what
lies between them when the mean is taken away from them as they are.
Values that are **very small**, such as 0.000…1 with 300 zeros, have
squares too small to be written at all, and the standard deviation comes
out as 0. Neither is a recording anyone will make, and both are inside the
limits. The reference first takes the record's first value away from every
value and divides by the largest that leaves; this moves the record and
changes its size, which the rule does next anyway, and so changes nothing
the rule gives. It does so before the stretch as well, since a point
between two values is worked out from their difference. An implementation
may do it another way, and the cases have both kinds to be tried on.

A record that keeps exactly a thousandth of its height on its points is
not refused. No case stands on that edge: on which side of it a record
falls is decided by the last digit of the arithmetic.

A number in a case is taken as a program reads it from JSON, which keeps
15 to 17 digits of it. Digits written beyond those do not count.

### What the rule does not do

It does not cut. Where a repetition starts and ends is decided before the
rule, and it decides much: in the laboratory the index comes from, each
record runs "from the points of peak velocity of the first and last
opening movements", found by a person on a screen and checked against the
sound. A simulation study reports that an error of about 10 ms in the cut
already raises the index (Wisler and colleagues 2022). Taking the record
between two marks is the rule below; where the marks are put is not
written yet.

It does not filter. The laboratories smooth the movement before anything
else, with a low-pass filter at 10 Hz run forward and backward. That too is
another rule.

It does not choose the repetitions. The studies leave out a repetition
that was not fluent or had an error, and many leave out the first one.
The rule measures the set it is given, and one record that does not belong
can double the answer, as the cases show.

It does not say how many repetitions are enough. Two give a number. The
studies take from 5 to 15, and the same simulation study reports that
fewer repetitions give a lower index on average. Within one study the
number is best kept the same on every occasion.

It does not stretch along a curve. The laboratory the index comes from has
used both straight lines (2013) and a cubic spline (2010). Only straight
lines are in the rule so far.

It does not tell size from timing. A repetition said a little faster in
its first half and one with a smaller movement both raise the same number.
Other methods take the two apart; none is here.

It does not say that lower is better. The index says how alike the
repetitions are. Speech that is slow, careful or stiff can be very alike.
What a low or a high index means for a person is a question for a study,
and this rule gives no norm and no cut-off.

It does not make two signals the same measure. An index from the loudness
of the voice and one from the lower lip, taken from the same repetitions,
agreed only in part in the one study that compared them (a correlation of
.58 in 25 speakers, Howell and colleagues 2009). For an index from a
camera that follows the face without markers, no comparison with a
laboratory's instruments was found at all. Until one is made, such an index
is a new measure that shares the name.

### The cases

`cases/spatiotemporal-index-cases.json` holds sets of records with what
each gives, or why it is refused:

```json
{
  "name": "Two points, one record rises and the other falls: each deviation is 1 and the index is 2",
  "settings": {
    "points": 2,
    "firstPoint": 1,
    "step": 1,
    "order": "time-first",
    "divisor": "one-less"
  },
  "records": [[0, 1], [1, 0]],
  "gives": {
    "records": 2,
    "deviations": [0.9999999999999999, 0.9999999999999999],
    "index": 1.9999999999999998
  }
}
```

That one can be done in the head: each deviation is 1 and the index is 2,
and the reference's arithmetic comes as near to them as the last digit.
On two points a record is its two ends. Brought to size, the rising record
is −0.7071 and 0.7071 and the falling one the other way round; at each
point the two values are 1.4142 apart, and the standard deviation of two
values is their distance divided by the square root of 2.

Among the cases are records that are flat only once stretched, each
with the time first, where it is refused, and with the size first, where
it is not; records that keep a little more and a little less than a
thousandth of their height; and the two kinds of record named under "How
near is right".

Three more need no working. The same record five times gives 0. So do
records that differ only in where they sit and how large they are, and so
do straight lines of any length and slope. The file has them as the
reference finds them, which is a number with fourteen zeros or more after
the point.

Many cases take 10 points, so that they can be followed by hand. The
records are made up: none is a recording of a person.

    python3 reference/reference_spatiotemporal_index.py cases/spatiotemporal-index-cases.json

prints the file with every answer worked out again, which is how a new case
gets its answer. `scripts/check_cases.py` works every case out a second
time, from the words above and apart from the reference. There the stretch,
the mean and the sum of squares of a record are exact fractions, a square
root has forty digits, and the deviation across the records is taken from
the differences between every two of them and never from their mean.
Whether a record is flat once stretched is looked at there in exact
fractions, on the values as they came.

## The record between two marks

A recording holds the whole of what was said: ten repetitions and the
breaths between them. Before the index can be taken, each repetition has to
be taken out of it, from where it starts to where it ends. Two **marks**
say where: two times, a start and an end. This rule takes the record that
lies between them. It does not put the marks; a person does, or a rule
that is not written yet.

A **recording** is one signal as **samples**, the earliest first. Each
sample is the time it was taken at, in milliseconds, and its value. The
times need not be evenly spaced. A camera's pictures are not: they come
about every 33 ms, a little early or a little late, and now and then one is
lost. A microphone's loudness, worked out every few milliseconds, is. The
rule is the same for both, so that the same two marks can cut the lip's
movement and the voice's loudness of one repetition.

1. **The record has a stated number of values** (`values`), at times
   evenly spaced from the first mark to the second. The first value is at
   the first mark and the last at the second: at the marks themselves,
   and not at a time worked out that may fall a hair to one side.

2. **Each value lies on the straight line between the two samples around
   its time.** A time that falls on a sample takes that sample's value.

3. **Beside the record** the rule gives how long it lasted (`durationMs`,
   the second mark less the first) and how many samples of the recording
   lie from the first mark to the second, the marks counted in
   (`samples`).

With a first mark *a*, a second mark *b* and *V* values counted from 0, the
same in signs:

    time of value j     t = a + (b − a) × j / (V − 1),  a for the first
                        and b for the last
    the samples around  the last sample at or before t, at time tₖ with
                        value xₖ, and the one after it
    value j             xₖ + (xₖ₊₁ − xₖ) × (t − tₖ) / (tₖ₊₁ − tₖ)

A mark may lie between two samples, and it usually does: with a picture
every 33 ms, a mark on the nearest picture would be up to 17 ms from where
it was put, and an error of about 10 ms in the cut already moves the
index. The straight line between the two pictures is what lets a mark be
where it was put.

### The two settings

Both are stated where the rule is used, and a cut without both is refused.

| Setting | What it is | The usual value |
|---|---|---|
| `values` | how many values the record gets, a whole number from 2 to 10000 | 1000 |
| `longestGapMs` | how far apart two samples may be where any of the record lies between them, a number above 0 and no more than 86,400,000 | 50 |

**1000 values** is the number of points of the index. A record cut to as
many values as the index has points is left as it is by the index's
stretch, so the recording is read along straight lines once and not
twice.

**50 ms** is a choice made here. The studies smooth a lip's movement so
that nothing faster than 10 times a second is left in it, and a movement
that fast rises and falls within 50 ms: two samples further apart than
that can miss a rise or a fall altogether, and a straight line across
them would be drawn where nothing was seen. At about thirty pictures a
second one lost picture leaves two pictures some 67 ms apart, so under the
usual setting a repetition in which the camera lost a picture is refused.
That is strict, and it is a setting.

### What is refused

The settings are looked at first, then the samples, the earliest first,
then the marks. The first fault that is found is the reason.

| Reason | What is wrong |
|---|---|
| `settings` | the settings are not the two of the table and nothing else |
| `values` | `values` is not a whole number from 2 to 10000 |
| `longest-gap` | `longestGapMs` is not a number above 0 and no more than 86,400,000 |
| `samples` | the samples are not a list |
| `too-few-samples` | there are fewer than two samples |
| `sample` | a sample is not a time and a value, the two and nothing else |
| `time` | a sample's time is not a number from 0 to 86,400,000, a day in milliseconds |
| `value` | a sample's value is not a number, or lies further from zero than 1,000,000 |
| `order` | a sample's time is not later than that of the sample before it |
| `marks` | a mark is not a number from 0 to 86,400,000 |
| `no-length` | the second mark is not later than the first |
| `outside` | the first mark is before the first sample, or the second after the last |
| `gap` | two samples that follow one another, with any of the record between them, are further apart than `longestGapMs` |
| `too-close` | two samples that follow one another, with any of the record between them, are closer than a hundred-thousandth of the record's length |

In one sample its time is looked at first, then its value, then whether it
is later than the one before. `true` and `false` are not numbers.

A gap counts only where the record is. Two samples far apart before the
first mark or after the second are no concern of the record, nor are two
that end exactly where the record starts. The same holds for two samples
that are too close, and a gap is looked for before them.

**Too close** is about arithmetic and not about speech. Where a value
lies between two samples is worked out from how far its time is from
theirs, and a time is known to about sixteen digits. When two samples are
a tiny share of the record's length apart, those digits are used up
before the place between them is reached, and the value is a guess. A
hundred-thousandth leaves room: in a record of three seconds it is 30
millionths of a second, which is 33,000 samples a second. A camera's
pictures are a thousand times further apart than that, and a loudness
worked out a hundred times a second three hundred times. Two samples
exactly a hundred-thousandth of the record's length apart are not
refused. It is a choice made here.

### How near is right

The count of samples is exact. A value is right when it differs from the
one in the cases by less than a thousand-millionth of the **size** of the
recording's values: the largest distance from zero among its samples, or
1 where that is smaller. With samples up to 250 from zero a value may be
off by 0.00000025. The duration is right when it differs by less than a
thousand-millionth of itself, or of a millisecond where it is shorter
than one.

The nearness goes by the size because the arithmetic does. A number is
held to about sixteen digits of its own, so a value of 900,000 cannot be
right to a thousand-millionth, and no way of working it out makes it so.

**Times are to be counted from the first mark.** Ten hours into a
recording a time is a number near 36,000,000, and of its sixteen digits
eight are left after the point. How far a value's time lies from a sample
is then a small difference of two large numbers, and on a steep line
between two samples a millisecond apart the value is off by more than the
nearness allows. Counted from the first mark, the times of a record are
small numbers and keep their digits. The reference takes the first mark
away from every time before anything else; the cases have recordings late
in a day, with samples close together and values in the hundreds of
thousands, which an implementation that works on the times as they came
does not pass.

A number in a case is taken as a program reads it from JSON, which keeps
15 to 17 digits of it. Digits written beyond those do not count.

### What the rule does not do

It does not put the marks. In the laboratory the index comes from, a
record runs from the fastest point of the first opening of the lips to the
fastest point of the last, found by a person on a screen and checked
against the sound. Other groups cut where the sound of the phrase starts
and ends. Which of these a mark is, and how it is found, decides the index
as much as anything here.

It does not cut several repetitions at once. Each is cut with its own two
marks; whether two repetitions overlap or come in order is not looked at.

It does not smooth. Each value lies on a straight line between two
samples as they came, with whatever the camera or the microphone added to
them.

It does not say whether the record stands on enough. Two marks between the
same two samples give a record in which no sample lies at all, and a
thousand values can be drawn from three pictures. The count of samples is
given beside the record so that this can be seen, and what count is enough
is for a study to say.

It does not make up for a recording that has no true times. The times are
taken as given. A camera whose pictures are stamped with the time they
reached the page, and not the time they were taken, gives records that
are moved by as much, and the rule cannot know.

### The cases

`cases/record-cut-cases.json` holds recordings with two marks and what
each gives, or why it is refused:

```json
{
  "name": "Marks halfway between samples, three values: 5, 10 and 5",
  "settings": {
    "values": 3,
    "longestGapMs": 50
  },
  "samples": [[0, 0], [10, 10], [20, 0]],
  "startMs": 5,
  "endMs": 15,
  "gives": {
    "values": [5.0, 10.0, 5.0],
    "durationMs": 10,
    "samples": 1
  }
}
```

Among the cases are one made-up phrase as a camera might give its lip
opening, 69 pictures about 33 ms apart, and the loudness of the same
phrase every 10 ms, both cut by the same two marks; and the camera's
phrase with two pictures lost in a row, which is refused under the usual
50 ms and cut when the longest gap is set to 120. Others have a second
mark on the last sample, whose value is to come out as it is; records of
0.7 ms and 0.1 ms with four values, whose last time falls a hair before
and a hair after the second mark when it is worked out and not taken;
and recordings late in a day. The recordings are made up: none is a
recording of a person.

    python3 reference/reference_record_cut.py cases/record-cut-cases.json

prints the file with every answer worked out again. `scripts/check_cases.py`
works every case out a second time, from the words above and apart from
the reference: every time and value is an exact fraction, the two samples
around a time are found by walking along the recording, and a gap is
looked for among the samples from the last one at or before the first
mark to the first one at or after the second, and so are two samples that
are too close.

## Where this comes from

The two papers that define the index were read as summaries only. The
first is not free to read, and the copy of the second that is free could
not be fetched. The rule above is therefore built from later papers that
describe the calculation in their methods, three of which are quoted
above word for word from their full text, as fetched on 1 January 2027.
If the two defining papers say otherwise on a point, the rule is to follow
them.

The defining papers, read as summaries:

- Smith, A., Goffman, L., Zelaznik, H. N., Ying, G., & McGillem, C. (1995).
  Spatiotemporal stability and patterning of speech movement sequences.
  *Experimental Brain Research*, 104(3), 493–501.
  <https://doi.org/10.1007/BF00231983>
- Smith, A., Johnson, M., McGillem, C., & Goffman, L. (2000). On the
  assessment of stability and patterning of speech movements. *Journal of
  Speech, Language, and Hearing Research*, 43(1), 277–286.
  <https://doi.org/10.1044/jslhr.4301.277>

Read in full, and quoted above:

- MacPherson, M. K., & Smith, A. (2013). Influences of sentence length and
  syntactic complexity on the speech motor control of children who
  stutter. *Journal of Speech, Language, and Hearing Research*, 56(1),
  89–102. <https://pmc.ncbi.nlm.nih.gov/articles/PMC3918903/>
  The usual settings, and the cut at the first and last opening movement.
- Smith, A., Sadagopan, N., Walsh, B., & Weber-Fox, C. (2010). Increasing
  phonological complexity reveals heightened instability in
  inter-articulatory coordination in adults who stutter. *Journal of
  Fluency Disorders*, 35(1), 1–18.
  <https://pmc.ncbi.nlm.nih.gov/articles/PMC2859203/>
  The same calculation with a cubic spline: "a cubic spline procedure was
  used to project each lip aperture record onto a constant axis length of
  1000 points"; the first repetition left out; the filter at 10 Hz.
- Chen, C., Chen, H., Hong, W., Yang, F. G., Yang, L., & Wu, C. (2010).
  Oromotor variability in children with mild spastic cerebral palsy: a
  kinematic study of speech motor control. *Journal of NeuroEngineering and
  Rehabilitation*, 7, 54. <https://doi.org/10.1186/1743-0003-7-54>
  The size first, 101 points, and 50 deviations "from 2% to 100%".

- Howell, P., Anderson, A. J., Bartrip, J., & Bailey, E. (2009). Comparison
  of acoustic and kinematic approaches to measuring utterance-level speech
  variability. *Journal of Speech, Language, and Hearing Research*, 52(4),
  1088–1096. <https://pmc.ncbi.nlm.nih.gov/articles/PMC2719598/>
  The index from the loudness of the voice, on 100 points with a cubic
  spline, and how far it agrees with the one from the lip: "r = .581,
  df = 23".
- Bauerly, K. R., & Mefferd, A. (2026). The role of social anxiety and
  attentional focus in a virtual reality environment on articulatory
  control in adults who stutter. *Journal of Fluency Disorders*, 89,
  106236. <https://pmc.ncbi.nlm.nih.gov/articles/PMC13417706/>
  A description that adds 20 deviations: "20 intervals with a 50-point
  non-overlapping window length".

Read as a summary:

- Wisler, A., Goffman, L., Zhang, L., & Wang, J. (2022). Influences of
  methodological decisions on assessing the spatiotemporal stability of
  speech movement sequences. *Journal of Speech, Language, and Hearing
  Research*, 65(2), 538–554. <https://doi.org/10.1044/2021_JSLHR-21-00298>
  A simulation study: fewer repetitions give a lower index, a longer
  phrase a higher one, and so does an error of about 10 ms in the cut.
- Wisler, A., Vuolo, J., & Fletcher, A. (2025). The benefits of
  robustness in measures of spatiotemporal stability: an investigation in
  childhood apraxia of speech. *Journal of Speech, Language, and Hearing
  Research*, 68(7S), 3495–3506. <https://pubmed.ncbi.nlm.nih.gov/39680792/>
  One repetition that does not belong can more than double the index.

## Not settled

- **The divisor.** `one-less` is a guess at what the laboratories do. The
  two defining papers may say.
- **Where the deviations start.** From point 20, by the reading given
  above.
- **The order.** The time first, as the laboratory the index comes from
  writes it; the other order is a setting.
- **A cubic spline.** Whether the rule should have it as a second way of
  stretching, and which spline. With many values a second the two ways
  should give nearly the same; with the 30 pictures a second of a camera
  they may not, and nothing here has measured it.
- **The limits.** 10000 points and a million are choices made here. So
  are the thousandth of its height that a record has to keep on its
  points, and the hundred-thousandth of a record's length that two
  samples have to be apart.
- **How near is right.** A thousand-millionth for a deviation, as much for
  each deviation in the index, and a thousand-millionth of the size of
  the values for a record. Both references were held against exact
  arithmetic on records made to be hard, and came far nearer than that;
  no one has proved that nothing can come further.
- **Where the marks are put.** By a person, at the fastest point of the
  first and the last opening, or where the sound starts and ends; or by a
  rule that finds one of these. Not written.
- **The longest gap.** 50 ms is a choice made here, from the 10 times a
  second the studies smooth at. Nothing has been measured with it.
- **The filter.** It comes before the cut and is not written.
- **Which signal.** The lower lip, the opening between the lips, the
  loudness of the voice: each needs its own rule for how it is taken, and
  its own evidence that it measures what the studies measured.
- **The name of this folder.** `speech/` holds one rule. It may come to
  hold a task, with its file formats, or the rule may move beside what
  uses it.
