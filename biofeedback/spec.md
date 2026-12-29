# Biofeedback: reading a heart-rate sensor

**A draft of 29 December 2026.** One rule so far: how the packet of a
heart-rate sensor is read. Nothing that is published follows it yet. The
section "Not settled" at the end lists what can still change.

A chest strap that speaks Bluetooth's standard heart-rate service sends a
small packet about once a second: the heart rate, and the time between one
heartbeat and the next for every beat since the last packet. Those times,
beat by beat, are what heart-rate biofeedback and every measure of heart-rate
variability are worked out from, so a packet read wrongly spoils everything
after it without a sign.

What is described here decides a result, without any screen. Paths are given
from this folder, `biofeedback/` in the shared repository. The rule has cases
(`cases/heart-rate-packet-cases.json`) and a reference in Python
(`reference/reference_heart_rate_packet.py`), written apart from any app.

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

## Where this comes from

- The layout is that of the Bluetooth Heart Rate Service 1.0. The
  specification itself was not read for this draft: the layout was taken
  from implementations that agree with each other (the
  [Adafruit CircuitPython heart-rate driver](https://github.com/adafruit/Adafruit_CircuitPython_BLE_Heart_Rate/blob/master/adafruit_ble_heart_rate.py),
  the [nRF Connect SDK](https://nrfconnectdocs.nordicsemi.com/ncs/latest/nrf/doxygen/html/structbt__hrs__client__measurement_ad455927df8c3cd13c668294e7bb61b1b.html),
  the [ESP-IDF guide](https://docs.espressif.com/projects/esp-idf/en/v5.5.3/esp32/api-guides/ble/get-started/ble-data-exchange.html)).
- No packet of a real sensor is among the cases yet: they were written from
  the layout.

## Not settled

- Whether the rule holds on a real strap. The first to be tried is a Polar
  H10; a recorded run of its packets belongs among the cases.
- A packet with bit 4 set and no interval is accepted. The service says a
  sensor that sets the bit sends at least one; refusing such a packet would
  drop a heart rate that is right.
- Which intervals are faults, and when each beat happened: the two rules
  named above.
