"""16 kHz mono PCM için başlangıç darbesi, uğultu ve seviye düzenleme."""

from array import array
import io
import math
import sys
import wave
from ses_deposu import PROCESSED, save_audio

RATE = 16000


def save_processed(pcm, metrics, original, *, directory=None):
    output = io.BytesIO()
    with wave.open(output, "wb") as wav:
        wav.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        wav.writeframes(pcm)
    return save_audio(output.getvalue(), directory if directory is not None else PROCESSED, "islenmis")


def samples_from_pcm(pcm):
    if len(pcm) % 2:
        raise ValueError("16 bit PCM verisinin uzunluğu çift olmalı.")
    samples = array("h")
    samples.frombytes(pcm)
    if sys.byteorder != "little":
        samples.byteswap()
    return samples


def analyze_pcm(pcm):
    samples = samples_from_pcm(pcm)
    count = len(samples)
    if not count:
        return {"samples": 0, "seconds": 0, "peak": 0, "rms_dbfs": None,
                "clipped_percent": 0, "longest_clip_ms": 0}
    clipped = longest = run = 0
    for sample in samples:
        if sample in (-32768, 32767):
            clipped += 1
            run += 1
            longest = max(longest, run)
        else:
            run = 0
    rms = math.sqrt(sum(s * s for s in samples) / count)
    return {"samples": count, "seconds": count / RATE,
            "peak": max(abs(s) for s in samples),
            "rms_dbfs": round(20 * math.log10(rms / 32768), 2) if rms else None,
            "clipped_percent": round(100 * clipped / count, 4),
            "longest_clip_ms": round(longest * 1000 / RATE, 3)}


def improve_pcm(pcm):
    samples = samples_from_pcm(pcm)
    before = analyze_pcm(pcm)
    cut = run = 0
    # Only discard a sustained saturated startup pulse, not ordinary speech.
    # In measured recordings this pulse begins at sample 49 and lasts ~75 ms.
    for index, sample in enumerate(samples[:RATE * 150 // 1000]):
        if sample in (-32768, 32767):
            run += 1
        else:
            start = index - run
            if run >= RATE // 100 and start < RATE // 50:
                cut = min(index + RATE // 100, len(samples))
                break
            run = 0
    if not cut and run >= RATE // 100:
        start = min(len(samples), RATE * 150 // 1000) - run
        if start < RATE // 50:
            cut = min(len(samples), RATE * 150 // 1000)

    # First-order 80 Hz high-pass removes DC and low-frequency rumble.
    alpha = math.exp(-2 * math.pi * 80 / RATE)
    previous_input = previous_output = 0.0
    filtered = []
    for sample in samples[cut:]:
        value = alpha * (previous_output + sample - previous_input)
        previous_input, previous_output = sample, value
        filtered.append(value)

    # Use speech-level 20 ms frames; bound the gain to avoid boosting silence.
    levels = sorted(math.sqrt(sum(x * x for x in filtered[i:i + 320]) /
                              len(filtered[i:i + 320]))
                    for i in range(0, len(filtered), 320))
    level = levels[int((len(levels) - 1) * 0.85)] if levels else 0
    gain = max(0.5, min(2.0, 32768 * 10 ** (-18 / 20) / level)) if level > 100 else 1.0
    peak = max((abs(x) for x in filtered), default=0)
    if peak:
        gain = min(gain, 29000 / peak)
    output = array("h")
    fade = RATE // 200
    for index, value in enumerate(filtered):
        # Suppress edge clicks without changing the interior speech envelope.
        ramp = min(1.0, index / fade, (len(filtered) - 1 - index) / fade)
        output.append(max(-32768, min(32767, round(value * gain * ramp))))
    if sys.byteorder != "little":
        output.byteswap()
    result = output.tobytes()
    return result, {"raw": before, "processed": analyze_pcm(result),
                    "startup_removed_ms": round(cut * 1000 / RATE, 3),
                    "gain_db": round(20 * math.log10(gain), 2),
                    "highpass_hz": 80}
