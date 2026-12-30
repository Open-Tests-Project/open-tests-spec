# Biofeedback: reading a heart-rate sensor

**A draft, begun on 29 December 2026.** Two rules so far: how the packet of
a heart-rate sensor is read (29 December), and three measures of the
intervals it holds (30 December). Nothing that is published follows them
yet. The section "Not settled" at the end lists what can still change.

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
is late by an amount that changes. That, too, is a rule not written yet.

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
Which intervals are faults is another rule, not written yet, and these
measures are meant for a run that has been through it.

It does not join runs. Where a packet was lost or an interval was taken out,
the run ends: the interval after the gap is not the neighbour of the one
before it, and what lies between them is not a difference from one beat to
the next. How the runs of a recording are put together is not written yet.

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

## Where this comes from

- The layout of the packet is that of the Bluetooth Heart Rate Service 1.0. The
  specification itself was not read for this draft: the layout was taken
  from implementations that agree with each other (the
  [Adafruit CircuitPython heart-rate driver](https://github.com/adafruit/Adafruit_CircuitPython_BLE_Heart_Rate/blob/master/adafruit_ble_heart_rate.py),
  the [nRF Connect SDK](https://nrfconnectdocs.nordicsemi.com/ncs/latest/nrf/doxygen/html/structbt__hrs__client__measurement_ad455927df8c3cd13c668294e7bb61b1b.html),
  the [ESP-IDF guide](https://docs.espressif.com/projects/esp-idf/en/v5.5.3/esp32/api-guides/ble/get-started/ble-data-exchange.html)).
- No packet of a real sensor is among the cases yet: they were written from
  the layout.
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

## Not settled

- Whether the rule holds on a real strap. The first to be tried is a Polar
  H10; a recorded run of its packets belongs among the cases.
- A packet with bit 4 set and no interval is accepted. The service says a
  sensor that sets the bit sends at least one; refusing such a packet would
  drop a heart rate that is right.
- Which intervals are faults, and when each beat happened: the two rules
  named above.
- The 1996 standard itself has not been read: what pNN50 is divided by is
  taken from the paper of 2015 that gives its table again. Divided by the
  number of differences, the run of 340 beats among the cases would give
  8.26 and not 8.24.
- Whether an interval that takes the place of a fault is a whole number.
  This rule takes whole numbers, as a sensor sends them; the rule on faults
  is to say what it hands on.
- Whether a run that is too short for a measure gives it all the same, as
  now, or gives none.
- How the runs of a recording are put together where a packet was lost.
