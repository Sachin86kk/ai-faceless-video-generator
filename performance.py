"""One clock for dialogue, facial animation and prop cues. Times are scene-relative."""

import os
import array
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import wave

import numpy as np

RATE = 24000
MAX_SECONDS = 180
HOP = RATE // 60


def reference(text, options, folder):
    """Render a phonetic guide, never mixed with the recorded or neural voice."""
    code = "en-us" if options["language"] == "English" else "hi"
    voice = code + ("+f3" if options["voice"] == "female" else "+m3")
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        wav = Path(temp) / "guide.wav"
        timing = Path(temp) / "timing.json"
        try:
            subprocess.run(
                [
                    sys.executable,
                    str(Path(__file__).with_name("speech.py")),
                    voice,
                    str(options["speed"]),
                    str(wav),
                    str(timing),
                ],
                input=text.encode(),
                check=True,
                stderr=subprocess.PIPE,
                timeout=45,
            )
            events = json.loads(timing.read_text())
        except (OSError, ValueError, subprocess.SubprocessError):
            subprocess.run(
                ["espeak-ng", "-v", voice, "-s", str(options["speed"]), "-g", "4", "-w", str(wav), "--stdin"],
                input=text.encode(),
                check=True,
                stderr=subprocess.PIPE,
                timeout=45,
            )
            events = []
        with wave.open(str(wav)) as f:
            pcm = np.frombuffer(f.readframes(f.getnframes()), "<i2")
            return resample(pcm, f.getframerate()), events


def resample(samples, rate):
    if rate == RATE:
        return samples
    return np.interp(
        np.arange(round(len(samples) * RATE / rate)) * (rate / RATE), np.arange(len(samples)), samples
    ).astype("<i2")


def features(x):
    # Short-time log spectral bands, whitened separately for both speakers.
    frames = np.lib.stride_tricks.sliding_window_view(np.pad(np.asarray(x, dtype=np.float32), HOP), 2 * HOP)[
        ::HOP
    ]
    rms = np.sqrt(np.mean(frames**2, axis=1))
    spectrum = abs(np.fft.rfft(frames * np.hanning(2 * HOP).astype("f"), axis=1))
    bands = np.log1p(
        np.add.reduceat(spectrum, [3, 8, 14, 20, 30, 42, 57, 75, 95, 119, 150, 190, 245, 320], axis=1)
    )
    energy = np.clip(rms / max(20, np.percentile(rms, 80)), 0, 1)
    bands -= bands.mean(axis=1, keepdims=True)
    bands -= bands.mean(axis=0)
    bands /= np.maximum(0.4, bands.std(axis=0))
    return np.column_stack((bands * energy[:, None] ** 0.5, 4 * energy)).astype("f"), rms


def align(guide, recording):
    """Banded DTW. Return the matching recording time for every guide hop."""
    x, _ = features(guide)
    y, volume = features(recording)
    n, m = len(x), len(y)
    width = min(m, max(90, min(480, m // 5)))
    cost = np.full(m + 1, np.inf)
    cost[0] = 0
    # One byte per cell within the band. Increasing the cost of repeats keeps
    # quiet breaths from swallowing nearby consonants.
    rows = []
    for i, center in enumerate(np.linspace(0, m - 1, n).round().astype(int)):
        left, right = max(0, center - width), min(m, center + width + 1)
        diff = y[left:right] - x[i]
        distance = np.sqrt(np.einsum("ij,ij->i", diff, diff))
        diag = cost[left:right]
        up = cost[left + 1 : right + 1] + 1.2
        horizontal = np.cumsum(distance + 1.2, dtype=float)
        direct = np.minimum(diag, up) + distance
        best = np.minimum.accumulate(direct - horizontal) + horizontal
        steps = np.where(best < direct - 1e-6, 2, np.where(up < diag, 1, 0))
        rows.append((left, steps.astype("u1")))
        cost.fill(np.inf)
        cost[left + 1 : right + 1] = best
    mapping = np.zeros(n)
    i, j = n - 1, m - 1
    while i >= 0 and j >= 0:
        left, steps = rows[i]
        mapping[i] = j
        direction = steps[j - left]
        i -= int(direction != 2)
        j -= int(direction != 1)
    return mapping * HOP / RATE, volume


def fit_recording(guides, pcm, fps):
    """Split only on frame boundaries. Preserve every original sample in order."""
    step = RATE // fps
    target = np.frombuffer(pcm, dtype="<i2")
    if len(target) < max(RATE // 3, len(guides) * step) or len(target) > MAX_SECONDS * RATE:
        raise ValueError("Choose a recording between 0.34 and 180 seconds.")
    if np.max(abs(target.astype("f"))) < 100:
        raise ValueError("No audible speech in the recording.")
    guide = np.concatenate([g for g, _ in guides])
    if not 0.18 <= len(target) / max(1, len(guide)) <= 4.5:
        raise ValueError("Check that the script matches the entire recording.")
    mapping, energy = align(guide, target)

    def locate(sample):
        return mapping[min(len(mapping) - 1, round(sample / HOP))]

    cuts = [0]
    offset = 0
    for idx, (ref, _) in enumerate(guides[:-1]):
        offset += len(ref)
        center = int(locate(offset) * RATE / HOP)
        a, b = max(0, center - 16), min(len(energy), center + 17)
        penalty = abs(np.arange(a, b) - center) * max(1, np.max(energy) * 0.002)
        cut = round((a + np.argmin(energy[a:b] + penalty)) * HOP / step) * step
        last = (len(target) // step - len(guides) + idx + 1) * step
        cuts.append(min(last, max(cuts[-1] + step, cut)))
    cuts.append(len(target))
    offset = 0
    for (guide_pcm, events), start, end in zip(guides, cuts, cuts[1:]):
        fitted = [[max(0.0, locate(offset + t * RATE) - start / RATE), p] for t, p in events]
        yield target[start:end], fitted
        offset += len(guide_pcm)


def isolated_line(text, options, folder):
    """Release model weights before the next scene or the graphics pass."""
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        request = {k: options[k] for k in ("language", "voice", "speed")}
        request["text"] = text
        subprocess.run(
            [sys.executable, str(Path(__file__).with_name("voice_worker.py")), tmp],
            input=json.dumps(request).encode(),
            timeout=240,
            check=True,
        )
        return np.fromfile(Path(tmp) / "line.pcm", dtype="<i2"), json.loads(
            (Path(tmp) / "cues.json").read_text()
        )


def dialogue(scenes, options, folder, fps):
    """Build the final voice first. Frame counts are derived from PCM samples."""
    from providers import narrate

    def settings(s):
        return dict(options, voice=s.get("voice", options["voice"]))

    recording = options.get("_recording")
    if recording is not None:
        guides = [reference(s["text"], options, folder) for s in scenes]
        source = fit_recording(guides, recording, fps)
    elif options.get("neural") and os.getenv("TOONFORGE_SMALL_HOST") == "1":
        source = (isolated_line(s["text"], settings(s), folder) for s in scenes)
    elif options.get("neural"):
        source = (narrate(s["text"], settings(s)) for s in scenes)
    else:
        source = (reference(s["text"], settings(s), folder) for s in scenes)
    total = 0
    for scene, (pcm, events) in zip(scenes, source):
        if not len(pcm):
            raise ValueError("No speech generated. Check the language and text.")
        pause = int(RATE * 0.4) if recording is None else 0
        step = RATE // fps
        frames = (len(pcm) + pause + step - 1) // step
        total += frames * step
        if total > RATE * MAX_SECONDS:
            raise ValueError("Narration exceeds the 3-minute render limit.")
        samples = array.array("h", np.asarray(pcm, dtype=np.int16).tobytes())
        samples.extend(array.array("h", [0]) * (frames * step - len(samples)))
        yield scene, samples, frames, events


def viseme(phone):
    p = phone.lower().strip("ˈˌː̃ʰ ")
    if not p or p[:1] in "_^$mbpʔ.,?!।":
        return "closed"
    if any(v in p for v in "uoʊɔwɒ"):
        return "round"
    if any(v in p for v in "ieɪɛj"):
        return "wide"
    if any(v in p for v in "aɑæəʌɐ"):
        return "open"
    if p.startswith(("f", "v", "s", "z", "ʃ", "ʒ", "ʂ", "ʋ")):
        return "teeth"
    return "soft"


# jaw opening, mouth width, lip rounding, visible teeth
SHAPES = {
    "closed": (0, 0.82, 0, 0),
    "round": (0.78, 0.54, 1, 0.03),
    "wide": (0.46, 1.14, 0, 0.56),
    "open": (1, 0.98, 0.05, 0.30),
    "teeth": (0.21, 1, 0, 0.94),
    "soft": (0.39, 0.91, 0.1, 0.16),
}


def movement(pcm, events, fps, offset_ms=0):
    """Drive jaw, lips, gesture and prop from the unscored dialogue track."""
    samples = np.asarray(pcm, dtype="f").reshape(-1, RATE // fps)
    rms = np.sqrt((samples**2).mean(axis=1))
    floor = max(38.0, np.percentile(rms, 90) * 0.035)
    level = np.clip((rms - floor) / max(180.0, np.percentile(rms, 92)), 0, 1) ** 0.48
    cues = [(t, viseme(p)) for t, p in events if p not in ("ː", "̃", "ˌ", "ˈ", "ʰ")]
    stamps = np.array([t for t, _ in cues])
    shapes = np.asarray([SHAPES["closed"]] + [SHAPES[p] for _, p in cues])
    times = (np.arange(len(rms)) + 0.5) / fps - offset_ms / 1000
    level = np.interp(times, (np.arange(len(rms)) + 0.5) / fps, level, left=0, right=0)
    if cues:
        # A short lead accounts for preparation of the mouth before the sound.
        pose = sum(
            w * shapes[np.searchsorted(stamps, times + dt, side="right")]
            for dt, w in ((-0.018, 0.22), (0.012, 0.56), (0.042, 0.22))
        )
    else:
        pose = np.tile(SHAPES["open"], (len(rms), 1))
    pose[:, 0] *= level
    pose[:, 1] = 0.82 + (pose[:, 1] - 0.82) * np.minimum(1, 2 * level)
    pose[:, 2:] *= np.minimum(1, 2 * level[:, None])
    smooth = np.convolve(np.pad(level, 3), [1, 2, 3, 4, 3, 2, 1], "valid") / 16
    return np.column_stack((pose, level, smooth))
