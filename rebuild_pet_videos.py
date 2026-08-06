"""
用「歪头杀.mp4」重做全部精灵，废弃旧豆包视频素材。
用法: python rebuild_pet_videos.py
"""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
from scipy import ndimage

ROOT = Path(__file__).resolve().parent
CUSTOM = ROOT / "assets" / "custom"
WEB = ROOT / "web" / "sprites"
DOCS = ROOT / "docs" / "sprites"
OUT = 256
VIDEO = ROOT / "歪头杀.mp4"

# 清理的旧前缀
PREFIXES = (
    "idle",
    "idle_blink",
    "walk",
    "walk_blink",
    "happy",
    "sleep",
    "jump",
    "preview",
)


def get_session():
    from rembg import new_session

    if not hasattr(get_session, "_s"):
        try:
            get_session._s = new_session("isnet-general-use")
        except Exception:
            get_session._s = new_session("u2net")
    return get_session._s


def rembg_cut(img: Image.Image) -> Image.Image:
    from rembg import remove

    return remove(img.convert("RGBA"), session=get_session()).convert("RGBA")


def heal_alpha(img: Image.Image) -> Image.Image:
    arr = np.asarray(img.convert("RGBA")).copy()
    a = arr[:, :, 3]
    mask = a > 35
    closed = ndimage.binary_closing(mask, iterations=3)
    closed = ndimage.binary_dilation(closed, iterations=1)
    dist = ndimage.distance_transform_edt(~mask)
    fill = closed & (~mask) & (dist <= 8)
    if fill.any():
        for c in range(3):
            ch = arr[:, :, c].astype(np.float32)
            blurred = ndimage.uniform_filter(np.where(mask, ch, 0), size=7)
            weight = ndimage.uniform_filter(mask.astype(np.float32), size=7)
            filled = np.where(weight > 0.05, blurred / np.maximum(weight, 1e-3), ch)
            arr[:, :, c] = np.where(fill, filled, ch).clip(0, 255).astype(np.uint8)
        arr[:, :, 3] = np.where(fill, 230, a)
    alpha = Image.fromarray(arr[:, :, 3], "L").filter(ImageFilter.GaussianBlur(0.45))
    arr[:, :, 3] = np.asarray(alpha)
    return Image.fromarray(arr, "RGBA")


def extract_frames(video: Path, count: int) -> list[Image.Image]:
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise RuntimeError(f"无法打开: {video}")
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 24)
    print(f"{video.name}: {total}帧 {fps:.1f}fps → 抽 {count}")

    lo = max(0, int(total * 0.05))
    hi = max(lo + 1, int(total * 0.95))
    idxs = np.linspace(lo, hi - 1, num=min(count, hi - lo), dtype=int)
    # 去重并保持顺序
    idxs = list(dict.fromkeys(int(i) for i in idxs))
    frames = []
    for i in idxs:
        cap.set(cv2.CAP_PROP_POS_FRAMES, i)
        ok, fr = cap.read()
        if ok and fr is not None:
            rgb = cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)
            frames.append(Image.fromarray(rgb).convert("RGBA"))
    cap.release()
    return frames


def bbox(img: Image.Image, thr: int = 18) -> tuple[int, int, int, int] | None:
    a = np.asarray(img.split()[-1])
    ys, xs = np.where(a > thr)
    if len(xs) == 0:
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def align_sequence(cutouts: list[Image.Image], size: int = OUT) -> list[Image.Image]:
    valid = [(im, b) for im in cutouts if (b := bbox(im))]
    if not valid:
        return cutouts
    heights = [b[3] - b[1] for _, b in valid]
    target_h = int(size * 0.92)
    scale = target_h / max(heights)
    aligned = []
    for im, b in valid:
        crop = im.crop(b)
        nw = max(1, int(crop.width * scale))
        nh = max(1, int(crop.height * scale))
        crop = crop.resize((nw, nh), Image.Resampling.LANCZOS)
        canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        canvas.paste(crop, ((size - nw) // 2, size - nh - 2), crop)
        canvas = ImageEnhance.Contrast(canvas).enhance(1.03)
        canvas = ImageEnhance.Color(canvas).enhance(1.04)
        aligned.append(canvas)
    return aligned


def clear_old(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for p in folder.glob("*"):
        if not p.is_file():
            continue
        name = p.name
        if name.startswith("_"):
            p.unlink(missing_ok=True)
            continue
        for pref in PREFIXES:
            if name == f"{pref}.png" or name.startswith(f"{pref}_"):
                p.unlink(missing_ok=True)
                break


def save_seq(prefix: str, frames: list[Image.Image], folders: list[Path]) -> None:
    for folder in folders:
        folder.mkdir(parents=True, exist_ok=True)
        for i, im in enumerate(frames):
            im.save(folder / f"{prefix}_{i}.png")


def blink_frame(img: Image.Image) -> Image.Image:
    from PIL import ImageDraw

    out = img.copy()
    ov = Image.new("RGBA", out.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    cy = int(out.height * 0.36)
    for cx in (int(out.width * 0.42), int(out.width * 0.56)):
        d.ellipse([cx - 5, cy - 2, cx + 5, cy + 3], fill=(28, 28, 32, 200))
    return Image.alpha_composite(out, ov)


def pick(seq: list[Image.Image], n: int) -> list[Image.Image]:
    if not seq:
        return []
    if len(seq) <= n:
        out = list(seq)
        while len(out) < n:
            out.append(seq[len(out) % len(seq)])
        return out
    idxs = np.linspace(0, len(seq) - 1, num=n, dtype=int)
    return [seq[int(i)] for i in idxs]


def main() -> None:
    if not VIDEO.exists():
        raise SystemExit(f"找不到视频: {VIDEO}")

    dests = [CUSTOM, WEB, DOCS]
    for d in dests:
        clear_old(d)

    raw = extract_frames(VIDEO, 14)
    cuts = []
    for i, fr in enumerate(raw):
        print(f"抠图 {i + 1}/{len(raw)}")
        cut = heal_alpha(rembg_cut(fr))
        a = np.asarray(cut.split()[-1])
        if (a > 30).mean() < 0.03:
            print("  跳过空帧")
            continue
        cuts.append(cut)
        cut.save(CUSTOM / f"_raw_{i}.png")

    frames = align_sequence(cuts)
    if len(frames) < 4:
        raise SystemExit("有效帧太少，请换视频或检查抠图")

    print(f"有效对齐帧: {len(frames)}")

    # 歪头循环 → idle（连贯时间序）
    idle = pick(frames, 8)
    save_seq("idle", idle, dests)
    save_seq(
        "idle_blink",
        [blink_frame(im) if i % 3 == 1 else im for i, im in enumerate(idle)],
        [CUSTOM],
    )

    # 走路暂用同一序列抽 4 帧（等有走路视频再换）
    walk = pick(frames, 4)
    save_seq("walk", walk, dests)
    save_seq(
        "walk_blink",
        [blink_frame(im) if i == 1 else im for i, im in enumerate(walk)],
        [CUSTOM],
    )

    # 开心 / 蹦跳：取动作幅度较大的中后段
    mid = frames[len(frames) // 3 :]
    happy = pick(mid or frames, 4)
    jump = pick(mid or frames, 8)
    save_seq("happy", happy, dests)
    save_seq("jump", jump, dests)

    # 睡觉：偏静态的前几帧 + 略暗（桌面端还会叠 Zzz）
    sleep = pick(frames[: max(4, len(frames) // 2)], 6)
    save_seq("sleep", sleep, dests)

    preview = idle[0]
    for d in dests:
        preview.save(d / "preview.png")

    print("完成：已用「歪头杀」重写 idle/walk/happy/jump/sleep")
    print("旧豆包视频素材已不再使用。请强刷网页或重启桌面宠物。")


if __name__ == "__main__":
    main()
