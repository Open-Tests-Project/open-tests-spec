#!/usr/bin/env python3
"""Trail making's two sounds, made here and taken from nowhere.

An app may play a short sound when a circle is reached and another on a
mistake (both off unless the researcher turns them on). So that every
platform plays the same two, they are files of this folder, and this script
is what wrote them. Each is one sine tone: mono, 16 bit, 44100 Hz, at 0.35
of full scale, with a linear fade of 8 ms in and out so that it neither
starts nor ends with a click.

    reached.wav   1046.5 Hz for 70 ms
    mistake.wav   196 Hz for 220 ms

    python3 trail-making/sounds/make_sounds.py          # write the two files again
    python3 trail-making/sounds/make_sounds.py --check  # are they the ones this writes?

It needs nothing but Python, and writes the same bytes on every machine. An
app takes the two files as shared files and has no need of the script.
"""
import io
import math
import struct
import sys
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
RATE, VOLUME, FADE_MS = 44100, 0.35, 8
TONES = {"reached.wav": (1046.5, 70), "mistake.wav": (196.0, 220)}  # Hz, ms


def tone(freq, ms):
    count, fade = int(RATE * ms / 1000), int(RATE * FADE_MS / 1000)
    frames = bytearray()
    for i in range(count):
        envelope = min(1.0, i / fade, (count - 1 - i) / fade)
        sample = math.sin(2 * math.pi * freq * i / RATE)
        frames += struct.pack("<h", int(32767 * VOLUME * envelope * sample))
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(bytes(frames))
    return out.getvalue()


def main(check):
    differ = []
    for name, (freq, ms) in TONES.items():
        path, made = HERE / name, tone(freq, ms)
        if not check:
            path.write_bytes(made)
            print(f"written: {path.name}")
        elif not path.exists() or path.read_bytes() != made:
            differ.append(name)
    if check:
        print("not what this script writes: " + ", ".join(differ) if differ
              else f"{len(TONES)} sounds are the ones this script writes")
    return 1 if differ else 0


if __name__ == "__main__":
    sys.exit(main("--check" in sys.argv[1:]))
