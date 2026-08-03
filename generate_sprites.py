"""
内置卡通小狗精灵图生成器。
首次运行会自动生成默认素材到 assets/default/。
也可单独执行: python generate_sprites.py
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

SIZE = 128
TRANSPARENT = (0, 0, 0, 0)

# 配色：暖棕卡通狗
FUR = (210, 145, 85, 255)
FUR_DARK = (170, 110, 60, 255)
FUR_LIGHT = (235, 190, 140, 255)
EAR = (160, 95, 55, 255)
NOSE = (45, 35, 35, 255)
EYE = (40, 30, 28, 255)
EYE_WHITE = (255, 255, 255, 255)
CHEEK = (235, 150, 130, 90)
COLLAR = (70, 150, 220, 255)
TAG = (255, 210, 70, 255)
OUTLINE = (90, 55, 30, 255)


def _ellipse(draw: ImageDraw.ImageDraw, box, fill, outline=None, width=2):
    draw.ellipse(box, fill=fill, outline=outline, width=width if outline else 0)


def _new_canvas() -> Image.Image:
    return Image.new("RGBA", (SIZE, SIZE), TRANSPARENT)


def _draw_body(draw: ImageDraw.ImageDraw, walk_phase: int = 0, blink: bool = False):
    """在画布中心画一只侧向右的卡通小狗。walk_phase: 0~3 腿部相位。"""
    # 腿：根据相位轻微错位
    leg_offsets = [
        (0, 2, -2, 0),
        (-2, 0, 0, 2),
        (0, -2, 2, 0),
        (2, 0, 0, -2),
    ]
    fl, fr, bl, br = leg_offsets[walk_phase % 4]

    # 后腿
    _ellipse(draw, [38 + bl, 88, 52 + bl, 112], FUR_DARK, OUTLINE)
    _ellipse(draw, [52 + br, 90, 66 + br, 114], FUR_DARK, OUTLINE)
    # 前腿
    _ellipse(draw, [78 + fl, 88, 92 + fl, 112], FUR, OUTLINE)
    _ellipse(draw, [92 + fr, 90, 106 + fr, 114], FUR, OUTLINE)

    # 身体
    _ellipse(draw, [36, 52, 100, 98], FUR, OUTLINE)
    # 肚子高光
    _ellipse(draw, [55, 68, 92, 94], FUR_LIGHT)

    # 尾巴
    tail_y = 58 + (1 if walk_phase % 2 == 0 else -1)
    _ellipse(draw, [18, tail_y, 42, tail_y + 22], FUR_DARK, OUTLINE)

    # 头
    _ellipse(draw, [70, 28, 118, 78], FUR, OUTLINE)
    # 口鼻
    _ellipse(draw, [98, 50, 122, 72], FUR_LIGHT, OUTLINE)
    # 鼻子
    _ellipse(draw, [112, 54, 122, 64], NOSE)
    # 耳朵
    _ellipse(draw, [72, 18, 92, 48], EAR, OUTLINE)
    _ellipse(draw, [88, 14, 108, 42], EAR, OUTLINE)

    # 项圈
    draw.arc([74, 62, 108, 82], 10, 170, fill=COLLAR, width=4)
    _ellipse(draw, [88, 72, 98, 82], TAG, OUTLINE, 1)

    # 腮红
    _ellipse(draw, [78, 58, 90, 68], CHEEK)
    _ellipse(draw, [102, 58, 114, 68], CHEEK)

    # 眼睛
    if blink:
        draw.arc([82, 44, 96, 54], 0, 180, fill=OUTLINE, width=3)
        draw.arc([100, 44, 112, 54], 0, 180, fill=OUTLINE, width=3)
    else:
        _ellipse(draw, [84, 42, 96, 56], EYE_WHITE, OUTLINE, 1)
        _ellipse(draw, [100, 42, 112, 56], EYE_WHITE, OUTLINE, 1)
        _ellipse(draw, [88, 46, 94, 54], EYE)
        _ellipse(draw, [104, 46, 110, 54], EYE)
        # 高光
        _ellipse(draw, [89, 47, 91, 49], EYE_WHITE)
        _ellipse(draw, [105, 47, 107, 49], EYE_WHITE)


def _draw_sit_pace(draw: ImageDraw.ImageDraw, shift: int = 0, blink: bool = False):
    """原地踱步：身体轻微左右晃。"""
    dx = shift
    # 坐下的短腿
    _ellipse(draw, [42 + dx, 92, 58 + dx, 112], FUR_DARK, OUTLINE)
    _ellipse(draw, [62 + dx, 94, 78 + dx, 114], FUR_DARK, OUTLINE)
    _ellipse(draw, [80 + dx, 90, 94 + dx, 110], FUR, OUTLINE)

    _ellipse(draw, [40 + dx, 55, 100 + dx, 100], FUR, OUTLINE)
    _ellipse(draw, [55 + dx, 70, 90 + dx, 96], FUR_LIGHT)
    _ellipse(draw, [22 + dx, 60, 44 + dx, 82], FUR_DARK, OUTLINE)

    _ellipse(draw, [68 + dx, 26, 116 + dx, 76], FUR, OUTLINE)
    _ellipse(draw, [96 + dx, 48, 120 + dx, 70], FUR_LIGHT, OUTLINE)
    _ellipse(draw, [110 + dx, 52, 120 + dx, 62], NOSE)
    _ellipse(draw, [70 + dx, 16, 90 + dx, 46], EAR, OUTLINE)
    _ellipse(draw, [86 + dx, 12, 106 + dx, 40], EAR, OUTLINE)

    draw.arc([72 + dx, 60, 106 + dx, 80], 10, 170, fill=COLLAR, width=4)
    _ellipse(draw, [86 + dx, 70, 96 + dx, 80], TAG, OUTLINE, 1)
    _ellipse(draw, [76 + dx, 56, 88 + dx, 66], CHEEK)
    _ellipse(draw, [100 + dx, 56, 112 + dx, 66], CHEEK)

    if blink:
        draw.arc([80 + dx, 42, 94 + dx, 52], 0, 180, fill=OUTLINE, width=3)
        draw.arc([98 + dx, 42, 110 + dx, 52], 0, 180, fill=OUTLINE, width=3)
    else:
        _ellipse(draw, [82 + dx, 40, 94 + dx, 54], EYE_WHITE, OUTLINE, 1)
        _ellipse(draw, [98 + dx, 40, 110 + dx, 54], EYE_WHITE, OUTLINE, 1)
        _ellipse(draw, [86 + dx, 44, 92 + dx, 52], EYE)
        _ellipse(draw, [102 + dx, 44, 108 + dx, 52], EYE)
        _ellipse(draw, [87 + dx, 45, 89 + dx, 47], EYE_WHITE)
        _ellipse(draw, [103 + dx, 45, 105 + dx, 47], EYE_WHITE)


def make_walk_frames() -> list[Image.Image]:
    frames = []
    for phase in range(4):
        img = _new_canvas()
        _draw_body(ImageDraw.Draw(img), walk_phase=phase, blink=False)
        frames.append(img)
    return frames


def make_walk_blink_frames() -> list[Image.Image]:
    """走路时眨眼：在相位 1 闭眼。"""
    frames = []
    for phase in range(4):
        img = _new_canvas()
        _draw_body(ImageDraw.Draw(img), walk_phase=phase, blink=(phase == 1))
        frames.append(img)
    return frames


def make_idle_frames() -> list[Image.Image]:
    frames = []
    for shift in (-3, 0, 3, 0):
        img = _new_canvas()
        _draw_sit_pace(ImageDraw.Draw(img), shift=shift, blink=False)
        frames.append(img)
    return frames


def make_idle_blink_frames() -> list[Image.Image]:
    frames = []
    for i, shift in enumerate((-3, 0, 3, 0)):
        img = _new_canvas()
        _draw_sit_pace(ImageDraw.Draw(img), shift=shift, blink=(i == 1))
        frames.append(img)
    return frames


def generate_default_sprites(out_dir: Path | None = None) -> Path:
    """生成默认精灵到 assets/default/，返回目录路径。"""
    root = Path(__file__).resolve().parent
    out = out_dir or (root / "assets" / "default")
    out.mkdir(parents=True, exist_ok=True)

    sets = {
        "walk": make_walk_frames(),
        "walk_blink": make_walk_blink_frames(),
        "idle": make_idle_frames(),
        "idle_blink": make_idle_blink_frames(),
    }
    for name, frames in sets.items():
        for i, frame in enumerate(frames):
            frame.save(out / f"{name}_{i}.png")

    # 额外提供一张预览图
    preview = make_walk_frames()[0]
    preview.save(out / "preview.png")
    return out


if __name__ == "__main__":
    path = generate_default_sprites()
    print(f"已生成默认精灵: {path}")
