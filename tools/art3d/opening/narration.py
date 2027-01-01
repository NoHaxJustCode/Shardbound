"""Build a replaceable, sample-accurate dry voice stem from approved cue IDs."""
import csv
import math
import re
import sys
import wave
from array import array
from pathlib import Path
from fractions import Fraction
from quality import ORDER, PROLOGUE_SECONDS

RATE = 48000
PEAK = 16384  # -6 dBFS; leaves headroom for the original scratch bed
MIN_RMS = 100  # reject silent/unusable placeholder files

def samples(value):
    count = Fraction(value) * RATE
    if count.denominator != 1:
        raise ValueError(f"Cue is not sample aligned: {value}")
    return int(count)

def load_cues(csv_path):
    offsets, durations, offset = {}, {}, 0
    for name, duration in ORDER:
        offsets[name], durations[name] = offset, duration * RATE
        offset += duration * RATE
    result, ids, previous_end = [], set(), 0
    with open(csv_path, encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            cue_id, shot = row["id"], row["shot"]
            if not re.fullmatch(r"PRO-\d{3}", cue_id) or cue_id in ids:
                raise ValueError(f"Invalid or duplicate cue: {cue_id}")
            start, end = samples(row["start"]), samples(row["end"])
            if shot not in offsets or not 0 <= start < end <= durations[shot]:
                raise ValueError(f"{cue_id}: invalid shot interval")
            start, end = start + offsets[shot], end + offsets[shot]
            if start < previous_end or row["speaker"] != "Narrator" or not row["text"].strip():
                raise ValueError(f"{cue_id}: overlap, invalid speaker or blank text")
            result.append((cue_id, start, end))
            ids.add(cue_id)
            previous_end = end
    if not result:
        raise ValueError("No narration cues")
    return result

def pcm(raw):
    signal = array("h")
    signal.frombytes(raw)
    if sys.byteorder != "little":
        signal.byteswap()
    return signal

def read_take(path, maximum):
    try:
        with wave.open(str(path), "rb") as source:
            if (source.getnchannels(), source.getsampwidth(), source.getframerate(), source.getcomptype()) != (1, 2, RATE, "NONE"):
                raise ValueError(f"{path.name}: expected mono 48 kHz PCM16 WAV")
            count = source.getnframes()
            if not 0 < count <= maximum:
                raise ValueError(f"{path.name}: take exceeds cue or is empty ({count / RATE:.3f}s, max {maximum / RATE:.3f}s)")
            signal = pcm(source.readframes(count))
    except (OSError, EOFError, wave.Error) as exc:
        raise ValueError(f"{path.name}: missing or unreadable WAV") from exc
    if len(signal) != count:
        raise ValueError(f"{path.name}: truncated WAV")
    peak = max(abs(x) for x in signal)
    rms = math.sqrt(sum(x * x for x in signal) / count)
    if rms < MIN_RMS or peak >= 32767:
        raise ValueError(f"{path.name}: silent/too quiet or clipped")
    # Match peaks, no more than +6 dB amplification. Never stretch speech.
    gain = min(2.0, PEAK / peak)
    fade = min(RATE // 100, count // 2)  # 10 ms de-click at clip edges
    for i, value in enumerate(signal):
        edge = min(1.0, i / fade, (count - 1 - i) / fade) if fade else 1.0
        signal[i] = round(value * gain * edge)
    return signal

def build_narration(csv_path, voice_dir, output):
    """Validate every take first, then write a 47s speech-only PCM stem."""
    takes = [(start, read_take(Path(voice_dir) / (cue + ".wav"), end - start))
             for cue, start, end in load_cues(csv_path)]
    timeline = array("h", [0]) * (PROLOGUE_SECONDS * RATE)
    for start, take in takes:
        timeline[start:start + len(take)] = take
    if sys.byteorder != "little":
        timeline.byteswap()
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    # Replace only after a successful write; stale stems cannot satisfy a failed build.
    temporary = output.with_suffix(".tmp.wav")
    try:
        with wave.open(str(temporary), "wb") as sink:
            sink.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
            sink.writeframes(timeline.tobytes())
        temporary.replace(output)
    finally:
        temporary.unlink(missing_ok=True)
    return output
