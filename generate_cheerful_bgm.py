"""生成欢快轻音乐 BGM（五声/大调、偏快、拨弦感），无 ffmpeg。"""
from __future__ import annotations

import math
import random
from pathlib import Path

import numpy as np
import wave

OUT = Path(__file__).resolve().parent / "web" / "audio"
SR = 22050


def write_wav(path: Path, samples: np.ndarray, sr: int = SR) -> None:
    samples = np.clip(samples, -1.0, 1.0)
    pcm = (samples * 32767.0).astype(np.int16)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    print("wrote", path.name, f"{len(samples)/sr:.2f}s")


def pluck(freq: float, dur: float, vol: float = 0.18, bright: float = 0.35) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    # Karplus-ish bright pluck via harmonics + exp decay
    sig = np.zeros(n)
    for k, amp in ((1, 1.0), (2, 0.45 * bright), (3, 0.22 * bright), (4, 0.1 * bright)):
        sig += amp * np.sin(2 * math.pi * freq * k * t)
    env = np.exp(-t * (3.2 + (1.0 - bright) * 2.5))
    attack = np.minimum(1.0, t / 0.008)
    return sig * env * attack * vol


def bass(freq: float, dur: float, vol: float = 0.12) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    sig = np.sin(2 * math.pi * freq * t) * 0.8 + np.sin(math.pi * freq * t) * 0.2
    env = np.exp(-t * 4.5)
    return sig * env * vol


def hat(dur: float = 0.05, vol: float = 0.04) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = np.random.randn(n)
    return noise * np.exp(-t * 55) * vol


def make_cheerful_bgm(seconds: float = 18.0) -> None:
    """欢快轻音乐：约 120BPM，C 大调，ukulele/木琴感。"""
    rng = random.Random(21)
    np.random.seed(21)
    n = int(seconds * SR)
    out = np.zeros(n)
    bpm = 118
    beat = 60.0 / bpm
    # C major: C D E F G A B C
    scale = [261.63, 293.66, 329.63, 349.23, 392.00, 440.00, 493.88, 523.25]
    # cheerful motifs (scale degrees)
    motifs = [
        [0, 2, 4, 7, 4, 2],
        [4, 5, 7, 5, 4, 2, 0],
        [0, 4, 7, 4, 5, 4, 2, 0],
        [2, 4, 5, 7, 5, 4],
        [0, 2, 0, 4, 7, 4],
    ]
    bass_deg = [0, 4, 5, 3]  # C G A F vibe via degrees approx

    t0 = 0.0
    bar = 0
    while t0 < seconds - 0.3:
        motif = motifs[bar % len(motifs)]
        # melody
        for i, deg in enumerate(motif):
            f = scale[deg % len(scale)] * (2 if deg >= 7 else 1)
            if deg >= 7:
                f = scale[deg - 7] * 2
            note_dur = beat * (0.45 if i < len(motif) - 1 else 0.7)
            note = pluck(f, note_dur, vol=0.13 + 0.02 * (i % 2), bright=0.55)
            i0 = int((t0 + i * beat * 0.5) * SR)
            i1 = min(n, i0 + len(note))
            if i0 < n:
                out[i0:i1] += note[: i1 - i0]
        # bass on beats 1 and 3
        for b_i, off in enumerate((0.0, beat * 2)):
            bd = bass_deg[(bar + b_i) % len(bass_deg)]
            bf = scale[bd] / 2
            bn = bass(bf, beat * 1.2, vol=0.11)
            i0 = int((t0 + off) * SR)
            i1 = min(n, i0 + len(bn))
            if i0 < n:
                out[i0:i1] += bn[: i1 - i0]
        # light hats
        for k in range(8):
            if rng.random() < 0.85:
                h = hat(0.04, vol=0.028 if k % 2 == 0 else 0.018)
                i0 = int((t0 + k * beat * 0.5) * SR)
                i1 = min(n, i0 + len(h))
                if i0 < n:
                    out[i0:i1] += h[: i1 - i0]
        # sparkle high fifth occasionally
        if bar % 2 == 0:
            spark = pluck(scale[4] * 2, beat * 0.35, vol=0.06, bright=0.8)
            i0 = int((t0 + beat * 1.5) * SR)
            i1 = min(n, i0 + len(spark))
            if i0 < n:
                out[i0:i1] += spark[: i1 - i0]

        t0 += beat * 4
        bar += 1

    # soft airy pad under
    t = np.arange(n) / SR
    pad = 0.025 * np.sin(2 * math.pi * 196 * t) + 0.018 * np.sin(2 * math.pi * 246.94 * t)
    pad *= 0.6 + 0.4 * np.sin(2 * math.pi * t / 8)
    out += pad

    fade = int(0.35 * SR)
    out[:fade] *= np.linspace(0, 1, fade)
    out[-fade:] *= np.linspace(1, 0, fade)
    peak = np.max(np.abs(out)) or 1
    out = out / peak * 0.42
    write_wav(OUT / "bgm_soft.wav", out)


def make_soft_sleep() -> None:
    n = int(1.0 * SR)
    t = np.arange(n) / SR
    noise = np.convolve(np.random.randn(n), np.ones(50) / 50, mode="same")
    sig = noise * (np.sin(math.pi * t) ** 1.4) * 0.12
    write_wav(OUT / "sleep_sigh.wav", sig)


if __name__ == "__main__":
    make_cheerful_bgm(18.0)
    make_soft_sleep()
    print("done")
