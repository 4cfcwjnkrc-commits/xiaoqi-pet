"""
把照片抠成透明精灵。
用法: python make_pet_from_photo.py [照片路径]
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

ROOT = Path(__file__).resolve().parent
CUSTOM = ROOT / "assets" / "custom"
DEFAULT_SRC = ROOT / "assets" / "source_dog.png"
OUT_SIZE = 220


def remove_background(img: Image.Image) -> Image.Image:
    from rembg import new_session, remove

    session = new_session("u2net")
    return remove(img.convert("RGBA"), session=session).convert("RGBA")


def isolate_dog(img: Image.Image) -> Image.Image:
    """
    整图 rembg 后：裁掉右侧包，清底部黑椅与木色残渣。
    不做洪水填充（会误伤卷毛）。
    """
    w, h = img.size
    # 包在右，狗在左：略宽一点以免切脸
    cut = img.crop((0, 0, min(w, int(w * 0.66)), min(h, int(h * 0.86))))
    arr = np.asarray(cut).copy()
    hh, ww = arr.shape[:2]
    r, g, b, a = [arr[:, :, i].astype(np.int16) for i in range(4)]
    luma = 0.3 * r + 0.59 * g + 0.11 * b
    xs = np.broadcast_to(np.arange(ww), (hh, ww))
    ys = np.broadcast_to(np.arange(hh)[:, None], (hh, ww))

    # 底部黑座椅
    bench = (luma < 26) & (a > 40) & (ys > int(hh * 0.86))
    # 左下木色/阴影残块
    wood = (a > 20) & (r > 90) & (g > 70) & (b < 100) & (r > b + 15) & (xs < ww * 0.35) & (ys > hh * 0.70)
    # 右缘半透明碎边（包残留）
    right_fringe = (xs > ww * 0.92) & (a < 200)

    drop = bench | wood | right_fringe
    drop = (
        np.asarray(
            Image.fromarray((drop.astype(np.uint8) * 255), "L").filter(ImageFilter.MaxFilter(5))
        )
        > 0
    )
    arr[:, :, 3] = np.where(drop, 0, arr[:, :, 3])

    alpha = Image.fromarray(arr[:, :, 3], "L")
    alpha = alpha.filter(ImageFilter.GaussianBlur(0.9))
    arr[:, :, 3] = np.asarray(alpha)
    # 半透明黑晕提亮
    soft = (arr[:, :, 3] > 0) & (arr[:, :, 3] < 140)
    for c in range(3):
        ch = arr[:, :, c].astype(np.float32)
        arr[:, :, c] = np.clip(np.where(soft & (ch < 28), ch + 24, ch), 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def trim(img: Image.Image, pad: int = 16) -> Image.Image:
    bb = img.split()[-1].point(lambda p: 255 if p > 14 else 0).getbbox()
    if not bb:
        return img
    l, t, r, b = bb
    return img.crop(
        (max(0, l - pad), max(0, t - pad), min(img.width, r + pad), min(img.height, b + pad))
    )


def fit_square(img: Image.Image, size: int = OUT_SIZE) -> Image.Image:
    img = trim(img)
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    img.thumbnail((size - 2, size - 2), Image.Resampling.LANCZOS)
    canvas.paste(img, ((size - img.width) // 2, size - img.height - 1), img)
    return canvas


def bob(img: Image.Image, dy: int) -> Image.Image:
    c = Image.new("RGBA", img.size, (0, 0, 0, 0))
    c.paste(img, (0, dy), img)
    return c


def sway(img: Image.Image, dx: int) -> Image.Image:
    c = Image.new("RGBA", img.size, (0, 0, 0, 0))
    c.paste(img, (dx, 0), img)
    return c


def squash(img: Image.Image, ys: float, xs: float = 1.0) -> Image.Image:
    w, h = img.size
    nw, nh = max(1, int(w * xs)), max(1, int(h * ys))
    r = img.resize((nw, nh), Image.Resampling.LANCZOS)
    c = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    c.paste(r, ((w - nw) // 2, h - nh), r)
    return c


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
    lifted = bob(img, -10)
    ov = Image.new("RGBA", lifted.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    hx, hy = int(lifted.width * 0.72), int(lifted.height * 0.12)
    d.ellipse([hx, hy, hx + 11, hy + 11], fill=(255, 95, 125, 235))
    d.ellipse([hx + 8, hy, hx + 19, hy + 11], fill=(255, 95, 125, 235))
    d.polygon([(hx, hy + 6), (hx + 19, hy + 6), (hx + 9, hy + 18)], fill=(255, 95, 125, 235))
    return Image.alpha_composite(lifted, ov)


def generate(src: Path) -> Path:
    CUSTOM.mkdir(parents=True, exist_ok=True)
    print(f"读取: {src}")
    raw = Image.open(src).convert("RGBA")
    # 已有透明通道的成品图（如 remove.bg）直接用，不再二次 rembg
    alpha = np.asarray(raw.split()[-1])
    already_cut = float((alpha == 0).mean()) > 0.15 and float((alpha > 200).mean()) > 0.05
    if already_cut:
        print("检测到透明抠图，跳过 rembg…")
        cut = raw
        # 轻柔修边
        arr = np.asarray(cut).copy()
        soft = (arr[:, :, 3] > 0) & (arr[:, :, 3] < 180)
        for c in range(3):
            ch = arr[:, :, c].astype(np.float32)
            arr[:, :, c] = np.clip(np.where(soft & (ch < 40), ch + 20, ch), 0, 255).astype(np.uint8)
        alpha_img = Image.fromarray(arr[:, :, 3], "L").filter(ImageFilter.GaussianBlur(0.6))
        arr[:, :, 3] = np.asarray(alpha_img)
        cut = Image.fromarray(arr, "RGBA")
    else:
        print("抠图中…")
        cut = remove_background(raw)
        cut.save(CUSTOM / "_cutout_raw.png")
        cut = isolate_dog(cut)
    cut.save(CUSTOM / "_cutout.png")

    base = fit_square(cut)
    base = ImageEnhance.Contrast(base).enhance(1.04)
    base = ImageEnhance.Color(base).enhance(1.05)

    specs = [(0, 1.0, 1.0), (-4, 0.97, 1.03), (0, 1.0, 1.0), (-3, 0.98, 1.02)]
    for i, (dy, ys, xs) in enumerate(specs):
        squash(bob(base, dy), ys, xs).save(CUSTOM / f"walk_{i}.png")
    blinked = blink_frame(base)
    for i, (dy, ys, xs) in enumerate(specs):
        squash(bob(blinked if i == 1 else base, dy), ys, xs).save(CUSTOM / f"walk_blink_{i}.png")
    for i, dx in enumerate((-5, 0, 5, 0)):
        sway(base, dx).save(CUSTOM / f"idle_{i}.png")
        sway(blinked if i == 1 else base, dx).save(CUSTOM / f"idle_blink_{i}.png")
    happy = happy_frame(base)
    for i in range(4):
        happy.save(CUSTOM / f"happy_{i}.png")

    base.save(CUSTOM / "preview.png")
    qa = Image.new("RGBA", base.size, (40, 180, 90, 255))
    qa.alpha_composite(base)
    qa.convert("RGB").save(CUSTOM / "_check_preview.jpg", quality=92)
    print(f"完成: {CUSTOM}")
    return CUSTOM


if __name__ == "__main__":
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_SRC
    if not src.exists():
        print(f"找不到: {src}")
        sys.exit(1)
    generate(src)
