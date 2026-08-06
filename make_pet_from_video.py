"""
从短视频抽帧抠图，生成会「真动」的桌面宠物精灵。
用法:
  python make_pet_from_video.py 视频.mp4
  python make_pet_from_video.py 视频.mp4 --frames 12 --flip
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

ROOT = Path(__file__).resolve().parent
CUSTOM = ROOT / "assets" / "custom"
OUT_SIZE = 220


def remove_background(img: Image.Image) -> Image.Image:
    from rembg import new_session, remove

    if not hasattr(remove_background, "_session"):
        remove_background._session = new_session("u2net")  # type: ignore[attr-defined]
    session = remove_background._session  # type: ignore[attr-defined]
    return remove(img.convert("RGBA"), session=session).convert("RGBA")


def trim(img: Image.Image, pad: int = 12) -> Image.Image:
    bb = img.split()[-1].point(lambda p: 255 if p > 18 else 0).getbbox()
    if not bb:
        return img
    l, t, r, b = bb
    return img.crop(
        (max(0, l - pad), max(0, t - pad), min(img.width, r + pad), min(img.height, b + pad))
    )


def fit_square(img: Image.Image, size: int = OUT_SIZE) -> Image.Image:
    img = trim(img)
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    img.thumbnail((size - 4, size - 4), Image.Resampling.LANCZOS)
    # 贴底居中，走路时脚底更稳
    canvas.paste(img, ((size - img.width) // 2, size - img.height - 2), img)
    return canvas


def soft_edge(img: Image.Image) -> Image.Image:
    arr = np.asarray(img).copy()
    alpha = Image.fromarray(arr[:, :, 3], "L").filter(ImageFilter.GaussianBlur(0.7))
    arr[:, :, 3] = np.asarray(alpha)
    soft = (arr[:, :, 3] > 0) & (arr[:, :, 3] < 160)
    for c in range(3):
        ch = arr[:, :, c].astype(np.float32)
        arr[:, :, c] = np.clip(np.where(soft & (ch < 35), ch + 18, ch), 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def scrub_props(img: Image.Image) -> Image.Image:
    """去掉牵引绳、平坦背景残块；保留灰色卷毛（不按暗度误删）。"""
    from scipy import ndimage

    arr = np.asarray(img.convert("RGBA")).copy().astype(np.float32)
    h, w = arr.shape[:2]
    r, g, b, a = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2], arr[:, :, 3]
    ys = np.broadcast_to(np.arange(h)[:, None], (h, w))
    xs = np.broadcast_to(np.arange(w), (h, w))
    luma = 0.3 * r + 0.59 * g + 0.11 * b
    mean = ndimage.uniform_filter(luma, size=7)
    mean2 = ndimage.uniform_filter(luma * luma, size=7)
    var = np.maximum(mean2 - mean * mean, 0)

    orange = (
        (a > 5)
        & (r > 140)
        & (g > 40)
        & (b < 100)
        & (r > g + 20)
        & (r > b + 40)
        & (ys > h * 0.5)
    )
    flat = (a > 5) & (var < 180) & (
        ((luma < 95) & ((xs < w * 0.36) | (xs > w * 0.75) | (ys > h * 0.9)))
        | (
            (r > 55)
            & (r < 175)
            & (g > 30)
            & (g < 130)
            & (b < 100)
            & (r > b + 12)
            & (ys < h * 0.5)
            & (var < 220)
        )
    )
    a = np.where(orange | flat, 0, a)
    mask = a > 20
    lab, n = ndimage.label(mask)
    if n:
        counts = ndimage.sum(mask, lab, index=range(1, n + 1))
        keep = lab == (int(np.argmax(counts)) + 1)
        keep = ndimage.binary_dilation(keep, iterations=1)
        a = np.where(keep, a, 0)
    a = np.where(a < 16, 0, a)
    out = np.stack([r, g, b, a], axis=-1).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def blink_frame(img: Image.Image) -> Image.Image:
    out = img.copy()
    ov = Image.new("RGBA", out.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    cy = int(out.height * 0.34)
    for cx in (int(out.width * 0.42), int(out.width * 0.56)):
        d.ellipse([cx - 5, cy - 2, cx + 5, cy + 3], fill=(28, 28, 32, 200))
        d.arc([cx - 6, cy - 1, cx + 6, cy + 4], 0, 180, fill=(18, 18, 22, 255), width=2)
    return Image.alpha_composite(out, ov)


def happy_frame(img: Image.Image) -> Image.Image:
    c = Image.new("RGBA", img.size, (0, 0, 0, 0))
    c.paste(img, (0, -8), img)
    ov = Image.new("RGBA", c.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    hx, hy = int(c.width * 0.72), int(c.height * 0.10)
    d.ellipse([hx, hy, hx + 11, hy + 11], fill=(255, 95, 125, 235))
    d.ellipse([hx + 8, hy, hx + 19, hy + 11], fill=(255, 95, 125, 235))
    d.polygon([(hx, hy + 6), (hx + 19, hy + 6), (hx + 9, hy + 18)], fill=(255, 95, 125, 235))
    return Image.alpha_composite(c, ov)


def extract_bgr_frames(video: Path, count: int) -> list[Image.Image]:
    import cv2

    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise RuntimeError(f"无法打开视频: {video}")
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 24)
    print(f"视频: {total} 帧, {fps:.1f} fps")

    if total <= 0:
        # 逐帧读到列表再采样
        raw: list[np.ndarray] = []
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            raw.append(frame)
        cap.release()
        if not raw:
            raise RuntimeError("视频没有可读帧")
        idxs = np.linspace(0, len(raw) - 1, num=min(count, len(raw)), dtype=int)
        frames_bgr = [raw[i] for i in idxs]
    else:
        # 避开首尾可能的黑帧/转场
        lo = max(0, int(total * 0.08))
        hi = max(lo + 1, int(total * 0.92))
        idxs = np.linspace(lo, hi - 1, num=min(count, hi - lo), dtype=int)
        frames_bgr = []
        for i in idxs:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(i))
            ok, frame = cap.read()
            if ok and frame is not None:
                frames_bgr.append(frame)
        cap.release()
        if not frames_bgr:
            raise RuntimeError("未能抽取到有效帧")

    out: list[Image.Image] = []
    for fr in frames_bgr:
        rgb = cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)
        out.append(Image.fromarray(rgb).convert("RGBA"))
    return out


def alpha_coverage(img: Image.Image) -> float:
    a = np.asarray(img.split()[-1])
    return float((a > 30).mean())


def pick_indices(n: int, k: int) -> list[int]:
    if n <= k:
        return list(range(n))
    return sorted(set(int(i) for i in np.linspace(0, n - 1, num=k)))


def generate(
    video: Path,
    frame_count: int = 12,
    flip: bool = False,
    only: str | None = None,
    scrub: bool = True,
) -> Path:
    CUSTOM.mkdir(parents=True, exist_ok=True)
    print(f"读取视频: {video}")
    raw_frames = extract_bgr_frames(video, frame_count)
    print(f"抽取 {len(raw_frames)} 帧，开始抠图（较慢，请稍候）…")

    cutouts: list[Image.Image] = []
    for i, fr in enumerate(raw_frames):
        print(f"  抠图 {i + 1}/{len(raw_frames)}…")
        cut = soft_edge(remove_background(fr))
        if scrub:
            cut = scrub_props(cut)
        cut = fit_square(cut)
        if flip:
            cut = cut.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        cut = ImageEnhance.Contrast(cut).enhance(1.03)
        cut = ImageEnhance.Color(cut).enhance(1.04)
        cutouts.append(cut)
        cut.save(CUSTOM / f"_video_frame_{i}.png")

    # 丢掉几乎没抠出主体的帧
    scored = [(alpha_coverage(im), im) for im in cutouts]
    scored = [p for p in scored if p[0] > 0.04]
    if len(scored) < 2:
        scored = [(alpha_coverage(im), im) for im in cutouts]
    scored.sort(key=lambda x: x[0], reverse=True)
    # 按时间顺序重排：保留覆盖够的，再按原始顺序
    keep = [im for cov, im in scored if cov > 0.05] or [im for _, im in scored]
    # 恢复近似时间顺序：用文件序号已经在 cutouts 里
    ordered = [im for im in cutouts if im in keep]
    if len(ordered) < 2:
        ordered = cutouts

    actions = {only} if only else {"walk", "idle", "happy"}

    if "walk" in actions:
        walk_idx = pick_indices(len(ordered), 4)
        walk = [ordered[i] for i in walk_idx]
        for i, im in enumerate(walk):
            im.save(CUSTOM / f"walk_{i}.png")
            blink_frame(im).save(CUSTOM / f"walk_blink_{i}.png")
    else:
        walk = []
        for i in range(4):
            p = CUSTOM / f"walk_{i}.png"
            if p.exists():
                walk.append(Image.open(p).convert("RGBA"))

    if "idle" in actions:
        idle_idx = pick_indices(len(ordered), min(4, len(ordered)))
        idle = [ordered[i] for i in idle_idx]
        while len(idle) < 4:
            idle.append(idle[len(idle) % max(1, len(idle))])
        for i, im in enumerate(idle[:4]):
            im.save(CUSTOM / f"idle_{i}.png")
            blink_frame(im).save(CUSTOM / f"idle_blink_{i}.png")

    if "happy" in actions:
        src_happy = walk[min(1, len(walk) - 1)] if walk else ordered[len(ordered) // 2]
        happy = happy_frame(src_happy)
        for i in range(4):
            # 轻微上下，保留视频真实外形
            bob = Image.new("RGBA", happy.size, (0, 0, 0, 0))
            bob.paste(happy, (0, -2 * (i % 2)), happy)
            bob.save(CUSTOM / f"happy_{i}.png")

    preview_src = ordered[0]
    if walk:
        preview_src = walk[0]
    preview_src.save(CUSTOM / "preview.png")
    qa = Image.new("RGBA", preview_src.size, (40, 180, 90, 255))
    qa.alpha_composite(preview_src)
    qa.convert("RGB").save(CUSTOM / "_check_preview.jpg", quality=92)

    print(f"完成: 已写入 {', '.join(sorted(actions))} → {CUSTOM}")
    print("提示: 若朝向反了，加 --flip 再跑一次；然后重启宠物或托盘「重新加载素材」。")
    return CUSTOM


def main() -> None:
    ap = argparse.ArgumentParser(description="视频 → 桌面宠物精灵")
    ap.add_argument("video", nargs="?", help="视频路径 mp4/mov/webm")
    ap.add_argument("--frames", type=int, default=12, help="抽取帧数（默认 12）")
    ap.add_argument("--flip", action="store_true", help="水平镜像（让角色朝右）")
    ap.add_argument(
        "--only",
        choices=("walk", "idle", "happy"),
        help="只更新某一类动作（例如挠头视频用 idle）",
    )
    ap.add_argument(
        "--no-scrub",
        action="store_true",
        help="跳过激进去杂（3D/灰色卷毛视频建议开启）",
    )
    args = ap.parse_args()
    if not args.video:
        print("用法: python make_pet_from_video.py 你的视频.mp4")
        sys.exit(1)
    src = Path(args.video)
    if not src.exists():
        print(f"找不到: {src}")
        sys.exit(1)
    generate(
        src,
        frame_count=max(4, args.frames),
        flip=args.flip,
        only=args.only,
        scrub=not args.no_scrub,
    )


if __name__ == "__main__":
    main()
