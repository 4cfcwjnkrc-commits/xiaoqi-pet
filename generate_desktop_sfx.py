"""
生成本地桌宠音效 WAV（纯 numpy + wave，禁止 ffmpeg）。
输出目录: assets/audio/
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import wave

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "assets" / "audio"
SR = 22050


def write_wav(path: Path, samples: np.ndarray, sr: int = SR) -> None:
    samples = np.clip(np.asarray(samples, dtype=np.float64), -1.0, 1.0)
    pcm = (samples * 32767.0).astype(np.int16)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    print(f"  {path.name:22s} {len(samples)/sr:.2f}s")


def env(n: int, a=0.01, r=0.08) -> np.ndarray:
    ea, er = int(a * SR), int(r * SR)
    e = np.ones(n)
    if ea > 0:
        e[:ea] = np.linspace(0, 1, ea)
    if er > 0 and er < n:
        e[-er:] = np.linspace(1, 0, er)
    return e


def breath_loop(seconds: float = 2.4, soft: bool = False) -> np.ndarray:
    """轻柔呼吸 / 熟睡呼吸循环。"""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    # 低频气流感
    noise = np.convolve(np.random.randn(n), np.ones(80) / 80.0, mode="same")
    rate = 0.55 if soft else 0.85
    amp = 0.5 + 0.5 * np.sin(2 * math.pi * rate * t)
    if soft:
        amp = amp ** 1.4
    sig = noise * amp * (0.08 if soft else 0.11)
    # 淡入淡出便于无缝循环
    fade = int(0.15 * SR)
    sig[:fade] *= np.linspace(0, 1, fade)
    sig[-fade:] *= np.linspace(1, 0, fade)
    return sig


def paw_steps(seconds: float = 1.0) -> np.ndarray:
    """木地板轻爪踏循环（约两步）。"""
    n = int(seconds * SR)
    out = np.zeros(n)
    # 两声踏步
    for i, center in enumerate((0.18, 0.55)):
        c = int(center * SR)
        length = int(0.06 * SR)
        t = np.arange(length) / SR
        thump = np.sin(2 * math.pi * (180 + i * 20) * t) * np.exp(-t * 55)
        wood = np.convolve(np.random.randn(length), np.ones(12) / 12, mode="same")
        wood *= np.exp(-t * 40) * 0.35
        clip = (thump * 0.55 + wood) * 0.35
        a, b = max(0, c), min(n, c + length)
        out[a:b] += clip[: b - a]
    fade = int(0.05 * SR)
    out[:fade] *= np.linspace(0, 1, fade)
    out[-fade:] *= np.linspace(1, 0, fade)
    return out


def pant_loop(seconds: float = 1.2) -> np.ndarray:
    """轻微喘气。"""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    noise = np.convolve(np.random.randn(n), np.ones(35) / 35.0, mode="same")
    gate = (np.sin(2 * math.pi * 2.2 * t) ** 2) * (0.55 + 0.45 * np.sin(2 * math.pi * 1.1 * t))
    sig = noise * gate * 0.09
    fade = int(0.08 * SR)
    sig[:fade] *= np.linspace(0, 1, fade)
    sig[-fade:] *= np.linspace(1, 0, fade)
    return sig


def jump_whoosh() -> np.ndarray:
    """起跳轻呼一声。"""
    n = int(0.22 * SR)
    t = np.arange(n) / SR
    f = 420 * (1.0 + 0.8 * t / 0.22)
    phase = 2 * math.pi * np.cumsum(f) / SR
    sig = np.sin(phase) * np.exp(-t * 10) * 0.28
    noise = np.random.randn(n) * np.exp(-t * 18) * 0.06
    return (sig + noise) * env(n, 0.005, 0.05)


def land_tap() -> np.ndarray:
    """落地啪嗒。"""
    n = int(0.16 * SR)
    t = np.arange(n) / SR
    thump = np.sin(2 * math.pi * 140 * t) * np.exp(-t * 48) * 0.4
    click = np.sin(2 * math.pi * 520 * t) * np.exp(-t * 70) * 0.12
    wood = np.convolve(np.random.randn(n), np.ones(8) / 8, mode="same") * np.exp(-t * 35) * 0.1
    return thump + click + wood


def fur_rustle() -> np.ndarray:
    """毛发摩擦（挠头）。"""
    n = int(0.45 * SR)
    t = np.arange(n) / SR
    noise = np.convolve(np.random.randn(n), np.ones(6) / 6, mode="same")
    mod = 0.4 + 0.6 * (np.sin(2 * math.pi * 9 * t) ** 2)
    return noise * mod * np.exp(-t * 2.2) * 0.16


def stretch_wake() -> np.ndarray:
    """唤醒伸懒腰细碎声。"""
    n = int(0.55 * SR)
    t = np.arange(n) / SR
    noise = np.convolve(np.random.randn(n), np.ones(18) / 18, mode="same")
    squeak = np.sin(2 * math.pi * (280 + 60 * t) * t) * np.exp(-t * 4) * 0.08
    return (noise * (0.3 + 0.7 * t) * np.exp(-t * 1.5) * 0.12) + squeak


def soft_bark() -> np.ndarray:
    """软萌短促叫声（点击）。"""
    chunks = []
    for pitch, dur in ((780, 0.09), (920, 0.08)):
        n = int(dur * SR)
        t = np.arange(n) / SR
        f = pitch * (1.0 - 0.25 * t / dur)
        phase = 2 * math.pi * np.cumsum(f) / SR
        body = np.sin(phase) * 0.5 + np.sin(2 * phase) * 0.2
        noise = np.random.randn(n) * np.exp(-t * 22) * 0.08
        chunks.append((body + noise) * env(n, 0.004, 0.04) * 0.38)
        chunks.append(np.zeros(int(0.04 * SR)))
    return np.concatenate(chunks)


def main() -> None:
    np.random.seed(42)
    print("generating assets/audio ...")
    write_wav(OUT / "idle_breath.wav", breath_loop(2.4, soft=False))
    write_wav(OUT / "sleep_breath.wav", breath_loop(3.0, soft=True))
    write_wav(OUT / "run_paw.wav", paw_steps(0.9))
    write_wav(OUT / "run_pant.wav", pant_loop(1.15))
    write_wav(OUT / "jump_start.wav", jump_whoosh())
    write_wav(OUT / "jump_land.wav", land_tap())
    write_wav(OUT / "scratch_fur.wav", fur_rustle())
    write_wav(OUT / "wake_stretch.wav", stretch_wake())
    write_wav(OUT / "click_bark.wav", soft_bark())
    print("done ->", OUT)


if __name__ == "__main__":
    main()
