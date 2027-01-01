# Biofeedback: reading a heart-rate sensor

**A draft, begun on 29 December 2026.** Two rules so far: how the packet of
a heart-rate sensor is read (29 December), and three measures of the
intervals it holds (30 December). A third marks the intervals that are
faults (30 December); its two numbers were decided on a trial with made-up
series and are still to be tried on recordings. A fourth, on the measures
of a recording that the third has left in several runs, was decided the
same day, with a reference and cases, and on made-up series too. All four
were tried once on a strap that day ("The first trial on a strap"). What
that trial showed led to a fifth, decided the same day: the intervals
between two marks that are close are left out as well. The five were then
held against a second recording ("The second trial on a strap"), and what
that one showed led to a sixth, decided the same day: an interval far from
the pace around it is marked as well. The same day it was decided that no
rule looks for a packet that was lost, and that one figure is kept beside
a recording instead ("The beats against the clock"). On 1 January 2027 all
of it was held against a third recording, of breathing paced at six a
minute ("The third trial on a strap"). The same day two file formats were
drafted: the protocol a session is run from, and the session as it is
saved ("The protocol file", "The session file").
Nothing that is published follows them yet. The section "Not settled" at
the end lists what can still change.

A chest strap that speaks Bluetooth's standard heart-rate service sends a
small packet about once a second: the heart rate, and the time between one
heartbeat and the next for every beat since the last packet. Those times,
beat by beat, are what heart-rate biofeedback and every measure of heart-rate
variability are worked out from, so a packet read wrongly spoils everything
after it without a sign.

What is described here decides a result, without any screen. Paths are given
from this folder, `biofeedback/` in the shared repository. Each rule has
cases in `cases/` and a reference in Python in `reference/`, written apart
from any app.

The page the three trials were run on is in
[biofeedback-web](https://github.com/Open-Tests-Project/biofeedback-web),
public since 1 January 2027. It holds copies of the cases here and is held
to them by its own tests.

## The heart-rate packet

The packet is the value of the Bluetooth characteristic "Heart Rate
Measurement" (`0x2A37`) of the "Heart Rate" service (`0x180D`): a run of
bytes, read from the first to the last. A number of two bytes has its low
byte first.

1. **The first byte holds the flags**, one in each bit. Bit 0 is the lowest.

   | Bit | Value | What it says |
   |---|---|---|
   | 0 | 1 | The heart rate is written in two bytes; when clear, in one. |
   | 1 | 2 | The sensor touches the skin. It means something only with bit 2. |
   | 2 | 4 | The sensor can tell whether it touches the skin. |
   | 3 | 8 | The energy spent is in the packet. |
   | 4 | 16 | The times between beats are in the packet. |
   | 5, 6, 7 | 32, 64, 128 | Not in use. |

2. **The heart rate** follows, in beats a minute: one byte, or two when bit 0
   is set.

3. **The contact with the skin** is one of three words:

   | Bit 2 | Bit 1 | `contact` |
   |---|---|---|
   | clear | clear or set | `not-supported`: the sensor cannot tell |
   | set | clear | `not-detected` |
   | set | set | `detected` |

4. **The energy spent** follows when bit 3 is set: two bytes, in kilojoules.
   When bit 3 is clear there is none, which is not the same as zero.

5. **The times between beats** follow when bit 4 is set: every two bytes
   that are left are one time, the oldest first, in units of 1/1024 of a
   second. A packet may have the bit set and no time in it: no beat was
   found since the last packet. When bit 4 is clear the packet has no times.

A time between beats is called an **interval** from here on. An interval in
milliseconds is its value × 125 / 128, which is the same as × 1000 / 1024 and
is exact: nothing is rounded. **What is kept is the value as sent**, in
1/1024 of a second. Milliseconds are worked out when they are needed: a
rounded interval is off by little, and a thousand of them added up are not.

### A packet that is refused

A packet that cannot be read as above is refused whole: nothing is taken
from it, not even the heart rate, because a packet that is wrong in one place
cannot be trusted in another. The bytes are kept as they came, so that
nothing is lost. The first of these that holds gives the reason:

| `refused` | When |
|---|---|
| `empty` | The packet has no byte. |
| `reserved-flags` | Bit 5, 6 or 7 is set. A later version of the service may use them for something that changes where the rest lies. |
| `cut-short` | The packet ends before the heart rate or the energy is complete, or one byte is left over where intervals are read. |
| `unexpected-bytes` | Bit 4 is clear and bytes are left after the heart rate and the energy. |

### What the rule does not do

It does not judge a value. A heart rate of 0, an interval of 0 or one of 64
seconds is given as sent. Which intervals are real heartbeats and which are
faults of the sensor is another rule, not written yet.

It does not say when a beat happened. A packet holds how long the beats were
apart and not their time of day; the packet's arrival is known to the app and
is late by an amount that changes ("The beats against the clock" says by how
much on one strap). That, too, is a rule not written yet.

### The cases

`cases/heart-rate-packet-cases.json` holds packets with what each gives. A
packet is written as its bytes in hexadecimal, two digits a byte, a space
between bytes; a packet with no byte is the empty text.

```json
{
  "name": "Three intervals, the oldest first",
  "bytes": "10 3C 00 04 01 04 FF 03",
  "gives": {
    "heartRate": 60,
    "contact": "not-supported",
    "energyExpended": null,
    "intervals": [1024, 1025, 1023],
    "intervalsMs": [1000.0, 1000.9765625, 999.0234375]
  }
}
```

A refused packet has `"refused"` with the reason in place of `"gives"`.
`intervalsMs` is exact: an implementation gives these numbers and not ones
near them.

    python3 reference/reference_heart_rate_packet.py cases/heart-rate-packet-cases.json

prints the file with every answer worked out again, which is how a new case
gets its answer. `scripts/check_cases.py` works every case out a second
time, from the words above and apart from the reference.

## Three measures of a run of intervals

How much the time between heartbeats changes from one beat to the next is
what heart-rate variability means, and three numbers for it are in nearly
every study: SDNN, RMSSD and pNN50. Each is a few sums, and each has been
written down in more than one way. This is the one way used here.

A **run** is the intervals of beats that followed one another with none left
out, the oldest first, each as sent: a whole number of 1/1024 of a second,
from 0 to 65535. A **difference** is an interval less the one before it, so
a run of *n* intervals has *n* − 1 differences.

1. **SDNN** (`sdnnMs`) is the standard deviation of the intervals, in
   milliseconds. The mean of the intervals is taken, and each interval's
   distance from it is squared. The squares are added and divided by
   *n* − 1, and the square root is taken.

2. **RMSSD** (`rmssdMs`) is the root of the mean of the squared
   differences, in milliseconds. Each difference is squared. The squares are
   added and divided by the number of differences, *n* − 1, and the square
   root is taken.

3. **The differences over 50 ms** (`differencesOver50`, "NN50" in the
   studies) is how many differences are more than 50 ms, whether the
   interval grew or shrank. In the units as sent that is a difference of 52
   or more: 51 units are 49.8 ms and 52 are 50.8, so no difference is ever
   exactly 50 ms, and a count taken on the whole numbers cannot be moved by
   rounding.

4. **pNN50** (`pnn50`) is that count as a percentage of the number of
   intervals: the count × 100 / *n*. It is divided by the intervals and not
   by the differences because the standard these measures go back to says
   so. A run has one difference fewer than it has intervals, so pNN50 never
   reaches 100: two intervals more than 50 ms apart give 50.

With *x* an interval as sent, the same in signs:

    SDNN  = 125/128 × √( Σ (xᵢ − mean)² / (n − 1) )
    RMSSD = 125/128 × √( Σ (xᵢ₊₁ − xᵢ)² / (n − 1) )
    pNN50 = 100 × (how many |xᵢ₊₁ − xᵢ| are 52 or more) / n

**A run of fewer than two intervals** has no difference and nothing that
spreads. Its three measures are none (`null`), which is not the same as 0,
and its count is 0. Two intervals or more that are all alike give 0.

**How near is right.** `differencesOver50` is a whole number and is exact.
The three measures go through sums and a square root, and the order in which
a sum is taken changes its last digits: a measure is right when it differs
from the one in the cases by less than one part in a thousand million
(10⁻⁹), and a measure written as 0 is 0.

**Which way of adding is safe.** The way the words above give is safe in
every language: the mean first, then each interval's squared distance from
it. Two shorter ways give wrong numbers without a sign, and the cases have
runs that show each:

- Adding the squares of the intervals and taking the square of their sum
  away, in floating point. Where the intervals are long and nearly alike,
  the answer is what is left between two numbers that are almost the same,
  and its digits are lost.
- Doing the same in whole numbers, as the reference does. Python's whole
  numbers have no largest size. Elsewhere the square of one interval can
  need 32 bits, and the number of intervals times the sum of the squares
  passes what a double holds exactly (2⁵³) from about 1,400 intervals of
  the largest size, and what 64 bits hold from about 46,000. No case is
  long enough for the last of these.

### What the rule does not do

It does not judge an interval. A missed beat or an extra one inside a run is
measured like any other, and one is enough to move all three numbers a long
way: in a run of seven intervals, one missed beat takes SDNN to 378 ms.
Which intervals are faults is another rule, below, and these measures are
meant for a run that has been through it.

It does not join runs. Where the connection was lost or an interval was taken
out, the run ends: the interval after the gap is not the neighbour of the one
before it, and what lies between them is not a difference from one beat to
the next. How the runs of a recording are put together is another rule,
further down ("The measures of a recording in several runs").

It does not say whether a run is long enough. Two intervals give three
numbers, and they mean next to nothing. How long a run a study needs for
each measure is for its protocol to say.

The names say more than the rule does. "NN" in SDNN and pNN50 stands for
"normal to normal", the intervals between beats that are not faults. The
names are kept because the measures are known by them; the rule measures
the run it is given.

### The cases

`cases/interval-measure-cases.json` holds runs with what each gives:

```json
{
  "name": "Three intervals, both differences over 50 ms",
  "intervals": [1024, 1076, 1024],
  "gives": {
    "sdnnMs": 29.318568357285685,
    "rmssdMs": 50.78125,
    "differencesOver50": 2,
    "pnn50": 66.66666666666667
  }
}
```

    python3 reference/reference_interval_measures.py cases/interval-measure-cases.json

prints the file with every answer worked out again, which is how a new case
gets its answer. `scripts/check_cases.py` works every case out a second
time, from the words above and apart from the reference: in fractions that
are exact, with every interval made milliseconds first and the 50 ms
compared in milliseconds.

## Intervals that are far from their neighbours

**Decided on 30 December 2026, and tried once on a strap.** The rule was
proposed that day with two things left to the project's owner, who decided
both: the share is 25 percent, and a marked interval is left out of the
measures with nothing put in its place. "What was decided" below says what
else was weighed. The two numbers of the rule come from a trial on made-up
series. One recording of a strap has been held against them since ("The
first trial on a strap"): it gave no reason to change them, and showed
where the rule fails. The section "Not settled" says what could still
change them.

A strap that misses a heartbeat sends one interval about twice as long as
the others. One that counts a beat twice sends an interval in two parts. A
heartbeat that comes early gives a short interval and then a long one. Each
of these moves every measure, and none says of itself that it is a fault.
This rule marks the intervals that lie far from the ones around them. It is
the plainest of the ways in use, and it is meant to be followed by a finer
one, which tells the kinds of fault apart.

The rule takes a run, as the measures do: intervals as sent, whole numbers
of 1/1024 of a second, the oldest first.

1. **The neighbours** of an interval are the interval itself, the two
   before it and the two after it: five in all. At either end of the run
   they are those that are there, three or four of them. In a run of one
   or two intervals they are the whole run.

2. **The middle** is the median of the neighbours: they are put in order of
   size and the one in the middle is taken. Where their number is even, the
   middle is halfway between the two in the middle, and can end in a half.

3. **An interval is marked** when it differs from the middle by more than a
   share of the middle. The share is 25 percent, unless the protocol of the
   study names another, which is a whole number of percent, 1 or more.
   Exactly 25 percent is not more than 25 percent: the interval is kept. With *x* the interval, *m* the middle and both in the
   units as sent, the interval is marked when

       | 2x − 2m | × 100  >  share × 2m

   which is whole numbers on both sides, so no rounding can move a mark.

4. **Every interval is judged against the run as sent.** A mark does not
   change the neighbours of the intervals after it.

5. **Nothing is replaced and nothing is taken away.** A marked interval
   stays in the recording with the value the sensor sent: the time it
   lasted did pass. It is left out of the measures.

**What the rule gives.** For each interval, whether it is marked. How many
are marked, and that number as a percentage of the intervals of the run,
which a report of the study has to state. And **the runs that are left**:
the intervals between one mark and the next, in their order. A marked
interval ends a run, and the interval after it begins another, so that no
difference is ever taken across a fault. Where two marks follow one another
there is no run between them.

[`reference/reference_interval_marks.py`](reference/reference_interval_marks.py)
is the rule as a program, and
[`cases/interval-mark-cases.json`](cases/interval-mark-cases.json) holds 40
runs with what the rule gives for each: "marked" for every interval,
"markedCount", "markedPercent" and "runs". The marks, their number and the
runs are exact; the percentage is right to one part in a thousand million.
The repository's check works every case out a second time, in fractions,
from the words above.

### What was decided

The project's owner decided on 30 December 2026, on the proposal and the
trial below:

- **The share is 25 percent.** Weighed against 20 and 30 with five
  neighbours. In the trial 20 percent finds more faults (both parts of a
  beat counted twice 97 times in 100, against 87) and marks real beats
  sooner, from a swing of 30 beats a minute. 30 percent marks fewer real
  beats at a swing of 40 (1.2 percent against 2.1) and finds fewer faults
  (both parts 54 times in 100).
- **A marked interval is left out, and nothing is put in its place.**
  Weighed against putting a value worked out from the neighbours there, as
  Kubios does. A value put in is a beat that nobody measured, and it would
  enter SDNN, RMSSD and pNN50 as if it were one. Left out, the run ends at
  the fault and no difference is taken across it. What this costs comes
  with a measure that needs an unbroken series; such a measure will need a
  rule of its own for the gap.
- **The neighbours are five.** This was part of the proposal and was taken
  with it: the trial's reasons are below.

A study can name another share in its protocol. It cannot, under this rule,
have a value put in the place of a marked interval.

### Why five neighbours, and why a share

During slow breathing the heart speeds up and slows down with every breath,
and that swing is what the training is for. A rule that marks it as a fault
would take out the very thing a study measures. The trial was made on
series in which the heart rate rises and falls as a pure wave, at 6 and at
4.5 breaths a minute, around 55, 65 and 80 beats a minute, with and without
faults put in.
[`reference/trial_interval_marks.py`](reference/trial_interval_marks.py)
works the three tables out again.

| Neighbours | Share | Real beats marked, with a swing of 10, 20, 30 and 40 beats a minute |
|---|---|---|
| 5 | 20 % | 0 %, 0 %, 0.6 %, 3.4 % |
| **5** | **25 %** | **0 %, 0 %, 0 %, 2.1 %** |
| 5 | 30 % | 0 %, 0 %, 0 %, 1.2 % |
| 11 | 25 % | 0 %, 3.1 %, 11.2 %, 19.8 % |

Eleven neighbours, the number the finer method takes for its median, last
about as long as one slow breath. The middle of a whole breath is far from
the breath's slowest beats, and real beats are marked from a swing of 20.
Five follow the wave. Three are too few: the two parts of a beat that was
counted twice are then never both found.

A share, and not a length of time, because a heart at 100 beats a minute
has shorter intervals and smaller changes than one at 50. One share serves
both, and it is compared in the whole numbers as sent.

With five neighbours and 25 percent, on the series of the same trial
that swing by 10 and by 20 beats a minute:

| Fault put in | Found |
|---|---|
| A missed beat: two intervals sent as one | Every time. |
| A beat counted twice: one interval sent as two, cut in the middle or at 30 percent | Both parts 87 times in 100; otherwise the shorter part only, and the longer stays in a run as if it were a beat. |
| A beat 25 or 35 percent early, the next interval longer by as much | Both intervals 60 times in 100, one of them 26, neither 14. |

### What the rule does not do

It does not find every fault, as the table shows, and it does not say which
kind a fault is. A study that needs either waits for the finer method.

It marks real beats where the swing is very wide and the heart is slow. In
the trial the first real beat is marked at a swing of 26 beats a minute
around a mean of 50, of 31 around 55 and of 37 around 60. A person who
swings that far is among those the training works best in, and the
percentage of marked intervals is how a study sees it happen.

It needs most of the neighbours to be right. Where three of the five are
faults the middle can be one of them. A strap that has come off the skin sends
many faults one after another, and this rule does not find that.

It does not judge an interval by its size alone. Five intervals of 0 one
after another are all kept: each is its own middle.

It does not work while the beats come in. An interval is judged when the
two after it are known, about two seconds later. What a live display shows
in the meantime is not written yet.

It puts nothing in the place of a marked interval. A measure that needs an
unbroken series, such as the power in a band of frequencies, needs
something there; that belongs to the rule for such a measure.

## Intervals that are far from the pace around them

**Decided on 30 December 2026.** The rule was proposed that day, after the
second trial on a strap, with two things left to the project's owner, who
decided both: it is taken, and the spreads are two. It rests on two
recordings of one person and on made-up series, and "Not settled" says
what could still change it.

The rule on faults holds an interval against the middle of five
neighbours. Where three of the five are faults it sees nothing. A strap
off the skin sends just that: intervals of many seconds one after the
other, or several short ones in a row. In the second trial intervals of
3, 5 and 11 seconds were not marked, and three short ones in a row were
never found.

This rule holds every interval against more of what is around it.

1. **The pace.** The neighbours of an interval are here the interval
   itself, the ten before it and the ten after it in the run as sent: 21,
   or those that are there at an end of the run. Their middle is taken as
   in the rule on faults.
2. **The spread.** The interval itself, the 45 before it and the 45
   after it, 91 or those that are there, are put in order of length. With
   n of them, the spread is the one at place 3n ÷ 4 less the one at place
   n ÷ 4, the places counted from 0 and each division rounded down: how
   wide the middle half of them is.
3. **The mark.** An interval is marked when it differs from the middle of
   the pace by more than a share of that middle, 25 percent, **and** by
   more than so many times the spread, twice. In whole numbers, with x the
   interval, 2m twice the middle and s the spread:
   |2x − 2m| × 100 > share × 2m, and |2x − 2m| > 2 × spreads × s. With the
   rule's own numbers that is |2x − 2m| × 100 > 25 × 2m and
   |2x − 2m| > 4 × s.

An interval is marked when this rule or the rule on faults marks it. A
mark is a mark whichever gave it: it is left out of the measures, and the
rule on marks that are close counts it. Every interval is judged against
the run as sent, as in the rule on faults.

The share is the one of the rule on faults, and a protocol that names
another names it for both. **The spreads** are two unless the protocol
names another number: a whole number, 1 or more.

**What the rule gives.** For every interval whether this rule marks it
(`farFromPace`), and then what the two rules give together: whether the
interval is marked (`marked`), how many are (`markedCount`), that as a
percentage of the intervals of the run (`markedPercent`), and the runs
left between one mark and the next (`runs`).
[`reference/reference_pace_marks.py`](reference/reference_pace_marks.py)
is the rule in Python.

### Why the spread

Without the second half of step 3 the rule would take real beats from the
people this project is for. In slow breathing the heart rate swings, and
the middle of 21 beats, which is two breaths, lies in the middle of the
swing: the slowest and the fastest beats of every breath are far from it.
The spread is wide exactly there, and narrow where the heart is steady.

Real beats left out, in percent, where nothing is wrong: a heart rate that
is a pure wave, by its swing in beats a minute, after this rule and the
rule on marks that are close.

| | 20 | 30 | 40 | 50 | 60 |
|---|---|---|---|---|---|
| The rules as they are | 0.0 | 0.0 | 2.2 | 5.9 | 8.4 |
| And the pace at 25 percent, no spread | 3.9 | 22.2 | 43.4 | 54.0 | 70.0 |
| And the pace at 50 percent, no spread | 0.0 | 1.2 | 10.3 | 20.4 | 23.5 |
| And the pace at 25 percent and one spread | 3.8 | 14.3 | 18.0 | 20.6 | 21.2 |
| **And the pace at 25 percent and two spreads, the rule** | **0.0** | **0.0** | **2.2** | **5.9** | **8.7** |
| And the pace at 25 percent and three spreads | 0.0 | 0.0 | 2.2 | 5.9 | 8.4 |

With two spreads the wave costs what it cost before. One place is left
where it costs more: where slow breathing begins. For the first breaths
the 91 neighbours are still mostly from before, and the spread is narrow.
In a made-up series that goes from a swing of 4 to a swing of 30 at once,
two spreads mark 4 real beats of some 700, and 7 where it goes to 40;
three spreads mark none. A heart that speeds up by 60 beats a minute, at
once or within half a minute, has no beat marked by any of them: the
middle of 21 follows a step.

### What it finds

Made-up series, five minutes each, 120 in a row, with the strap taken off
the skin twice: a few beats seen in two parts, then the beats that were
not seen sent as intervals of many seconds, then a few seen in two parts
again. Every interval sent is made of the beats it covers, so that they
still add up to the time that went by, as those of the strap in the
second trial did. After each way of marking comes the rule on marks that
are close.

| | Faults still measured | Real beats lost | SDNN, the middle (9 series in 10) | RMSSD, the middle (9 series in 10) |
|---|---|---|---|---|
| The rules as they are | 30.9 % | 0.02 % | +44.6 % (337.8) | +26.8 % (126.0) |
| And limits of 300 and 2000 ms | 29.2 % | 0.02 % | +41.3 % (281.6) | +25.0 % (89.5) |
| And the pace at 50 percent, no spread | 13.8 % | 0.09 % | +18.2 % (95.5) | +18.6 % (48.7) |
| **And the pace at 25 percent and two spreads, the rule** | **4.2 %** | **0.11 %** | **+0.9 % (10.5)** | **+0.9 % (16.6)** |
| And the pace at 25 percent and three spreads | 12.8 % | 0.05 % | +3.4 % (37.9) | +4.5 % (31.0) |

The same with the four disturbed stretches of the trial of the marks that
are close:

| | Faults still measured | Real beats lost | SDNN, the middle (9 series in 10) | RMSSD, the middle (9 series in 10) |
|---|---|---|---|---|
| The rules as they are | 10.4 % | 1.58 % | +5.7 % (54.6) | +7.6 % (38.2) |
| **And the pace at 25 percent and two spreads, the rule** | **7.6 %** | **1.61 %** | **+2.1 % (19.0)** | **+3.4 % (21.6)** |
| And the pace at 25 percent and three spreads | 8.4 % | 1.60 % | +3.4 % (19.0) | +4.9 % (24.7) |

### Where it sees less: slow breathing with a wide swing

What keeps the rule from the real beats of a wide swing keeps it from
short faults there too. The series above are at rest or swing by 16 beats
a minute at most. The same strap off the skin, in slow breathing by its
swing, 120 series a row: faults still measured, and RMSSD in the middle
of the series.

| | Swing 16 | Swing 30 | Swing 40 |
|---|---|---|---|
| The rules as they are | 30.2 %, +18.6 % | 27.2 %, +6.8 % | 20.9 %, +0.7 % |
| And the pace at 25 percent, no spread | 0.4 %, −0.1 % | 0.8 %, −9.6 % | 0.3 %, −30.7 % |
| **And the pace at 25 percent and two spreads, the rule** | **5.1 %, +2.3 %** | **26.1 %, +5.9 %** | **20.2 %, +0.3 %** |
| And the pace at 25 percent and three spreads | 23.8 %, +16.5 % | 26.5 %, +5.9 % | 20.2 %, +0.4 % |

At a swing of 16 the rule does most of what it does at rest, and three
spreads do little. At 30 and 40 it finds the intervals of many seconds and
hardly a short one: a short fault is no further from the pace than the
fastest real beat. Without the spread it would find them all and take a
quarter and more of the real beats with them (24.6 % at 30, 38.5 % at 40).
The measures are off by less there than at rest, the swing being most of
what they measure.

### On the two recordings

In the second an interval is taken for a fault as that section says, by its length; 44
were.

| | Marked | Of the 44 faults | SDNN | RMSSD |
|---|---|---|---|---|
| Second trial, the rules as they are | 33 | 28 marked, 3 still measured | 48.2 ms | 28.5 ms |
| Second trial, with this rule | 48 | 43 marked, none still measured | 41.4 ms | 20.5 ms |
| Its six minutes before the strap was touched | | | 43.2 ms | 19.3 ms |

Each of the 15 intervals this rule adds there is one of the 44 faults:
four long ones, the three of many seconds among them, and eleven short
ones in bursts. In the 1,192 beats of the two recordings before a strap
was touched, sitting, walking and breathing slowly, it marks nothing. In the disturbed end of the first recording it
marks two faults more, both in the burst the rule on marks that are close
already takes, and the measures stay what they were.

### What else was weighed

- **Limits on what an interval can be**, which is what the second trial
  first suggested: shorter than 300 ms or longer than 2000 ms is a fault
  whatever its neighbours. They cost next to nothing and find little
  (29.2 % of the faults still measured, from 30.9 %): of the faults a
  strap off the skin makes, most are inside them. On the two
  recordings they change no measure. They are not proposed. A study that
  wants them loses nothing by them.
- **A packet that says a heart rate of 0.** The strap sent such packets
  while it was off the skin, and two of the three long intervals that
  were not marked came in one. The third came with a heart rate of 77. It
  is not proposed.
- **The pace over 11 or 41 neighbours, the spread over 51.** Over 11 the
  rule leaves 15.5 % of the faults measured with the strap off the skin,
  against 4.2 %: a row of faults is a large part of eleven. With the
  spread over 51 it leaves 9.9 %, the faults being a larger part of 51
  than of 91. Over 41 it does much as it does here (2.6 %).
- **Three spreads.** No real beat is marked where slow breathing begins,
  and more faults stay: 12.8 % against 4.2 % with the strap off the skin,
  and one series in ten with an SDNN off by more than 38 percent against
  10; at a swing of 16, 23.8 % against 5.1 %.
  On the two recordings two and three give the same measures.

### What the rule does not do

It does not find a beat placed a little early or late: that is under any
share.

It sees less where much is wrong. The spread is of 91 neighbours, and
where more than a quarter of them are faults it is as wide as the faults
are, and nothing is far by twice of it. That is a stretch for the
percentage left out to say.

It marks a few real beats where a wide slow breathing begins, and in a
wide slow breathing it finds few of the short faults, both as said above.

It needs a run of some length. In a run of twenty intervals the spread is
taken of them all, and a few faults make it wide.

### The cases

`cases/pace-mark-cases.json` holds runs with what the two rules give for
each: `farFromPace`, and `marked`, `markedCount`, `markedPercent` and
`runs` for the marks of both. Among them: three intervals of many seconds
in a row, which the rule on faults does not see; three in a row exactly 25
percent from the pace and one unit more; three in a row at twice the
spread and one unit more; slow breathing with nothing wrong; slow
breathing that begins; a heart that changes its pace at once. A case that
has `share` or `spreads` names the protocol's own; one without them has
the rule's 25 and 2.

    python3 reference/reference_pace_marks.py cases/pace-mark-cases.json

prints the file with every answer worked out again. `scripts/check_cases.py`
works every case out a second time, apart from the reference: the middle
of the pace as an exact fraction, and the two ends of the spread found
without putting the neighbours in order.

It is not the method of Lipponen and Tarvainen named below, which also
works with a spread taken over 91 beats: that method looks at the
differences between one interval and the next, and tells kinds of fault
apart.

## Intervals between two marks that are close

**Decided on 30 December 2026.** The rule was proposed that day, after the
first trial on a strap, with two things left to the project's owner, who
decided both: the number is seven, and nothing more than this is left out
("What else was weighed"). The number comes from one recording and from
made-up series, and "Not settled" says what could still change it.

The rule on faults judges an interval against the middle of five
neighbours. Where a strap loses the skin, three faults or more come in a
row, and the middle of five is itself a fault: some faults are not marked,
and real beats beside them are. The first trial on a strap showed it. Such
a place can be known by what the rule does find there: marks close to each
other.

1. The intervals of a run as sent are marked as above: by the rule on
   faults and by the rule on the pace.

2. Where two marked intervals of that run have **fewer than seven**
   intervals between them that are not marked, and at least one, those
   between are **left out** as well.

3. An interval that is left out is treated as a marked one is: it is in no
   measure, nothing is put in its place, and the run ends there.

What is between two marks is judged once, on the marks as the two rules
give them. An interval left out in this way is not a mark: it
brings no other interval with it. Three marks in a row, each fewer than
seven from the next, leave out all that lies between the first and the
last.

Nothing is judged across the end of a run as sent: a mark before a lost
connection and a mark after it are not two marks that are close.

**The number** is seven unless the protocol names another: a whole number
of intervals, 1 or more. With 1 nothing is ever left out between two
marks, since fewer than one and at least one cannot both hold.

**What the rule gives.** The marks stay what they were (`marked`,
`markedCount`): they say what the two rules that mark found.
Beside them, for every interval whether it is left out, marked or between
(`leftOut`), how many are (`leftOutCount`), that as a percentage of the
intervals of the run (`leftOutPercent`), and the runs that are left
(`runs`), which are what the measures take.
[`reference/reference_close_marks.py`](reference/reference_close_marks.py)
is the rule in Python.

### Why seven

The number was chosen before there was a rule on the pace: in the tables
of this section the marks are those of the rule on faults alone. The
trial made 240 series of five minutes for each row below and disturbed
them the way a strap that does not see well might: for a stretch of 4 to
12 beats, a beat is not seen one time in three, and beats are seen that
were not there. Single faults were put in besides, in 1 beat of 100. "The
middle" is the error in the middle of the series; in brackets, the size 9
series in 10 stay within.

With four such stretches in five minutes (8 intervals in 100 are faults):

| Left out between marks nearer than | Faults still measured | Real beats lost | SDNN | RMSSD |
|---|---|---|---|---|
| nothing: the rule on faults alone | 25.3 % | 0.3 % | +25.1 % (181) | +14.2 % (53) |
| 3 | 15.1 % | 0.8 % | +13.4 % (98) | +13.0 % (46) |
| 5 | 12.7 % | 1.3 % | +7.9 % (83) | +11.4 % (41) |
| **7** | **12.0 %** | **1.6 %** | **+6.9 % (82)** | **+10.4 % (40)** |
| 10 | 11.5 % | 2.8 % | +6.4 % (84) | +10.0 % (41) |
| 15 | 10.4 % | 6.2 % | +6.2 % (80) | +8.3 % (39) |

With one stretch (3 intervals in 100 are faults) seven takes the faults
still measured from 19.8 % to 11.0 %, SDNN from +5.2 % (54) to +0.9 % (22)
and RMSSD from +2.6 % (16) to +1.9 % (14), and 0.4 % of the real beats are
lost.

Past five the gain is small, and past seven the cost rises where nothing
is wrong. A heart rate that is a pure wave with a very wide swing has real
beats marked once in every breath, and a number as large as a breath is
long in beats leaves out everything between. Real beats left out, of all,
by the swing in beats a minute:

| Nearer than | 30 | 40 | 50 | 60 |
|---|---|---|---|---|
| nothing: the rule on faults alone | 0 | 2.1 % | 5.5 % | 8.2 % |
| 5 | 0 | 2.2 % | 5.6 % | 8.2 % |
| **7** | **0** | **2.2 %** | **5.9 %** | **8.4 %** |
| 10 | 0 | 12.7 % | 23.1 % | 28.3 % |
| 15 | 0 | 12.7 % | 35.9 % | 53.5 % |

On the recording of the first trial, the second connection of 381
intervals, held against the faults as read by eye:

| Nearer than | Left out | Faults still measured | Real beats lost | SDNN | RMSSD |
|---|---|---|---|---|---|
| nothing: the rule on faults alone | 17 | 7 | 2 | 71.6 ms | 23.5 ms |
| 5 | 23 | 5 | 6 | 70.3 ms | 23.5 ms |
| **7** | **35** | **2** | **15** | **63.5 ms** | **19.1 ms** |
| 10 | 43 | 2 | 23 | 64.0 ms | 19.3 ms |
| the marks set right by eye | 22 | 0 | 0 | 64.1 ms | 13.7 ms |

Seven is the smallest number that takes the burst of that recording, whose
three faults had six intervals between two marks, and the largest before
the cost rises on the pure wave. It is one recording and a guess at how a
strap fails: the number is the least sure thing in this rule. The two
faults seven leaves there are the pair around a beat placed early, which
no number of this rule reaches.
[`reference/trial_close_marks.py`](reference/trial_close_marks.py) works
the tables on made-up series out again.

### What else was weighed

- **Leaving out more around a group of marks**: one or two intervals
  before the first mark of a group and after the last. Most of what the
  rule leaves is there: with four stretches, 653 of the 765 faults still
  measured lie within three intervals of one that was left out. Tried on
  the same series, one interval more on each side takes RMSSD from +10.4 %
  to +3.5 % and loses 4.5 % of the real beats, two take it to +2.3 % and
  lose 7.7 %. It was not taken: it also takes real beats around every
  beat that was counted twice, which is two marks side by side and not a
  strap that lost the skin, and on the recording of the first trial it
  would have found nothing more.
- **A share of marks in a window**, as programs that give a percentage of
  corrected beats do. It needs two numbers, the window and the share, and
  says a stretch is bad without saying which intervals of it are left out.
- **The rule on faults a second time**, on every run the marks left. On
  the made-up series it finds few faults more (23.1 % still measured, from
  25.3 %) and they are the ones that weigh: RMSSD goes from +14.2 % to
  +6.9 %, and with seven after it to +4.8 %, SDNN to +3.1 %, with no more
  real beats lost. It was not taken. On the recording of the first trial
  it found nothing more. Where nothing is wrong it takes real beats: on
  the pure wave with a swing of 40 it leaves out 4.6 % of them where the
  rule alone marks 2.1 %, and with seven after it 11.3 %. And it would
  change the rule that was decided, in which every interval is judged
  against the run as sent. It can be taken up again when there are more
  recordings.

### What the rule does not do

It does not find a fault that stands alone and was not marked, such as a
beat placed a little early.

It does not find a fault at the edge of a group of marks, before the first
or after the last.

It does not say that a recording is unfit. `leftOutPercent` is there for a
study to report and to set its own limit on.

### The cases

`cases/close-mark-cases.json` holds runs with what is left out of each:

```json
{
  "name": "One interval between two marks is left out",
  "intervals": [1024, 1024, 1024, 1024, 1024, 2048, 1024, 2048, 1024, 1024, 1024, 1024, 1024],
  "gives": {
    "marked": [false, false, false, false, false, true, false, true, false, false, false, false, false],
    "markedCount": 2,
    "leftOut": [false, false, false, false, false, true, true, true, false, false, false, false, false],
    "leftOutCount": 3,
    "leftOutPercent": 23.076923076923077,
    "runs": [
      [1024, 1024, 1024, 1024, 1024],
      [1024, 1024, 1024, 1024, 1024]
    ]
  }
}
```

A case that has `share`, `spreads` or `nearerThan` names the protocol's
own; one without them has the rules' 25, 2 and 7. The file is version 2
of its format: in version 1 the marks were those of the rule on faults
alone.

    python3 reference/reference_close_marks.py cases/close-mark-cases.json

prints the file with every answer worked out again. `scripts/check_cases.py`
works every case out a second time, apart from the reference: every
interval that is not marked looks for the nearest mark before it and the
nearest after it, and is left out when it has both and fewer than the
number lie between them.

## The measures of a recording in several runs

**Decided on 30 December 2026, and tried once on a strap** ("The first
trial on a strap"). The
project's owner took the proposal as it stood, and of the three numbers
pNN50 could be divided by, the third: the differences and one more. What
was weighed is below.

The rule on faults leaves a recording in runs, and the three measures are
written for one run. This rule says what they are for a recording of
several.

It takes the runs of a recording in their order, each the intervals as
sent. How they came to be runs is not its matter: an interval was marked
or left out, or the connection was lost. A run can hold one interval.

1. **The intervals** of the recording are those of all its runs, *N* of
   them. **The differences** are those inside each run: none is taken from
   the last interval of a run to the first of the next. A recording of *N*
   intervals in *R* runs has *N* − *R* differences.

2. **SDNN** is taken over all the intervals together, as for one run: the
   mean of all of them, each interval's squared distance from it, the
   squares added and divided by *N* − 1, and the square root. The order of
   the intervals does not matter to it, so what was left out leaves no
   seam.

3. **RMSSD** is taken over all the differences: each is squared, the
   squares are added and divided by their number, *N* − *R*, and the square
   root is taken.

4. **The differences over 50 ms** are counted among those differences.

5. **pNN50** (`pnn50`) is that count as a percentage of the number of
   differences and one more: the count × 100 / (*N* − *R* + 1). For a
   recording in one run that is the number of its intervals, and the rule
   for one run is unchanged.

With *x* an interval as sent, and the sums of the differences taken inside
the runs only, the same in signs:

    SDNN  = 125/128 × √( Σ (xᵢ − mean)² / (N − 1) )
    RMSSD = 125/128 × √( Σ (xᵢ₊₁ − xᵢ)² / (N − R) )
    pNN50 = 100 × (how many |xᵢ₊₁ − xᵢ| are 52 or more) / (N − R + 1)

**A run of no interval** counts for nothing: it is not one of the *R* runs.

**None and 0.** SDNN is none with fewer than two intervals. RMSSD and pNN50
are none where there is no difference, and the count is then 0: two runs of
one interval each have an SDNN and nothing else.

**One run gives what it gave.** A recording in one run has exactly the
measures of that run by the rule for one run.

**What the rule gives.** The four numbers (`sdnnMs`, `rmssdMs`,
`differencesOver50`, `pnn50`), and with them how many intervals,
differences and runs they were taken from (`intervals`, `differences`,
`runs`), which a report of the study has to state beside the percentage of
marked intervals.

**How near is right, and which way of adding is safe**, are as for one
run: the counts are exact, a measure is right to one part in a thousand
million, and the mean is taken first.
[`reference/reference_recording_measures.py`](reference/reference_recording_measures.py)
is the rule in Python.

### What pNN50 is divided by

The rule for one run divides by the number of intervals, because the
standard says "divided by the total number of all NN intervals". A run has
one difference fewer than it has intervals, and a recording in *R* runs has
*R* fewer. Three ways to carry the rule over:

- **By the intervals**, *N*. The standard's words, read as they stand.
  Every break takes a difference away and leaves the divisor, so pNN50
  falls as the faults become more.
- **By the differences**, *N* − *R*. What Kubios's formula does for one
  run. It would change the rule for one run, which is decided, and every
  pNN50 among its cases.
- **By the differences and one more**, *N* − *R* + 1. For one run this is
  the number of intervals, so nothing that is decided changes; and a break
  takes one from the count's reach and one from the divisor.

The trial made 480 series of five minutes, at rest and breathing slowly,
with a pNN50 from 1 to 58, and put faults into them: a missed beat, a beat
counted twice and an early beat by turns, in 1, 2 and 5 beats of 100. With
every fault known exactly, so that only the way of dividing is tried, pNN50
was off by this many points in the middle of the series (in brackets, the
size 9 series in 10 stayed within):

| Divided by | Faults in 1 beat of 100 | In 2 | In 5 |
|---|---|---|---|
| The intervals | −0.2 (0.9) | −0.5 (1.6) | −1.4 (3.4) |
| The differences | +0.1 (0.7) | 0.0 (0.9) | +0.1 (1.5) |
| **The differences and one more** | **0.0 (0.6)** | **0.0 (0.9)** | **0.0 (1.5)** |

The third was taken. It is the only one of the three that neither changes
what was decided before nor leans one way. It is this project's own
reading: it is not taken from a paper or a program, and whether one states
it was not looked for. A study that compares its pNN50 with one from
another program has to say how each was divided. With few breaks the three are close: 300 intervals in six runs
with 60 differences over 50 ms give 20.0, 20.4 and 20.3.

### Why the runs are not joined

The other way to leave a fault out is to take it away and put the rest
together, as if the interval after it had followed the one before. SDNN is
the same either way. RMSSD is not: the two intervals that are joined were
not neighbours, and their difference is larger than a real one. In the same
trial, every fault known:

| | Faults in 1 beat of 100 | In 2 | In 5 |
|---|---|---|---|
| SDNN, either way | 0.0 % (0.7) | 0.0 % (0.9) | −0.1 % (1.7) |
| RMSSD, the rest joined | +0.8 % (2.6) | +1.6 % (4.7) | +3.6 % (11.5) |
| **RMSSD, in runs** | **+0.1 % (0.9)** | **0.0 % (1.2)** | **0.0 % (2.3)** |

### What the faults that are not found do

The tables above are for faults that are all known. The rule on faults
does not find them all: in the trial it marked 92 intervals of 100 that
were faults, and next to no real beat. What is left moves the measures
more than the way of putting the runs together does:

| | Faults in 1 beat of 100 | In 2 | In 5 |
|---|---|---|---|
| SDNN, as sent, no rule at all | +116 % | +185 % | +321 % |
| SDNN, in runs | +0.3 % (6.8) | +0.9 % (17.7) | +5.4 % (34.1) |
| RMSSD, the rest joined | +1.8 % (13.7) | +7.1 % (20.9) | +21.4 % (44.6) |
| RMSSD, in runs | +0.5 % (5.3) | +2.1 % (12.5) | +8.6 % (31.4) |

It marked every missed beat, 98 of 100 parts of a beat counted twice, and
79 of 100 intervals of an early beat: nine in ten of the intervals it did
not mark were of early beats, the hardest for it (see the table of the rule
on faults). The measures of a recording with many marks are not to be
trusted because the marks were left out: where many were found, some were
not.
[`reference/trial_runs_together.py`](reference/trial_runs_together.py)
works the tables out again.

### What the rule does not do

It does not know how much time lies between two runs, and does not need to
for these three measures.

It does not serve a measure that needs an unbroken series, such as the
power in a band of frequencies.

It does not say how many intervals or how many marks make a recording fit
to be measured. The last table is a first look at that, on made-up series.

It does not find the breaks. A marked interval is one, and the end of a
connection another. A packet lost while the connection held is not one:
no rule looks for it ("The beats against the clock").

### The cases

`cases/recording-measure-cases.json` holds recordings with what each gives:

```json
{
  "name": "A step of more than 50 ms across a break is not counted",
  "runs": [
    [1000, 1010],
    [1100, 1110]
  ],
  "gives": {
    "sdnnMs": 56.663070265394566,
    "rmssdMs": 9.765625,
    "differencesOver50": 0,
    "pnn50": 0.0,
    "intervals": 4,
    "differences": 2,
    "runs": 2
  }
}
```

    python3 reference/reference_recording_measures.py cases/recording-measure-cases.json

prints the file with every answer worked out again. `scripts/check_cases.py`
works every case out a second time, apart from the reference: in fractions
that are exact, with the recording as one row of intervals and a word on
where each run starts. It also holds a recording in one run against the
rule for one run, and every run of `cases/interval-measure-cases.json`,
taken as a recording, against what is written for it there.

## The beats against the clock

**Decided on 30 December 2026**, by the project's owner, on a proposal made
after the two trials on a strap: **no rule looks for a packet that was
lost** while the connection held, and one figure is kept beside every
recording instead, which shows whether many were.

A lost connection is known, and ends a run. A packet lost while the
connection holds is another matter: the intervals before it and after it
come one after the other as if they were neighbours, and nothing marks the
place.

### The figure

For one connection, take the packets that hold at least one interval, in
the order they came.

1. **The clock** is the time from the arrival of the first of them to the
   arrival of the last, in milliseconds, on the clock of the device that
   received them.
2. **The beats** are the intervals of all of them but the first, added up,
   in milliseconds: the units × 1000 / 1024.

The intervals of the first packet ended before it came, and are not set
against the time since. A packet with no interval in it is not counted,
wherever it comes: before the first beat and after the last nothing
accounts for the time, and in between the next interval does. A packet
that was refused holds no interval for this figure: what it held is
missing from the beats, which is what the figure is there to show.

A connection in which fewer than two packets hold an interval has no
figure. For a recording of several connections the clocks are added up and
the beats are added up, over the connections that have a figure; the time
between two connections is in neither. A recording in which no connection
has one has none, which is not the same as 0.

The two are given side by side. No number says how far apart they may be.
The figure changes no measure and ends no run.

### What it shows

With nothing lost the two are not the same. A strap sends a beat some time
after it ended, and that time is not the same at the first packet as at
the last. In the three connections of the two trials:

| Connection | Packets | Clock | Beats | Clock less beats |
|---|---|---|---|---|
| First trial, the first | 426 | 425.12 s | 425.08 s | +0.04 s |
| First trial, the second | 304 | 303.35 s | 302.55 s | +0.80 s |
| Second trial | 585 | 582.28 s | 582.88 s | −0.60 s |

The faults did not move it: in the second trial the strap was off the skin
for a minute and a half, and sent long intervals for the time it saw no
beat in.

How far it moves of itself was looked at in the part of each connection
before its first mark, 1,016 packets in all, where none shows as lost. The
figure was taken of every stretch of 30, of 60, of 120 and of 300 packets
in them. Nine stretches in ten have clock and beats within 0.9 s of each
other, whatever the length; the furthest have the beats 2.2 s behind the
clock, and 1.8 s ahead of it. What differs is the two ends of a stretch,
not how long it is.

A lost packet holds about a second of beats. One lost packet cannot be seen
in the figure, nor two. Ten put the beats ten seconds behind the clock.

### Why no rule looks for a lost packet

**No packet shows as lost in the two trials.** 1,315 packets in 22
minutes, in three connections, the strap disturbed in two of them. A lost
packet leaves every packet after it further behind the clock for good, by
the beats it held, which is 0.8 s for the middle one of these packets. At
the end of each connection the least that 30 packets were behind is no
more than 0.2 s above what it was at the beginning, and nowhere is it more
than about half a second above the least before it.

**The time between two packets does not tell.** More than thirty times in
the two trials a packet came a second late with the next right behind it,
and nothing was missing.

**The beats falling behind the clock, packet by packet, does not tell one
lost packet.** A lost packet puts every packet after it about a second
further behind: its arrival since the first packet, less what the
intervals since add up to. But a packet is behind already, and by an
amount that moves: by the beat that was in progress when it was sent, up
to a whole interval; by a second more when it comes late; and the least
that 30 packets in a row were behind moved by 0.4 to 0.6 s within the
quiet part of each connection. A test was tried on those quiet parts that
holds every packet against the least any packet before it was behind, and
allows it the interval that was in progress. Of 1,010 packets it takes 42
for a loss with half a second more allowed, 6 with a second, and 1 with a
second and a half, where one lost packet is mostly under what is allowed.

**What one costs unnoticed is small.** On made-up series of five minutes,
sent as a strap sends them, packets were taken out, and what was left
measured two ways: with the intervals on either side joined as if nothing
were missing, and with the run ended exactly there, which is what a rule
that found every lost packet would give (`reference/trial_lost_packets.py`).
RMSSD against the true one, the middle of 120 series, and in brackets what
nine series in ten are within:

| Packets lost in five minutes | At rest, unnoticed | At rest, run ended there | Breathing slowly, unnoticed | Breathing slowly, run ended there |
|---|---|---|---|---|
| 1 | +0.1 % (0.5) | +0.1 % (0.4) | +0.3 % (0.8) | −0.0 % (0.4) |
| 3 | +0.3 % (0.8) | +0.2 % (0.7) | +0.9 % (1.8) | +0.0 % (0.7) |
| 10 | +0.7 % (2.2) | +0.0 % (1.5) | +3.2 % (4.9) | −0.1 % (1.4) |
| 30 | +1.8 % (4.4) | +0.1 % (2.7) | +9.5 % (13.5) | −0.5 % (2.2) |
| 5 in a row | +0.2 % (0.8) | +0.0 % (0.7) | +0.5 % (2.5) | +0.1 % (0.5) |
| 5 in a row, three times | +0.2 % (1.5) | −0.1 % (1.6) | +2.6 % (6.3) | −0.0 % (0.8) |

Breathing slowly is six breaths a minute with a swing of 16 and of 30
beats a minute. SDNN is within 0.2 % in the middle of the series in every
line, either way: it takes no difference. pNN50 is within 0.6 points,
but for 30 lost while breathing slowly, +2.2. What an unnoticed loss adds
is one difference taken across a gap, and in slow breathing the heart
moves more in the second that is missing than from one beat to the next.
These are made-up series: they say what a loss costs, and nothing on how
often a strap loses a packet.

**It is not expected of the connection.** By one account of those who
build such devices, every packet sent over a Bluetooth Low Energy
connection is acknowledged and sent again until it is, and what can still
drop one is the program at either end when it has more than it can hold.
A strap sends one small packet a second. The specification was not read
for this ("Where this comes from").

### What else was weighed

- **A rule that ends a run where the beats fall several seconds behind the
  clock and stay there.** It would find several packets lost in a row and
  nothing less, and five lost in a row cost RMSSD +0.2 % at rest and
  +0.5 % breathing slowly. It needs a number of seconds, and the figure
  says the same without one.
- **Ending the run at every long wait between two packets.** It would
  have ended more than thirty runs in the two trials where nothing was
  missing.

### What it does not do

It does not say that a packet was lost, nor where. A study that sees the
beats far behind the clock looks at the recording.

It does not see a packet lost before the first that holds an interval or
after the last.

It does not say when a beat happened. Inside a run a beat is placed by
adding up the intervals before it. The arrival of its packet places it
only to a second or two, as the numbers above say, and how a run is set
on the clock is still a rule not written.

### The cases

`cases/beats-against-clock-cases.json` holds recordings with what each
gives:

```json
{
  "name": "A packet that was lost: the beats are a second behind the clock",
  "connections": [
    [
      {"atMs": 0, "intervals": [1024]},
      {"atMs": 1000, "intervals": [1024]},
      {"atMs": 3000, "intervals": [1024]},
      {"atMs": 4000, "intervals": [1024]}
    ]
  ],
  "gives": {
    "clockMs": 4000,
    "beatsMs": 3000.0
  }
}
```

`atMs` is when a packet arrived, in milliseconds, and need not be a whole
number.

    python3 reference/reference_beats_against_clock.py cases/beats-against-clock-cases.json

prints the file with every answer worked out again. `scripts/check_cases.py`
works every case out a second time, apart from the reference: in fractions
that are exact, with all the intervals of a connection in one row and the
two figures as what lies between two places in it.

## The protocol file

**A draft of 1 January 2027, and a first proposal.** The paced-breathing
page of biofeedback-web runs its sessions from one.
A protocol file says what a session is made of, so that two people who run
the same file run the same session, and a saved session can say which file
it was run from. It is a JSON file, as a test file is for the other tests
of this repository; its shape is in `schema/biofeedback-protocol.schema.json`.

| Field | What it holds |
|---|---|
| `format`, `formatVersion` | `open-tests/biofeedback-protocol` and 1 |
| `id`, `version` | The protocol's id, the same everywhere, and its version, which changes whenever a protocol that has collected data changes |
| `name` | Its name, by language; at least one |
| `license`, `sources` | The licence of the file, and where its numbers come from |
| `condition` | What the person is given. `pacer-only`: the pacer, and nothing of their own heart while a block runs. Version 1 has no other |
| `bodyPosition` | The position the person is asked to keep: `sitting`, `reclining`, `lying` or `standing` |
| `sessionsPrescribed` | How many sessions the protocol asks of one person, 1 to 1000; left out or `null` when it names no number |
| `faults` | The three numbers of the rules above: `share`, `spreads` and `nearerThan`. All three are written in every file; the rules' own are 25, 2 and 7 |
| `blocks` | What a session is made of, in order; 1 to 100 |

A **block** has an `id`, which no other block of the protocol has; a
`kind`; how long it lasts in `seconds`, 10 to 3600; and, when the
researcher wants one, a `label` of their own words (reading aloud, after
the task), which changes nothing of what is shown or measured. There are
two kinds. In a `rest` the heart is recorded and nothing is shown to
follow. In a `paced` block a pacer is shown and the heart is recorded.

A paced block has a `pacer`: how long a breath in lasts (`inMs`) and a
breath out (`outMs`), each 1000 to 30000 milliseconds, and how the pace is
`given`. A breath is a breath in and a breath out, one after the other
with no pause, and the block begins with a breath in. Version 1 has one
way of giving the pace, `sight`: a shape that grows for the breath in and
shrinks for the breath out at a steady speed. A block that ends in the
middle of a breath is accepted, and the pacer stops there; a block shorter
than one breath is not.

Nothing is given a value when it is left out, but for `sessionsPrescribed`
and a `label`, which say by their absence that there is none. A field the
format does not name is allowed and ignored. A whole number may be written
with a fraction of zero.

`definitions/paced-breathing-six.json` is the project's first protocol:
the pace decided on 30 December 2026, a paced block of five minutes, five
seconds in and five out, sitting, and, decided on 1 January 2027, **a rest
of five minutes before it and one after it**. The rests are there so that
the heart under the pace can be held against the same person's heart
without it, in the same session and the same chair. Five minutes is the
length the standard of 1996 asks of a short recording, and the three blocks
are of one length so that their measures can be compared: SDNN grows with
the length of what it is taken over. The version with the paced block alone was 0.1.0;
this one is 0.2.0.

`examples/` has three more, written as examples: a rest before and
after the paced block with a breath out longer than the breath in, a paced
block alone, and one short enough for its saved session to be read by eye.

### What is not in it yet

- **Feedback.** The variable the person would be shown, the window it is
  taken over, and a condition in which what is shown is not their own are
  the next stage of the work and are not in version 1. A protocol with
  them is another `condition`, and a file that names one this version does
  not have is refused, not run as if it were `pacer-only`.
- **Sound.** The decision of 30 December 2026 is that a protocol says
  whether the pace is given by sight, by sound or by both. No pacer by
  sound is described yet, so `sight` is the only value; a file that asks
  for `sound` is refused.
- **The shape of the pacer**, its smallest size, and whether the speed is
  steady or eases in and out. The first pacer is a circle at a steady
  speed that shrinks to three tenths of its size; those are the app's for
  now, and belong here once a second shape or motion is there to tell
  them from.
- **Texts for the person**: what the screen says before a block and
  between two.
- **A pace for each person** (the pace found in an assessment session),
  and a pace that changes within a block.

### The cases

`cases/definition-cases.json` has 90 files, 66 to refuse, each with the
code of what is wrong with it, and what the schema alone makes of it.
`reference/reference_definition.py` finds the same; `scripts/check_cases.py`
holds the cases to the schema and to the reference.

    python3 reference/reference_definition.py definitions/paced-breathing-six.json

## The session file

**A draft of 1 January 2027, and a first proposal.** The paced-breathing
page of biofeedback-web writes one.
A session file is one session of one person: which protocol was run, what
the sensor sent, what the screen did, and what the rules above give for
each block. Its shape is in `schema/biofeedback-session.schema.json`.

Every time in it but the two dates is in milliseconds since the session
began, on a clock that never goes back (`performance.now()` in a browser).
The session begins when its first block begins.

| Field | What it holds |
|---|---|
| `format`, `formatVersion` | `open-tests/biofeedback-session` and 1 |
| `id` | A UUID, made when the session begins |
| `participant`, `sessionNumber` | The code the researcher typed, never a name, and which of the person's sessions this is, 1 to 1000 |
| `startedAt`, `finishedAt` | When the first block began and the last one run ended: ISO 8601, UTC, with milliseconds |
| `protocol` | The `id` and `version` of the protocol file, and the SHA-256 of its bytes |
| `settings` | What the protocol file said, copied: `condition`, `bodyPosition`, `sessionsPrescribed`, `faults` and `blocks` |
| `sensor` | The `name` the sensor announces itself by, and what it says of itself: `manufacturer`, `model`, `firmware`; each `null` when the sensor gave none, was not asked or did not answer |
| `environment` | What recorded the session: `app`, `appVersion`, and `userAgent`, what a browser says of itself |
| `connections` | Each time the sensor was connected: its `number` from 1, when it was made and when it was lost (`null` when it held to the end), and the battery as the sensor said it then |
| `packets` | Every packet that came while the session ran, in the order of arrival: when (`atMs`), by which `connection`, and its `bytes` as they came, each as two capital hexadecimal digits |
| `events` | What happened to the page while the session ran: `hidden`, `shown`, `screen-kept`, `screen-not-kept` |
| `blocks` | The blocks that were run, in order |

A **block that was run** has the `id` and the `kind` of the protocol's
block, when it began and ended, whether it `ended` because its time was
over (`finished`) or because it was `stopped`, and its `outcomes`. A paced
block has its `phases` as well: each breath in and each breath out the
pacer began, and when it was first drawn. A phase that was not drawn, the
page being out of sight, is not written: the breaths are counted from the
start of the block whether they were drawn or not, so a phase can be
missing, and none is there twice or out of its turn. The blocks are the protocol's
first ones, in its order; there are fewer than the protocol has when the
session was stopped, and no block follows one that was stopped.

### The outcomes of a block

They are what the rules above give, and nothing else:

1. **The block's packets** are those that arrived from the moment it
   began, and before the moment it ended. A packet that arrives between
   two blocks is kept in the file and belongs to none.
2. Each is read by the rule on packets. `packets` is how many there were,
   `refused` how many could not be read.
3. **The runs.** The intervals of the packets that could be read follow
   each other in a run. A run ends where a packet is refused, and where
   the next packet came by another connection. `received` is how many
   intervals there are.
4. Each run goes through the three rules on faults with the numbers of
   `settings.faults`. `markedCount` and `leftOutCount` are added up over
   the runs.
5. `measures` is what "The measures of a recording in several runs" gives
   for the runs that are left.
6. `clock` is "The beats against the clock" for the block's packets, each
   connection by itself. A refused packet holds no interval for it and
   does not end a connection.

A block stands by itself: the last interval of one block and the first of
the next are not neighbours for any rule. The first packet of a block
holds beats that ended in the second before it began, and they are the
block's; the beats of its last second arrive after it ended, and are not.
A block's beats are those of a stretch as long as the block that lies a
second or so earlier.

The outcomes are written in the file **and can be worked out again from
its packets**. A file whose outcomes are not what its packets give is
refused: it says two things, and no one can tell which is right. A measure
that is not a count is the one worked out when it is within one part in a
thousand million of it, which is more than two ways of adding the same
numbers up differ by.

What the person was shown of their own heart, when a protocol has
feedback, will be a part of its own beside `outcomes`, and not among
them: what was shown is worked out as the beats come, over a window and
with only the beats so far, and the outcomes with all of them.

### The sensor's name, and where the file is kept

Both were decided on 1 January 2027.

**The file keeps the sensor's name** (`sensor.name`). A strap announces
itself by a name that ends in its serial number, so the name says which
strap was worn: a study with several straps can tell a strap that sends
faults from a person whose heart gives them, and find the strap again.
What it costs is that the file ties a participant code to a thing that can
be found. A session file is therefore to be kept as the rest of what a
study holds on a person is kept, and the name taken out of what is
published; an app that writes the file says on its page that the name is
in it.

**The file is kept on the disk of the computer the session was run on.**
The page hands it to the person at that computer as a file and keeps
nothing; no server holds a session. A study moves its files as it moves
the rest of its data. A server that keeps sessions would be another
decision, with a study's ethics in it, and is not taken here.

### What is not in it

- **A mean heart rate.** No rule here gives one yet.
- **When each beat happened**, and the breath at each beat. A beat is
  placed by adding the intervals up, and the row set on the clock by the
  packets ("The third trial on a strap"); that is not a rule yet.
- **Tables.** The other tests give three or two tables from their saved
  sessions. Which tables a session of this kind gives (sessions, blocks,
  beats, events) is not decided.

### The cases

`sessions/` has two sessions, **both made up**: the packets were written
by a script from a made-up heart, and no person is in them. One is a
session in which nothing went wrong. In the other a packet came cut short,
the strap missed a beat, the connection was lost for five seconds in the
paced block, the page went out of sight, and the last block was stopped.

`cases/session-file-cases.json` has 105 files made from the two, 77 to
refuse, with the code of what is wrong: connections, packets, blocks or
phases out of order, blocks that are not the protocol's, settings that
make no protocol, outcomes that are not what the packets give. Among the
28 to accept are a packet that arrives as a block begins (the block's)
and one that arrives as it ends (not the block's), an empty packet, a
block with breaths that were not drawn, and a session in which no packet
came.

`reference/reference_session.py` works the outcomes out and finds what
does not hold together. `scripts/check_cases.py` holds the two sessions
and every case to the schema and to the reference, works the outcomes of
every session that is accepted out again another way (the packets put in
groups by connection, the packets read by a second reading of the rule),
and holds each session of `sessions/` to the protocol file it names: its
settings, and the hash of its bytes.

    python3 reference/reference_session.py sessions/a-short-session.json

## The first trial on a strap

On 30 December 2026 the four rules were held against one recording: one
person, a Polar H10 chest strap (firmware 5.0.0), read over Bluetooth by a
page in Chrome on a Mac that keeps every packet as it came with the time
it arrived. About twelve minutes in two connections: sitting, walking,
sitting again, and at the end the strap pulled and shifted on purpose to
make faults. The recording is not in this repository: it is the heart of
one person.

It is one recording of one person. What it shows is what happened once.

**The packets.** 730 packets, and every one was read. Each began with the
byte `10` or `00`: the heart rate in one byte, the intervals present or
not, nothing else. A packet held one interval (529 packets), two (184),
three (3) or none (14); a packet with no beat in it came with the interval
bit clear, never with the bit set and no interval. The strap did not say
whether it touches the skin.

**When the packets came.** About one a second. 26 times a packet came two
seconds after the one before, and the next within 5 ms of it: a packet
that was late, not one that was lost. No beat was missing: in the first
connection the intervals after the first packet add up to 425.1 s, and the
clock says 425.1 s; in the second they add up to 0.8 s less than the
clock's 303.4 s. A rule that took a long wait between two packets for a
lost packet would have been wrong 26 times.

**No real beat was marked.** In the ten minutes before the strap was
disturbed, 732 beats sitting and walking, no interval is marked at any
share from 10 percent up. The furthest any interval lay from the middle of
its five neighbours was 6.4 percent, where the walk began.

**The strap disturbed.** In the second connection, 381 intervals, the last
two minutes of them with the strap pulled about:

| | Marked | SDNN | RMSSD | pNN50 |
|---|---|---|---|---|
| As sent, no rule | 0 | 376.7 ms | 531.7 ms | 9.2 |
| The rule at 25 percent | 17 | 71.6 ms | 23.5 ms | 2.5 |
| The marks set right by eye | 22 | 64.1 ms | 13.7 ms | 0.9 |

"By eye" is one reader's judgement, with no heart tracing beside it: an
interval was taken for a fault when it and its neighbours add up to two or
three beats of the pace around them. Read so, 22 intervals were faults.

- The rule marked 15 of them: all ten that stood alone or as a pair (four
  missed beats, and three pairs where a beat was counted twice or put in
  the wrong place), and five of the seven in the last burst.
- It did not mark 7. Five were in a burst, three faults or more in a row,
  where the middle of five neighbours is itself a fault. Two were a pair
  of intervals around a beat placed about 14 percent early, which is under
  any share one would choose.
- It marked 2 real beats, both beside a burst.

**The share was not what mattered.** At 15, 20, 25, 30 and 35 percent the
rule marks 19, 18, 17, 17 and 15 intervals of the 381. What it misses, it
misses at every one of them.

**What is left moves RMSSD most**, as the trial on made-up series said it
would: with the rule's own marks SDNN is 12 percent above what the marks
set right by eye give, and RMSSD 72 percent.

**The implementations agree on it.** The reference in Python and the
functions of the page that read the strap mark the same 17 intervals of
this recording and give the same measures.

**What the trial does not show.** Slow breathing: no stretch of the
recording has the wide wave of six breaths a minute, which is where a real
beat could be marked. A lost connection, and a lost packet: neither
happened. Whether the same holds for another person, another strap of the
same kind, or another kind of strap.

## The second trial on a strap

Later on 30 December 2026, with the fifth rule decided, the five were held
against a second recording of the same person and the same strap, read
the same way. About ten minutes in one connection, sitting: a minute of
usual breathing, five minutes of slow breathing counted in the head with
nothing to pace it, a minute of rest, and then the strap lifted, slid and
pressed on purpose, for a time taken off the skin. This recording is not
in this repository either.

It is the second recording of one person. The two together are still one
person and one strap.

**The packets.** 585 packets, and every one was read; each began with the
byte `10` or `00`. A packet held one interval (326 packets), two (125),
three (6), four (2) or none (126). Ten times a packet came two seconds
after the one before.

**Slow breathing.** In the six minutes before the strap was touched, 460
beats, no interval is marked at any share from 5 percent up, and so
nothing is left out between marks. The furthest any interval lay from the
middle of its five neighbours was 4.7 percent. The slow breathing shows:
in its first half the strongest rhythm of the heart rate is at 6.3 times
a minute, and in its second half it is gone, which is what breathing
counted in the head may do. From the fastest beat to the slowest within
ten seconds there were 81 ms in the middle and 151 ms at most, about 8 and
15 beats a minute. That is far from the swing at which the trial on
made-up series has real beats marked, 40 beats a minute and more: this
recording says the rules leave slow breathing of this size alone, and
nothing about a wider one.

**The strap off the skin.** While it was off, for about a minute and a
half, the strap sent packets with a heart rate of 0 and no interval, and
around them intervals of 3, 5, 11, 38 and 40 seconds. All the same the
intervals after the first packet add up to 582.9 s where the clock says
582.3 s: the strap accounts for the time it did not see a beat in.

**The strap disturbed.** From the first fault to the end there are 142
intervals. Here an interval is taken for a fault when it is under 600 ms
or over 1000 ms, the six minutes before having gone from 669 to 914 ms;
it is a reading without a heart tracing, as in the first trial. Read so,
44 of the 142 were faults. Over the whole recording, 602 intervals:

| | Left out | SDNN | RMSSD | pNN50 |
|---|---|---|---|---|
| As sent, no rule | 0 | 2279.6 ms | 1908.2 ms | 10.3 |
| The rule on faults at 25 percent | 33 | 482.4 ms | 335.2 ms | 2.6 |
| And those between two marks nearer than seven | 62 | 48.2 ms | 28.5 ms | 2.1 |
| And the three faults still there, by the reading above | 65 | 41.5 ms | 20.8 ms | 1.5 |
| The six minutes before the strap was touched | | 43.2 ms | 19.3 ms | 1.3 |

- The rule on faults marked 28 of the 44 faults, and 5 intervals that
  read as real beats, all in a burst. Every fault that stood alone was
  marked: five intervals as long as two to six beats.
- It did not mark 16, all in bursts, and among them intervals of 3, 5 and
  11 seconds: where the neighbours are faults as long, the middle of five
  is one of them. With those kept, SDNN is more than ten times what it
  should be.
- The rule on marks that are close took 13 of the 16, the three long ones
  among them, and with them 16 intervals that read as real beats.
- Three faults stayed: three short intervals in a row, none of them
  marked, between two marks with twelve intervals between them. They are
  most of what holds RMSSD at 28.5 ms. Two more intervals inside the range, each
  beside a marked one, read as part of a fault; without them RMSSD is
  19.0 ms.

**The number.** Left out between marks nearer than 3, 5, 7 and 10, the
faults that stay are 6, 3, 3 and 3, and the real beats that go with them
2, 5, 16 and 25; SDNN is 55.8, 48.2, 48.2 and 48.1 ms. On this recording
five does what seven does and takes eleven real beats fewer: once the
six between two marks were six real beats. On the first recording the six
between two marks held faults, and seven was the smallest number that
took them. Seven stays; the two recordings do not agree on whether a
smaller number would do.

**The implementations agree on it**, as on the first: the reference in
Python and the functions of the page give the same counts and the same
measures.

**What the two trials do not show.** A wide wave of slow breathing, as a
trained person or a pacer may give. A lost connection, and a lost packet.
Another person, another strap of the same kind, another kind of strap.

## The third trial on a strap

On 1 January 2027 the rules were held against a third recording of the
same person and the same strap, the first with something to pace the
breathing: a page in Chrome on a Mac that shows a circle growing for five
seconds and shrinking for five, six breaths a minute with no pause, for
five minutes, and keeps every packet of the strap with the time it
arrived and the moment each breath in and out was first shown. Six
minutes in one connection, sitting: a minute before the circle, and the
five minutes of it. This recording is not in this repository either.

It is the third recording of one person. The breathing itself was not
measured: that the person followed the circle is known from the heart
alone.

**The packets.** 362 packets, and every one was read; each began with the
byte `10`. A packet held one interval (313 packets) or two (49). Seven
times a packet came a second late with the next right behind it.

**The circle kept time.** Its 60 phases are in the log in their order,
each first shown between 0.6 and 4.2 ms after it was due, and it was shown
for 300.004 s. The page was never hidden and the screen was kept on.

**The heart followed it, to the end.** Beats are placed here by adding up
the intervals, the row set on the clock by the least any packet was
behind. A wave of six a minute takes 69 percent of the scatter of the
intervals over the five minutes, 63 in the first half and 78 in the
second, and no other pace from 2.4 to 24 a minute takes more in either
half. In the minute before the circle such a wave takes 4 percent. Within
each of the 30 breaths the longest interval was longer than the shortest
by 96 ms at least, 138 in the middle and 172 at most: from the slowest
beat to the fastest 7.5, 10.9 and 12.8 beats a minute, 11.1 in the middle
of the first half and 10.3 of the second. In the second trial, counted in
the head, the rhythm was gone in the second half. The heart was slowest
about a second after a breath in began, which the placing of the beats on
the clock says to a second and no better.

**No beat was marked.** None of the 411 beats of the recording, and of
the 343 while the circle was shown none at any share from 5 percent up.
The furthest any of those lay from the middle of its five neighbours was
4.4 percent. From the middle of its 21 the furthest lay 13.1 percent,
where the rule on the pace asks for more than 25, and 1.3 times the
spread of its 91, where it asks for more than twice. A paced swing of
about 10 beats a minute is left alone with room to spare.

**The measures.** While the circle was shown, 343 beats: SDNN 52.6 ms,
RMSSD 28.7 ms, pNN50 8.2 %, at 68.4 beats a minute. In the minute
before, 63 beats: SDNN 26.4 ms, RMSSD 27.5 ms, pNN50 7.9 %, at 66.3. One
minute against five of one person is a look and no more; what it shows is
what a slow wave does to these measures: it goes into SDNN, and hardly
into the two that are taken from one beat to the next.

**The beats against the clock.** While the circle was shown the intervals
add up to 299.17 s where the clock says 299.75 s, within what the figure
moves of itself.

**The implementations agree**: the reference in Python and the functions
of the page give the same counts, the same measures and the same two
times.

**What this trial does not show.** A swing wider than about 10 beats a
minute, which is where the rule on the pace is known to see less. A fault
in slow breathing: none happened. Another person, another strap. Whether
another pace, a longer breath out or a sound would do more or less: one
pace was tried once.

## Where this comes from

- The layout of the packet is that of the Bluetooth Heart Rate Service 1.0. The
  specification itself was not read for this draft: the layout was taken
  from implementations that agree with each other (the
  [Adafruit CircuitPython heart-rate driver](https://github.com/adafruit/Adafruit_CircuitPython_BLE_Heart_Rate/blob/master/adafruit_ble_heart_rate.py),
  the [nRF Connect SDK](https://nrfconnectdocs.nordicsemi.com/ncs/latest/nrf/doxygen/html/structbt__hrs__client__measurement_ad455927df8c3cd13c668294e7bb61b1b.html),
  the [ESP-IDF guide](https://docs.espressif.com/projects/esp-idf/en/v5.5.3/esp32/api-guides/ble/get-started/ble-data-exchange.html)).
- That a packet is not lost on the way while the connection holds, and
  that the programs at either end may still drop one, is from one account
  by people who build such devices
  ([A Practical Guide to BLE Throughput](https://interrupt.memfault.com/blog/ble-throughput-primer),
  2019). The Bluetooth specification was not read for it.
- No packet of a real sensor is among the cases yet: they were written from
  the layout. The packets of one strap have been read by the rule since
  ("The first trial on a strap").
- SDNN and RMSSD are as
  [Kubios writes them](https://www.kubios.com/blog/hrv-analysis-methods/),
  both divided by N − 1, and as
  [NeuroKit2](https://github.com/neuropsychology/NeuroKit/blob/master/neurokit2/hrv/hrv_time.py)
  works them out.
- "More than 50 ms" is the wording of Kubios and of
  [Shaffer and Ginsberg (2017)](https://pmc.ncbi.nlm.nih.gov/articles/PMC5624990/).
- pNN50 is divided by the number of intervals. The standard these measures
  go back to (Task Force of the European Society of Cardiology and the
  North American Society of Pacing and Electrophysiology, 1996,
  [doi:10.1161/01.CIR.93.5.1043](https://doi.org/10.1161/01.CIR.93.5.1043))
  could not be opened for this draft. Its table of measures is given again,
  "as defined by the 1996 Task Force document", in a position paper of 2015
  ([Sassi and others](https://doi.org/10.1093/europace/euv015)), where pNN50
  is the "NN50 count divided by the total number of all NN intervals" and
  NN50 the "number of pairs of adjacent NN intervals differing by more than
  50 ms". NeuroKit2 divides the same way. Kubios's page has both: its
  formula divides by N − 1, the number of differences, and its table says
  "divided by the total number of RR intervals".
- The reference was put beside NeuroKit2 0.3.0 (with numpy 2.6.0, on Python
  3.13) on 30 December 2026, with `reference/compare_with_neurokit2.py`.
  Of the 27 cases, 22 were compared: SDNN, RMSSD, pNN50 and the count of
  differences over 50 ms agree, and the furthest apart differ by 2 parts in
  10¹⁶. Two cases have fewer than two intervals. On three, whose first
  interval is longer than a minute, NeuroKit2 stops with an error in another
  of its measures; those three are checked by the reference and by the
  repository's check only. The comparison is not one of the repository's
  checks.
- Two cases, and the words on which way of adding is safe, come from a
  second reading of this rule by two other models (Mistral 5 Nano and
  DeepSeek V4.1), each finding checked before it was taken.
- The rule on intervals far from their neighbours is of the family of
  the "threshold" correction of Kubios, as
  [Alcantara and others (2020)](https://pmc.ncbi.nlm.nih.gov/articles/PMC7074236/)
  describe it: every interval is compared with a local average got by
  median filtering, and one that differs by more than a limit is taken for a
  fault. It is not that method. Kubios has five limits in seconds, from 0.45
  down to 0.05, and puts a value worked out from the neighbours (a cubic
  spline) in the place of the fault; this rule has a share and puts
  nothing there. Over how many intervals Kubios takes its median was not
  found, and its own guide was not read.
- The finer method named above is that of Lipponen and Tarvainen (2019,
  [doi:10.1080/03091902.2019.1640306](https://doi.org/10.1080/03091902.2019.1640306)),
  of which only the abstract was read. Its median of eleven is as
  [NeuroKit2](https://github.com/neuropsychology/NeuroKit/blob/master/neurokit2/signal/signal_fixpeaks.py)
  writes it.
- The numbers of the trial are those `reference/trial_interval_marks.py`
  prints. Its series are made up: a heart rate that is a pure wave.
- The numbers on the runs of a recording are those
  `reference/trial_runs_together.py` prints. Its series are made up too: a
  wave with the breath and a change of its own at every beat, drawn with
  Python's random numbers from a fixed start. Which faults it puts in, and
  how many of each kind, decides how many the rule finds.
- The numbers on intervals far from the pace around them are those
  `reference/trial_pace_marks.py` prints, on the same kind of series. How
  a strap off the skin is made up there is taken from the one recording
  of the second trial. A second opinion was asked of two models run on the
  project's own machine (Mistral 5 Nano and DeepSeek V4.1), each finding
  checked before it was taken: the made-up strap now keeps the time, and
  the rule is written for any number of spreads. The limits of 300 and 2000 ms are those a program
  for these measures has as its own
  ([hrv-analysis](https://github.com/Aura-healthcare/hrv-analysis/blob/master/hrvanalysis/preprocessing.py),
  `remove_outliers`). A width of 91 for the spread is the one
  [NeuroKit2](https://github.com/neuropsychology/NeuroKit/blob/master/neurokit2/signal/signal_fixpeaks.py)
  has in its writing of the method of Lipponen and Tarvainen; nothing else
  of this rule is taken from there. The numbers for the two recordings are
  not printed by the script: the recordings are not here.
- The numbers on intervals between two marks that are close are those
  `reference/trial_close_marks.py` prints, on the same kind of series. How
  it disturbs them is made up, and no paper was looked for on how a chest
  strap fails or on a rule of this kind. The numbers for the recording of
  the first trial are not printed by it: the recording is not here.

## Not settled

- Whether the rule on packets holds on other straps. It read all 1,315
  packets of one Polar H10 in two trials. A recorded run of a strap's
  packets belongs among the cases; those of the trials are a person's
  heart and are not there.
- A packet with bit 4 set and no interval is accepted. The service says a
  sensor that sets the bit sends at least one; refusing such a packet would
  drop a heart rate that is right. The Polar H10 of the first trial never
  sent one.
- When each beat happened: the rule named above.
- Whether five neighbours and 25 percent hold on recordings. They were
  decided on made-up series whose heart rate is a pure wave. Two
  recordings gave no reason to change either, one of them with five
  minutes of slow breathing of a swing of about 8 beats a minute, and
  neither did a third, paced, of about 10. They are still to be tried on slow breathing with a wide swing, on more than
  one person, and on recordings in which every beat was checked against a
  heart tracing.
- What to do about a beat placed a little early or late, and about a
  fault at the edge of a group of marks. The rule on faults misses the
  first at every share, and the rule on marks that are close reaches
  neither. The finer method named above is made for the first; leaving out
  more around a group, and the rule on faults a second time, were weighed
  for the second and not taken.
- Whether seven holds. It comes from one recording and from made-up
  stretches that are a guess at how a strap fails. A second recording did
  as well with five and lost fewer real beats; the first needed seven.
  It is to be tried on more recordings of a strap that was disturbed, and
  on slow breathing with a wide swing, where a number too large takes
  real beats.
- Whether an interval no heart makes is a fault whatever its neighbours.
  In the second trial intervals of 3, 5 and 11 seconds were not marked by
  the rule on faults, their neighbours being faults as long, and went
  only because they lay between two marks that are close. A limit on how
  long or how short an interval can be, and a packet that says a heart
  rate of 0, would each tell them; neither is a rule here. The rule on
  intervals far from the pace around them marks the three of the second
  trial; whether it marks every such interval was not tried.
- Whether 21, 91 and two spreads hold. They come from two recordings of
  one person and from made-up series; a third, paced at six a minute with
  a swing of about 10 beats a minute, had no beat near a mark. The rule is
  to be tried on slow
  breathing with a wide swing, where it marks a few real beats at the
  start and finds few short faults, and on more recordings of a strap off
  the skin.
- Whether seven still holds with the rule on the pace before it. It was
  chosen on the marks of the rule on faults alone, and the trial behind
  it was not run again with both.
- Whether leaving a marked interval out, as decided, serves RMSSD and
  pNN50 as well as it serves SDNN. A review of the ways of editing
  ([Peltola 2012](https://doi.org/10.3389/fphys.2012.00148)) is reported to
  say that leaving out suits SDNN and does not suit RMSSD and pNN50; the
  part of it that says so was not read word for word. On made-up series
  the trial of the runs agrees with it where the rest is joined (RMSSD too
  large by 1 to 4 percent) and not where the run ends at the fault, so
  that no difference is taken across it (0 percent). On the one recording
  of the first trial RMSSD was 72 percent too large after the rule, and
  the reason was the faults that were not marked, not the way the marked
  ones were left out.
- How large a percentage of marked intervals makes a recording unfit. No
  agreed number was found. On made-up series, with faults in 2 beats of
  100, one recording in ten had an SDNN off by more than 17 percent after
  the marks were left out, because of the faults that were not found. In
  the first trial the two minutes with the strap disturbed had 17 marks in
  174 intervals, and that stretch is where the measures were wrong.
- The 1996 standard itself has not been read: what pNN50 is divided by is
  taken from the paper of 2015 that gives its table again. Divided by the
  number of differences, the run of 340 beats among the cases would give
  8.26 and not 8.24.
- Whether an interval that takes the place of a fault is a whole number.
  The measures take whole numbers, as a sensor sends them. Under the
  rule nothing takes the place of a fault, and the question does not
  come up; it comes back if a value is put there after all.
- Whether a run that is too short for a measure gives it all the same, as
  now, or gives none.
- Whether the measures of a recording in several runs hold on recordings.
  The rule was decided on made-up series, and so was what pNN50 is divided
  by. The first trial has one recording in eleven runs, and no true value
  to hold its measures against but the marks set right by eye.
- Whether a lost packet has to be looked for after all. It was decided
  not to, on two recordings of one strap with one browser, in which none
  was lost, and on made-up series for what one costs. A strap, a browser
  or a room in which the beats fall seconds behind the clock would bring
  the question back, and the figure is kept so that it shows. How far the
  figure moves with nothing lost is known from those two recordings alone;
  in a third the two times were 0.6 s apart over five minutes.
- The two file formats are a first proposal. One page writes a session
  file, and writing it has changed the draft twice already (a phase that
  was not drawn; the sensor's name). No session of a person has been saved
  in it yet, and both can change until one has without a new version
  number.
- Whether five minutes is the right rest. It was taken from the length of
  a short recording, not from a study of how long the heart takes to
  settle after sitting down or after slow breathing.
- Whether a block's packets are the right way to say which beats are a
  block's. The first packet of a block holds a beat or two from before
  it. Placing each beat on the clock and taking those that fall inside
  would be exact, and needs the rule on when a beat happened.
- Whether the outcomes belong in the session file at all, being worked
  out from the packets in it. They are there so that a researcher can
  read a session without a program, and a file whose outcomes do not
  follow from its packets is refused.
