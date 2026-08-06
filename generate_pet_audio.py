"""生成小七桌宠音效（纯 Python，无 ffmpeg）：轻柔 BGM + 几段小狗叫声。"""
from __future__ import annotations

import math
import random
import struct
import wave
from pathlib import Path

import numpy as np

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
    print("wrote", path, f"{len(samples)/sr:.2f}s")


def env_adsr(n: int, a=0.01, d=0.05, s=0.5, r=0.08, sr=SR) -> np.ndarray:
    ea, ed, er = int(a * sr), int(d * sr), int(r * sr)
    es = max(0, n - ea - ed - er)
    parts = []
    if ea:
        parts.append(np.linspace(0, 1, ea, endpoint=False))
    if ed:
        parts.append(np.linspace(1, s, ed, endpoint=False))
    if es:
        parts.append(np.full(es, s))
    if er:
        parts.append(np.linspace(s, 0, er))
    e = np.concatenate(parts) if parts else np.zeros(0)
    if len(e) < n:
        e = np.pad(e, (0, n - len(e)))
    return e[:n]


def tone(freq: float, dur: float, vol=0.2, wave_kind="sine") -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    if wave_kind == "tri":
        sig = 2 * np.abs(2 * (t * freq - np.floor(t * freq + 0.5))) - 1
    elif wave_kind == "soft":
        sig = np.sin(2 * math.pi * freq * t) * 0.7 + np.sin(4 * math.pi * freq * t) * 0.2
    else:
        sig = np.sin(2 * math.pi * freq * t)
    return sig * env_adsr(n, 0.01, 0.04, 0.55, max(0.04, dur * 0.35)) * vol


def bark_yap(pitch=880.0, dur=0.14, vol=0.45) -> np.ndarray:
    """短促可爱的『汪』：下滑噪声+共振。"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    # 基频下滑
    f = pitch * (1.0 - 0.35 * t / max(dur, 1e-6))
    phase = 2 * math.pi * np.cumsum(f) / SR
    body = np.sin(phase) * 0.55 + np.sin(2 * phase) * 0.25
    # 一点点噪声形成齿音感
    noise = np.random.randn(n) * 0.12
    noise *= np.exp(-t * 18)
    sig = (body + noise) * env_adsr(n, 0.005, 0.03, 0.45, 0.06) * vol
    return sig


def make_bark(name: str, pitches: list[float], gaps: float = 0.06) -> None:
    chunks = []
    for i, p in enumerate(pitches):
        chunks.append(bark_yap(p, dur=0.11 + random.random() * 0.04, vol=0.42))
        if i < len(pitches) - 1:
            chunks.append(np.zeros(int(gaps * SR)))
    # 尾音淡出
    chunks.append(np.zeros(int(0.05 * SR)))
    write_wav(OUT / name, np.concatenate(chunks))


def make_excited() -> None:
    pitches = [920, 780, 980, 860]
    chunks = []
    for i, p in enumerate(pitches):
        chunks.append(bark_yap(p, dur=0.1, vol=0.4))
        chunks.append(np.zeros(int((0.045 + 0.02 * (i % 2)) * SR)))
    write_wav(OUT / "bark_excited.wav", np.concatenate(chunks))


def make_bgm(seconds: float = 16.0) -> None:
    """轻柔循环：五声音阶拨弦 + 低频垫。"""
    n = int(seconds * SR)
    out = np.zeros(n)
    scale = [261.63, 293.66, 329.63, 392.00, 440.00, 523.25]  # C major pent-ish
    rng = random.Random(7)
    # soft pad
    t = np.arange(n) / SR
    pad = (
        0.04 * np.sin(2 * math.pi * 130.81 * t)
        + 0.03 * np.sin(2 * math.pi * 196.00 * t)
        + 0.02 * np.sin(2 * math.pi * 164.81 * t)
    )
    pad *= 0.5 + 0.5 * np.sin(2 * math.pi * t / seconds)
    out += pad

    # plucked notes every ~0.5s
    step = 0.5
    t0 = 0.0
    while t0 < seconds - 0.4:
        f = scale[rng.randrange(len(scale))]
        note = tone(f, 0.55, vol=0.07, wave_kind="soft")
        # occasional higher harmony
        if rng.random() < 0.35:
            harm = tone(f * 1.5, 0.45, vol=0.035, wave_kind="soft")
            if len(harm) < len(note):
                harm = np.pad(harm, (0, len(note) - len(harm)))
            note = note + harm[: len(note)]
        i0 = int(t0 * SR)
        i1 = min(n, i0 + len(note))
        out[i0:i1] += note[: i1 - i0]
        t0 += step * (0.85 + rng.random() * 0.4)

    # gentle noise bed
    out += np.random.randn(n) * 0.004
    # fade edges for seamless-ish loop
    fade = int(0.4 * SR)
    out[:fade] *= np.linspace(0, 1, fade)
    out[-fade:] *= np.linspace(1, 0, fade)
    # normalize soft
    peak = np.max(np.abs(out)) or 1
    out = out / peak * 0.28
    write_wav(OUT / "bgm_soft.wav", out)


def make_sleep() -> None:
    """轻轻呼气声，睡觉用。"""
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    noise = np.random.randn(n)
    # 低通近似：滑动平均
    k = 40
    kernel = np.ones(k) / k
    soft = np.convolve(noise, kernel, mode="same")
    amp = np.sin(math.pi * t / 0.9) ** 1.5
    sig = soft * amp * 0.15
    write_wav(OUT / "sleep_sigh.wav", sig)


def main() -> None:
    random.seed(3)
    np.random.seed(3)
    make_bark("bark_1.wav", [860])
    make_bark("bark_2.wav", [940, 780])
    make_bark("bark_3.wav", [800, 920, 760], gaps=0.05)
    make_excited()
    make_sleep()
    make_bgm(16.0)
    print("done ->", OUT)


if __name__ == "__main__":
    main()
