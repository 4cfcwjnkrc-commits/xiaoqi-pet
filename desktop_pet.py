"""
Windows 桌面动态宠物
运行: python desktop_pet.py

互动:
  单击 = 摸摸；连点三次转圈；长按蹭蹭
  双击 = 开心蹦跳
  中键 = 喂食
  右键小游戏 = 投喂零食 / 计分追球 / 猜拳
  拖动 = 搬动；甩飞；靠近会看你
"""

from __future__ import annotations

import json
import math
import random
import sys
import threading
import time
from enum import Enum, auto
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageTk
except ImportError:
    print("请先安装依赖: pip install -r requirements.txt")
    sys.exit(1)

import tkinter as tk
from tkinter import messagebox

ROOT = Path(__file__).resolve().parent
ASSETS_DEFAULT = ROOT / "assets" / "default"
ASSETS_CUSTOM = ROOT / "assets" / "custom"
CONFIG_PATH = ROOT / "config.json"

DEFAULT_CONFIG = {
    "scale": 0.53,
    "speed": 0.6,
    "fps": 5,
    "bottom_margin": 40,
    "use_custom": True,
    "click_through": False,
    "stay_put": False,
}

KEY_RGB = (1, 1, 1)

PET_LINES = [
    "汪！(≧▽≦)",
    "摸摸我～♡",
    "好开心！＼(^ω^)／",
    "想吃零食…(｡´▽｀)",
    "陪我玩嘛～(≧ω≦)",
    "今天也辛苦啦♡",
    "蹭蹭～(*￣³￣)",
    "爱你哦 ♡♡",
    "再摸一下！(⁄ ⁄•⁄ω⁄•⁄ ⁄)",
    "嘿嘿 (≧∇≦)ﾉ",
    "小七在这儿！(^・ω・^)",
    "喵…不对，汪！(๑•̀ㅂ•́)و",
    "脸红红…(〃▽〃)",
]
FEED_LINES = [
    "好吃！(≧∇≦)",
    "还要！(๑´ڡ`๑)",
    "香喷喷～♡",
    "谢谢主人 (≧◡≦)",
    "嚼嚼…真香！",
    "嘴巴香香～(￣▽￣)",
]
SLEEP_LINES = ["呼…(︶｡︶*)", "晚安…♡ zzz", "困困…(-ω-)", "眼皮打架了…"]
PLAY_LINES = ["球！球！(≧ω≦)", "我追！＼(^o^)／", "再扔一次！♡", "冲鸭！(๑•̀ㅂ•́)و✧"]
SCARE_LINES = ["哇啊！(>_<)", "吓到了！Σ(°△°||)", "别扔我～(；´д｀)", "心砰砰跳…(汗)"]
WAKE_LINES = ["醒啦 (≧▽≦)", "哈欠～(っ˘ω˘ς)", "早上好♡", "小七上线！"]
TILT_LINES = ["歪头？(・ω・)?", "诶？(⊙ω⊙)", "在听～♡", "好奇～(?_?)", "嗯？(・∀・)", "那是什么呀～"]
HOP_LINES = ["蹦蹦！(^O^)/", "跳跳～♡", "耶！＼(≧▽≦)／", "蹦！(≧∇≦)", "弹弹弹～"]
SPIN_LINES = ["转转转！(≧▽≦)", "好开心～♡♡", "转圈圈！＊☆", "呜呼！ヽ(≧∀≦)ﾉ", "星星眼～✧"]
WIGGLE_LINES = ["晃晃～(>ω<)", "痒痒！(〃∀〃)", "嘿嘿嘿 ♡", "扭扭～(＾▽＾)", "害羞…(⁄ ⁄•⁄ω⁄•⁄ ⁄)"]
HUNGER_LINES = ["想吃零食…(´；ω；`)", "肚子咕咕叫 (＞﹏＜)", "喂我嘛～♡", "好饿…(｡ŏ﹏ŏ)"]
FUN_LINES = ["陪我玩嘛 (≧ω≦)", "好无聊…(´・ω・`)", "扔球球！♡", "理理我～(´▽`ʃ♡ƪ)"]
TIRED_LINES = ["好困…(。-ω-)", "哈欠～(っ˘ω˘ς)", "想睡觉…zzz", "眼皮好重 (´-ω-`)"]
CUDDLE_LINES = ["蹭蹭～(*´∀`*)", "再摸久一点♡", "好舒服…(≧◡≦)", "呜呜开心 (´∇ﾉ｀*)ノ", "贴贴！♡"]
CLINGY_LINES = ["主人～(≧∇≦)ﾉ", "想你了♡", "过来嘛 (´・ω・`)", "不要走～(＞人＜)"]
FLING_FUN_LINES = ["飞起来啦！＼(≧▽≦)／", "再甩一次！♡", "耶～像小飞机！", "呜呼～(^∇^*)"]
CATCH_LINES = ["接到了！(≧∇≦)ﾉ", "球球！♡", "再来！＼(^ω^)／", "好开心！✧", "接球达人！"]
PET_NAME = "小七"
RPS_NAMES = {"rock": "石头", "scissors": "剪刀", "paper": "布"}
RPS_ICONS = {"rock": "✊", "scissors": "✌", "paper": "✋"}
RPS_WIN = ["你赢啦！小七认输～(>_<)", "好厉害！再来嘛♡", "被你看穿了…(汗)"]
RPS_LOSE = ["小七赢啦！嘿嘿 (≧▽≦)", "这局我厉害吧♡", "再试一次嘛～"]
RPS_DRAW = ["平手！心有灵犀♡", "一样诶，再来 (≧ω≦)", "默契满分✧"]
TREAT_LINES = ["好吃！(≧∇≦)", "香！♡", "还要～(๑´ڡ`๑)", "真香！✧", "零食仙人！"]



def load_config() -> dict:
    cfg = dict(DEFAULT_CONFIG)
    if CONFIG_PATH.exists():
        try:
            cfg.update(json.loads(CONFIG_PATH.read_text(encoding="utf-8")))
        except (json.JSONDecodeError, OSError):
            pass
    return cfg


def save_config(cfg: dict) -> None:
    CONFIG_PATH.write_text(
        json.dumps(cfg, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def ensure_sprites() -> Path:
    cfg = load_config()
    if cfg.get("use_custom") and _has_sprite_set(ASSETS_CUSTOM):
        return ASSETS_CUSTOM
    if not _has_sprite_set(ASSETS_DEFAULT):
        from generate_sprites import generate_default_sprites

        generate_default_sprites(ASSETS_DEFAULT)
    return ASSETS_DEFAULT


def _has_sprite_set(folder: Path) -> bool:
    return folder.is_dir() and (folder / "walk_0.png").exists()


def _flatten_on_key(img: Image.Image) -> Image.Image:
    bg = Image.new("RGBA", img.size, (*KEY_RGB, 255))
    bg.alpha_composite(img)
    return bg.convert("RGB")


def _load_rgba(path: Path, scale: float) -> Image.Image:
    img = Image.open(path).convert("RGBA")
    if abs(scale - 1.0) > 1e-3:
        w = max(1, int(img.width * scale))
        h = max(1, int(img.height * scale))
        img = img.resize((w, h), Image.Resampling.LANCZOS)
    return img


def _draw_zzz(img: Image.Image) -> Image.Image:
    out = img.copy()
    d = ImageDraw.Draw(out)
    x, y = int(out.width * 0.72), int(out.height * 0.10)
    for i, ch in enumerate("ZzZ"):
        d.text((x + i * 10, y - i * 8), ch, fill=(120, 160, 255, 230))
    return out


def _draw_bone(img: Image.Image) -> Image.Image:
    out = img.copy()
    ov = Image.new("RGBA", out.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    bx, by = int(out.width * 0.12), int(out.height * 0.55)
    d.ellipse([bx, by, bx + 12, by + 12], fill=(245, 230, 200, 240))
    d.ellipse([bx + 22, by, bx + 34, by + 12], fill=(245, 230, 200, 240))
    d.rectangle([bx + 8, by + 3, bx + 28, by + 9], fill=(245, 230, 200, 240))
    return Image.alpha_composite(out, ov)


def _draw_stars(img: Image.Image) -> Image.Image:
    out = img.copy()
    ov = Image.new("RGBA", out.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for cx, cy in (
        (int(out.width * 0.18), int(out.height * 0.18)),
        (int(out.width * 0.82), int(out.height * 0.22)),
        (int(out.width * 0.70), int(out.height * 0.12)),
    ):
        d.polygon(
            [
                (cx, cy - 6),
                (cx + 2, cy - 2),
                (cx + 6, cy - 2),
                (cx + 3, cy + 1),
                (cx + 4, cy + 6),
                (cx, cy + 3),
                (cx - 4, cy + 6),
                (cx - 3, cy + 1),
                (cx - 6, cy - 2),
                (cx - 2, cy - 2),
            ],
            fill=(255, 220, 80, 230),
        )
    return Image.alpha_composite(out, ov)


def _draw_hearts(img: Image.Image) -> Image.Image:
    out = img.copy()
    ov = Image.new("RGBA", out.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for hx, hy, s in (
        (int(out.width * 0.74), int(out.height * 0.12), 9),
        (int(out.width * 0.62), int(out.height * 0.06), 7),
    ):
        d.ellipse([hx, hy, hx + s, hy + s], fill=(255, 95, 125, 235))
        d.ellipse([hx + s - 2, hy, hx + 2 * s - 2, hy + s], fill=(255, 95, 125, 235))
        d.polygon(
            [(hx, hy + s // 2), (hx + 2 * s - 2, hy + s // 2), (hx + s - 1, hy + s + 6)],
            fill=(255, 95, 125, 235),
        )
    return Image.alpha_composite(out, ov)


def _draw_blush(img: Image.Image) -> Image.Image:
    """脸颊粉红晕，摸摸/害羞更可爱。"""
    out = img.copy()
    ov = Image.new("RGBA", out.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    w, h = out.size
    for cx, cy in ((int(w * 0.28), int(h * 0.52)), (int(w * 0.68), int(h * 0.52))):
        d.ellipse([cx - 10, cy - 5, cx + 10, cy + 5], fill=(255, 140, 160, 95))
        d.ellipse([cx - 6, cy - 3, cx + 6, cy + 3], fill=(255, 110, 140, 70))
    return Image.alpha_composite(out, ov)


def _draw_sparkles(img: Image.Image) -> Image.Image:
    out = img.copy()
    ov = Image.new("RGBA", out.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    w, h = out.size
    for cx, cy, r in (
        (int(w * 0.15), int(h * 0.22), 5),
        (int(w * 0.88), int(h * 0.18), 4),
        (int(w * 0.78), int(h * 0.32), 3),
        (int(w * 0.22), int(h * 0.12), 3),
    ):
        d.line([(cx - r, cy), (cx + r, cy)], fill=(255, 240, 120, 240), width=2)
        d.line([(cx, cy - r), (cx, cy + r)], fill=(255, 240, 120, 240), width=2)
        d.ellipse([cx - 1, cy - 1, cx + 1, cy + 1], fill=(255, 255, 220, 255))
    return Image.alpha_composite(out, ov)


def _draw_question(img: Image.Image) -> Image.Image:
    out = img.copy()
    ov = Image.new("RGBA", out.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    x, y = int(out.width * 0.78), int(out.height * 0.06)
    d.ellipse([x, y, x + 12, y + 12], outline=(90, 140, 220, 240), width=2)
    d.rectangle([x + 5, y + 10, x + 7, y + 16], fill=(90, 140, 220, 240))
    d.ellipse([x + 4, y + 18, x + 8, y + 22], fill=(90, 140, 220, 240))
    d.text((x - 10, y + 2), "?", fill=(255, 190, 80, 250))
    return Image.alpha_composite(out, ov)


def _draw_sweat(img: Image.Image) -> Image.Image:
    out = img.copy()
    ov = Image.new("RGBA", out.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    x, y = int(out.width * 0.82), int(out.height * 0.18)
    d.polygon([(x + 4, y), (x + 10, y + 14), (x, y + 14)], fill=(120, 190, 255, 220))
    d.ellipse([x, y + 10, x + 10, y + 20], fill=(120, 190, 255, 220))
    return Image.alpha_composite(out, ov)


def _draw_notes(img: Image.Image) -> Image.Image:
    out = img.copy()
    ov = Image.new("RGBA", out.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for nx, ny in ((int(out.width * 0.72), int(out.height * 0.08)), (int(out.width * 0.84), int(out.height * 0.18))):
        d.ellipse([nx, ny + 10, nx + 8, ny + 16], fill=(255, 120, 160, 230))
        d.rectangle([nx + 6, ny, nx + 8, ny + 12], fill=(255, 120, 160, 230))
    return Image.alpha_composite(out, ov)


def _fx(img: Image.Image, *drawers) -> Image.Image:
    out = img
    for fn in drawers:
        out = fn(out)
    return out


def _bob(img: Image.Image, dy: int) -> Image.Image:
    c = Image.new("RGBA", img.size, (0, 0, 0, 0))
    c.paste(img, (0, dy), img)
    return c


def _fit_canvas(img: Image.Image, size: tuple[int, int]) -> Image.Image:
    """把变换后的图居中贴回固定画布，避免窗口尺寸跳动。"""
    canvas = Image.new("RGBA", size, (0, 0, 0, 0))
    x = (size[0] - img.width) // 2
    y = size[1] - img.height  # 贴底，蹦跳更自然
    if y < 0:
        y = (size[1] - img.height) // 2
    canvas.paste(img, (x, max(0, y)), img)
    return canvas


def _tilt(img: Image.Image, angle: float) -> Image.Image:
    rotated = img.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    # 略放大画布再贴回，避免裁切耳朵
    pad = max(img.width, img.height)
    box = Image.new("RGBA", (pad, pad), (0, 0, 0, 0))
    box.paste(rotated, ((pad - rotated.width) // 2, (pad - rotated.height) // 2), rotated)
    # 缩回接近原尺寸
    fitted = box.resize(img.size, Image.Resampling.LANCZOS)
    return fitted


def _squash(img: Image.Image, sx: float, sy: float) -> Image.Image:
    w, h = img.size
    nw = max(1, int(w * sx))
    nh = max(1, int(h * sy))
    scaled = img.resize((nw, nh), Image.Resampling.LANCZOS)
    return _fit_canvas(scaled, (w, h))


def _nudge(img: Image.Image, dx: int, dy: int) -> Image.Image:
    c = Image.new("RGBA", img.size, (0, 0, 0, 0))
    c.paste(img, (dx, dy), img)
    return c


class SpriteBank:
    FILE_ACTIONS = ("walk", "walk_blink", "idle", "idle_blink", "happy")

    def __init__(self, folder: Path, scale: float = 1.0):
        self.folder = folder
        self.scale = scale
        self.frames: dict[str, list[Image.Image]] = {}
        self._tk_cache: dict[tuple[str, int, str], ImageTk.PhotoImage] = {}
        self._load_all()

    def _load_sequence(self, prefix: str) -> list[Image.Image]:
        frames: list[Image.Image] = []
        i = 0
        while True:
            path = self.folder / f"{prefix}_{i}.png"
            if not path.exists():
                break
            frames.append(_flatten_on_key(_load_rgba(path, self.scale)))
            i += 1
        return frames

    def _rgba_sequence(self, prefix: str) -> list[Image.Image]:
        frames: list[Image.Image] = []
        i = 0
        while True:
            path = self.folder / f"{prefix}_{i}.png"
            if not path.exists():
                break
            frames.append(_load_rgba(path, self.scale))
            i += 1
        return frames

    def _load_all(self) -> None:
        for name in self.FILE_ACTIONS:
            seq = self._load_sequence(name)
            if not seq and name.endswith("_blink"):
                base = name.replace("_blink", "")
                seq = list(self.frames.get(base, []))
            if not seq and name == "idle":
                seq = self._load_sequence("walk")
            if not seq and name == "happy":
                seq = self._load_sequence("idle") or self._load_sequence("walk")
            if not seq:
                raise FileNotFoundError(f"缺少精灵 '{name}_*.png'：{self.folder}")
            self.frames[name] = seq
        if len(self.frames["walk"]) == 1:
            self.frames["walk"] = self.frames["walk"] * 4

        # 站姿锚点：双脚站立；所有主动作首尾回站（姿势匹配）
        stand = self.frames["idle"][0]
        self.frames["stand"] = [stand]
        for name in ("walk", "idle", "happy", "walk_blink", "idle_blink"):
            if name in self.frames and self.frames[name]:
                mid = self.frames[name]
                self.frames[name] = [stand] + list(mid) + [stand]

        base_rgba = self._rgba_sequence("idle") or self._rgba_sequence("walk")
        happy_rgba = self._rgba_sequence("happy") or base_rgba
        sleep_rgba = self._rgba_sequence("sleep")
        jump_rgba = self._rgba_sequence("jump")
        if not base_rgba:
            base_rgba = [_load_rgba(self.folder / "walk_0.png", self.scale)]
        src = happy_rgba or base_rgba
        idle_src = base_rgba

        if sleep_rgba:
            sleep_frames = []
            for i, im in enumerate(sleep_rgba):
                sleep_frames.append(
                    _flatten_on_key(_draw_zzz(im) if i % 2 else im)
                )
            # 睡醒后由桥接播站姿；序列本身保持睡姿循环
        else:
            sleep_frames = [_flatten_on_key(_draw_zzz(im)) for im in idle_src]

        eat_frames = [_flatten_on_key(_fx(im, _draw_bone, _draw_sparkles)) for im in idle_src]
        play_frames = [_flatten_on_key(_fx(im, _draw_stars, _draw_notes)) for im in src]

        # 蹦跳：优先用视频帧，否则程序变形
        if jump_rgba:
            jump_frames = [_flatten_on_key(_fx(im, _draw_hearts, _draw_sparkles)) for im in jump_rgba]
            hop_frames = [_flatten_on_key(_fx(im, _draw_sparkles)) for im in jump_rgba]
            # 首尾回站姿
            jump_frames = [stand] + jump_frames + [stand]
            hop_frames = [stand] + hop_frames + [stand]
        else:
            jump_frames = [
                _flatten_on_key(_fx(_squash(src[0], 1.12, 0.88), _draw_hearts, _draw_blush)),
                _flatten_on_key(_fx(_squash(_bob(src[0], -4), 0.92, 1.12), _draw_hearts, _draw_sparkles)),
                _flatten_on_key(_fx(_bob(src[min(1, len(src) - 1)], -10), _draw_hearts, _draw_sparkles)),
                _flatten_on_key(_fx(_squash(_bob(src[0], -6), 0.95, 1.08), _draw_hearts)),
                _flatten_on_key(_fx(_squash(src[0], 1.08, 0.90), _draw_hearts, _draw_blush)),
            ]
            hop_frames = None
            jump_frames = [stand] + jump_frames + [stand]

        # 好奇歪头：上下轻晃 + 问号泡泡
        tilt_frames = []
        for i, (dx, dy) in enumerate(
            ((0, 0), (3, -2), (5, -1), (3, -3), (0, -1), (-2, -2))
        ):
            im = idle_src[i % len(idle_src)]
            drawers = (_draw_question,) if i % 2 == 0 else (_draw_question, _draw_blush)
            tilt_frames.append(_flatten_on_key(_fx(_nudge(_bob(im, dy), dx, 0), *drawers)))

        # 晃身子：脸红害羞
        wiggle_frames = []
        for i, dx in enumerate((-8, 8, -10, 10, -6, 6)):
            im = idle_src[i % len(idle_src)]
            wiggle_frames.append(
                _flatten_on_key(_fx(_nudge(im, dx, abs(dx) // 5), _draw_blush, _draw_sparkles))
            )

        # 转圈开心：镜像交替 + 上下蹦 + 星星爱心
        spin_frames = []
        for i in range(8):
            im = src[i % len(src)]
            if i % 2:
                im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            spun = _bob(_squash(im, 1.0 + (i % 2) * 0.06, 1.0 - (i % 2) * 0.06), -4 - (i % 3) * 3)
            spin_frames.append(_flatten_on_key(_fx(spun, _draw_stars, _draw_hearts)))

        # 连续小跳（hop）：有视频则共用 jump，否则程序变形
        if hop_frames is None:
            hop_frames = [
                _flatten_on_key(_fx(_squash(src[0], 1.1, 0.9), _draw_sparkles)),
                _flatten_on_key(_fx(_squash(_bob(src[0], -8), 0.9, 1.12), _draw_sparkles)),
                _flatten_on_key(_fx(_bob(src[0], -14), _draw_sparkles, _draw_hearts)),
                _flatten_on_key(_squash(_bob(src[0], -6), 0.94, 1.06)),
                _flatten_on_key(_fx(_squash(src[0], 1.08, 0.92), _draw_blush)),
                _flatten_on_key(_fx(_squash(_bob(src[0], -10), 0.92, 1.1), _draw_sparkles)),
            ]
            hop_frames = [stand] + hop_frames + [stand]

        # 吓一跳：冷汗 + 压扁弹开
        scare_frames = [
            _flatten_on_key(_fx(_squash(idle_src[0], 1.15, 0.85), _draw_sweat)),
            _flatten_on_key(_fx(_bob(idle_src[0], -12), _draw_sweat, _draw_question)),
            _flatten_on_key(_fx(_squash(_bob(idle_src[0], -4), 0.9, 1.1), _draw_sweat)),
            _flatten_on_key(_fx(idle_src[0], _draw_sweat, _draw_blush)),
        ]

        self.frames["sleep"] = sleep_frames
        self.frames["eat"] = eat_frames
        self.frames["play"] = play_frames
        self.frames["jump"] = jump_frames
        self.frames["tilt"] = tilt_frames
        self.frames["wiggle"] = wiggle_frames
        self.frames["spin"] = spin_frames
        self.frames["hop"] = hop_frames
        self.frames["scare"] = scare_frames
        if "happy" in self.frames:
            happy_src = happy_rgba or base_rgba
            self.frames["happy"] = [
                _flatten_on_key(_fx(im, _draw_hearts, _draw_blush, _draw_sparkles)) for im in happy_src
            ]

    def get_tk(self, action: str, index: int, facing: str) -> ImageTk.PhotoImage:
        if action not in self.frames:
            action = "walk"
        key = (action, index, facing)
        if key not in self._tk_cache:
            seq = self.frames[action]
            img = seq[index % len(seq)]
            if facing == "left":
                img = img.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            self._tk_cache[key] = ImageTk.PhotoImage(img.convert("RGB"))
        return self._tk_cache[key]

    @property
    def size(self) -> tuple[int, int]:
        img = self.frames["walk"][0]
        return img.width, img.height


class State(Enum):
    WALK = auto()
    IDLE = auto()
    HAPPY = auto()
    SLEEP = auto()
    EAT = auto()
    PLAY = auto()
    JUMP = auto()
    HOP = auto()
    TILT = auto()
    WIGGLE = auto()
    SPIN = auto()
    CHASE = auto()
    SCARE = auto()
    TREAT = auto()  # 接零食小游戏


_ACTION_STATES = {
    State.HAPPY: "happy",
    State.EAT: "eat",
    State.JUMP: "jump",
    State.HOP: "hop",
    State.TILT: "tilt",
    State.WIGGLE: "wiggle",
    State.SPIN: "spin",
    State.SCARE: "scare",
    State.PLAY: "play",
    State.TREAT: "walk",
}

_TIMED_STATES = (
    State.HAPPY,
    State.EAT,
    State.JUMP,
    State.HOP,
    State.TILT,
    State.WIGGLE,
    State.SPIN,
    State.SCARE,
    State.PLAY,
)


class PetBrain:
    def __init__(self):
        self.state = State.IDLE
        self.facing = "right"
        self.blink = False
        self.affection = 0
        self.hunger = 78.0
        self.fun = 72.0
        self.energy = 88.0
        self._blink_left = 0.0
        self._timer = 0.0
        self._need_cd = 0.0
        self._next_decision = time.time() + random.uniform(4, 9)
        self.speed_mul = 1.0
        self.last_line = ""
        self.want_ball = False
        self.just_woke = False
        self.stay_put = False  # True = 锁定，连按键也不动
        self.fetch_score = 0
        self.fetch_goal = 5
        self.fetch_mode = False
        self.treat_mode = False
        self.treat_caught = 0
        self.treat_goal = 5

    def _clamp_needs(self) -> None:
        self.hunger = max(0.0, min(100.0, self.hunger))
        self.fun = max(0.0, min(100.0, self.fun))
        self.energy = max(0.0, min(100.0, self.energy))

    def _decay_needs(self, dt: float) -> None:
        if self.state == State.SLEEP:
            self.energy = min(100.0, self.energy + 9.0 * dt)
            self.hunger = max(0.0, self.hunger - 0.12 * dt)
            return
        if self.state in _TIMED_STATES or self.state == State.CHASE:
            self.hunger -= 0.25 * dt
            self.fun -= 0.15 * dt
            self.energy -= 0.2 * dt
        else:
            self.hunger -= 0.38 * dt
            self.fun -= 0.58 * dt
            self.energy -= 0.3 * dt
        self._clamp_needs()

    def _need_line(self, pool: list[str]) -> str:
        if self.affection >= 12 and random.random() < 0.45:
            return random.choice(CLINGY_LINES)
        return random.choice(pool)

    def _check_needs(self) -> bool:
        """需求过低时求关注；返回是否打断了空闲决策。"""
        if self._need_cd > 0:
            return False
        if self.state not in (State.WALK, State.IDLE):
            return False

        if self.energy < 20:
            self.sleep()
            self.last_line = self._need_line(TIRED_LINES)
            self._need_cd = 14.0
            return True
        if self.hunger < 28:
            self.wiggle(silent=True)
            self.last_line = self._need_line(HUNGER_LINES)
            self._need_cd = 11.0
            return True
        if self.fun < 30:
            self._need_cd = 11.0
            if random.random() < 0.45:
                self.want_ball = True
                self.last_line = self._need_line(FUN_LINES)
            else:
                self.hop(silent=True)
                self.last_line = self._need_line(FUN_LINES)
            return True
        return False

    def mood_text(self) -> str:
        return (
            f"饱 {int(self.hunger)} · 玩 {int(self.fun)} · 精神 {int(self.energy)}"
            f"（亲密度 {self.affection}）"
        )

    def update(self, dt: float) -> str:
        now = time.time()
        self._need_cd = max(0.0, self._need_cd - dt)
        self._decay_needs(dt)

        if self.state in _TIMED_STATES:
            self._timer -= dt
            if self._timer <= 0:
                if self.state == State.PLAY:
                    score = self.fetch_score
                    was_fetch = self.fetch_mode
                    self.fetch_mode = False
                    self.state = State.WALK
                    self.speed_mul = 1.0
                    self.fun = min(100.0, self.fun + 28)
                    if was_fetch:
                        self.last_line = f"时间到！接到 {score} 个"
                    else:
                        self.last_line = "好开心！"
                elif self.treat_mode and self.treat_caught < self.treat_goal:
                    self.state = State.TREAT
                    self.speed_mul = 2.0
                    return "walk"
                else:
                    self.state = State.IDLE
                self._next_decision = now + random.uniform(2, 4)
                return "idle"
            return _ACTION_STATES[self.state]

        if self.state == State.SLEEP:
            if self.energy >= 94:
                self.wake()
                self.just_woke = True
                return "idle"
            return "sleep"

        if self.state == State.CHASE:
            self.fun = min(100.0, self.fun + 1.2 * dt)
            self.energy = max(0.0, self.energy - 0.4 * dt)
            if self._blink_left > 0:
                self._blink_left -= dt
                if self._blink_left <= 0:
                    self.blink = False
            return "walk_blink" if self.blink else "walk"

        if self.state == State.TREAT:
            return "walk_blink" if self.blink else "walk"

        if self._blink_left > 0:
            self._blink_left -= dt
            if self._blink_left <= 0:
                self.blink = False
        elif random.random() < 0.008:
            self.blink = True
            self._blink_left = random.uniform(0.12, 0.22)

        if self._check_needs():
            if self.state == State.SLEEP:
                return "sleep"
            if self.state in _TIMED_STATES:
                return _ACTION_STATES[self.state]
            if self.state == State.WALK:
                return "walk_blink" if self.blink else "walk"
            return "idle_blink" if self.blink else "idle"

        if now >= self._next_decision:
            self._pick_next()
            self._next_decision = now + random.uniform(3.0, 8.0)

        if self.state == State.WALK:
            return "walk_blink" if self.blink else "walk"
        if self.state == State.TILT:
            return "tilt"
        if self.state == State.WIGGLE:
            return "wiggle"
        if self.state == State.HOP:
            return "hop"
        return "idle_blink" if self.blink else "idle"

    def _pick_next(self) -> None:
        """不再自动左右游走，只原地做可爱动作；左右移动改由按键控制。"""
        roll = random.random()
        if roll < 0.16:
            self.wiggle(silent=random.random() < 0.5)
        elif roll < 0.26:
            self.hop(silent=random.random() < 0.45)
        else:
            self.state = State.IDLE

    def reverse(self) -> None:
        self.facing = "left" if self.facing == "right" else "right"

    def pet(self) -> str:
        self.affection += 1
        self.fun = min(100.0, self.fun + 6)
        self.energy = max(0.0, self.energy - 1)
        self.blink = False
        roll = random.random()
        if roll < 0.35:
            self.state = State.WIGGLE
            self._timer = 1.2
            self.last_line = random.choice(WIGGLE_LINES)
        else:
            self.state = State.HAPPY
            self._timer = 1.3
            self.last_line = random.choice(PET_LINES)
        return self.last_line

    def cuddle(self) -> str:
        self.affection += 2
        self.fun = min(100.0, self.fun + 10)
        self.energy = min(100.0, self.energy + 2)
        self.state = State.WIGGLE
        self._timer = 1.5
        self.last_line = random.choice(CUDDLE_LINES)
        return self.last_line

    def feed(self) -> str:
        self.affection += 2
        self.hunger = min(100.0, self.hunger + 38)
        self.energy = min(100.0, self.energy + 6)
        self.state = State.EAT
        self._timer = 2.0
        self.last_line = random.choice(FEED_LINES)
        return self.last_line

    def sleep(self) -> str:
        self.state = State.SLEEP
        self.speed_mul = 1.0
        self.last_line = random.choice(SLEEP_LINES)
        return self.last_line

    def wake(self) -> str:
        self.state = State.IDLE
        self.speed_mul = 1.0
        self._next_decision = time.time() + 2
        self.last_line = random.choice(WAKE_LINES)
        return self.last_line

    def jump(self) -> str:
        self.affection += 1
        self.fun = min(100.0, self.fun + 10)
        self.energy = max(0.0, self.energy - 3)
        self.state = State.JUMP
        self._timer = 1.4
        self.last_line = random.choice(HOP_LINES)
        return self.last_line

    def hop(self, silent: bool = False) -> str:
        if not silent:
            self.affection += 1
            self.fun = min(100.0, self.fun + 8)
            self.energy = max(0.0, self.energy - 2)
        self.state = State.HOP
        self._timer = 1.6
        self.last_line = "" if silent else random.choice(HOP_LINES)
        return self.last_line

    def tilt(self, silent: bool = False) -> str:
        self.state = State.TILT
        self._timer = 1.6
        self.last_line = "" if silent else random.choice(TILT_LINES)
        return self.last_line

    def wiggle(self, silent: bool = False) -> str:
        if not silent:
            self.fun = min(100.0, self.fun + 5)
        self.state = State.WIGGLE
        self._timer = 1.3
        self.last_line = "" if silent else random.choice(WIGGLE_LINES)
        return self.last_line

    def spin(self) -> str:
        self.affection += 2
        self.fun = min(100.0, self.fun + 14)
        self.energy = max(0.0, self.energy - 4)
        self.state = State.SPIN
        self._timer = 2.0
        self.last_line = random.choice(SPIN_LINES)
        return self.last_line

    def play(self, fetch_game: bool = False) -> str:
        self.affection += 2
        self.fun = min(100.0, self.fun + 12)
        self.energy = max(0.0, self.energy - 5)
        self.state = State.PLAY
        self.fetch_mode = fetch_game
        self.fetch_score = 0
        self._timer = 55.0 if fetch_game else 5.0
        self.speed_mul = 1.8
        self.want_ball = False
        if fetch_game:
            self.last_line = f"来追球！目标 {self.fetch_goal} 个"
        else:
            self.last_line = random.choice(PLAY_LINES)
        return self.last_line

    def on_catch_ball(self) -> str:
        self.fun = min(100.0, self.fun + 10)
        self.affection += 1
        if self.fetch_mode:
            self.fetch_score += 1
            if self.fetch_score >= self.fetch_goal:
                self.fetch_mode = False
                self.state = State.SPIN
                self._timer = 2.2
                self.speed_mul = 1.0
                self.affection += 3
                self.fun = min(100.0, self.fun + 22)
                self.last_line = f"真棒！{self.fetch_goal} 个全接到！亲密度 +3"
                return self.last_line
            self.last_line = f"{self.fetch_score}/{self.fetch_goal}！"
            return self.last_line
        self.last_line = random.choice(CATCH_LINES)
        return self.last_line

    def start_treat_game(self) -> str:
        self.treat_mode = True
        self.treat_caught = 0
        self.state = State.TREAT
        self.speed_mul = 2.0
        self.last_line = "零食从天而降！"
        return self.last_line

    def on_catch_treat(self) -> str:
        self.treat_caught += 1
        self.hunger = min(100.0, self.hunger + 14)
        self.fun = min(100.0, self.fun + 7)
        self.affection += 1
        self.energy = min(100.0, self.energy + 2)
        self.state = State.EAT
        self._timer = 0.75
        self.last_line = random.choice(TREAT_LINES)
        return self.last_line

    def end_treat_game(self) -> str:
        n = self.treat_caught
        self.treat_mode = False
        self.speed_mul = 1.0
        self.state = State.HAPPY
        self._timer = 1.6
        self.affection += max(1, n)
        self.last_line = f"吃到 {n} 个！好饱～"
        return self.last_line

    def play_rps(self, player: str) -> tuple[str, str, str]:
        """返回 (结果 you|pet|draw, 小七出拳, 台词)。"""
        pet_choice = random.choice(("rock", "scissors", "paper"))
        beats = {"rock": "scissors", "scissors": "paper", "paper": "rock"}
        if player == pet_choice:
            self.state = State.TILT
            self._timer = 1.3
            self.fun = min(100.0, self.fun + 4)
            result = "draw"
            line = random.choice(RPS_DRAW)
        elif beats[player] == pet_choice:
            self.state = State.SPIN
            self._timer = 1.8
            self.affection += 2
            self.fun = min(100.0, self.fun + 12)
            result = "you"
            line = random.choice(RPS_WIN)
        else:
            self.state = State.WIGGLE
            self._timer = 1.4
            self.fun = min(100.0, self.fun + 6)
            result = "pet"
            line = random.choice(RPS_LOSE)
        self.last_line = line
        return result, pet_choice, line

    def chase(self, on: bool) -> str:
        if on:
            self.state = State.CHASE
            self.speed_mul = 2.2
            self.last_line = "跟着你！"
            return self.last_line
        self.state = State.IDLE
        self.speed_mul = 1.0
        self.last_line = "不追啦"
        return self.last_line

    def scare(self) -> str:
        self.state = State.SCARE
        self._timer = 1.0
        self.energy = max(0.0, self.energy - 2)
        self.last_line = random.choice(SCARE_LINES)
        return self.last_line

    def fling_land(self, hard: bool) -> str:
        if hard:
            return self.scare()
        self.fun = min(100.0, self.fun + 8)
        self.state = State.HOP
        self._timer = 1.2
        self.last_line = random.choice(FLING_FUN_LINES)
        return self.last_line


class SpeechBubble:
    def __init__(self, master: tk.Tk):
        self.win = tk.Toplevel(master)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.configure(bg="#010101")
        self.win.wm_attributes("-transparentcolor", "#010101")
        self.lbl = tk.Label(
            self.win,
            text="",
            bg="#FFF5FA",
            fg="#5a3d4a",
            font=("Microsoft YaHei UI", 10),
            padx=12,
            pady=6,
            relief="solid",
            bd=1,
            highlightbackground="#ffc9d9",
            highlightthickness=1,
        )
        self.lbl.pack()
        self.win.withdraw()
        self._hide_after: str | None = None

    def show(self, text: str, x: int, y: int, ms: int = 1800) -> None:
        self.lbl.configure(text=text)
        self.win.update_idletasks()
        w = self.win.winfo_reqwidth()
        h = self.win.winfo_reqheight()
        self.win.geometry(f"+{int(x - w // 2)}+{int(y - h - 6)}")
        self.win.deiconify()
        self.win.lift()
        if self._hide_after:
            self.win.after_cancel(self._hide_after)
        self._hide_after = self.win.after(ms, self.hide)

    def hide(self) -> None:
        self.win.withdraw()
        self._hide_after = None

    def destroy(self) -> None:
        try:
            self.win.destroy()
        except Exception:
            pass


class BallToy:
    """可点击追赶的小球。"""

    def __init__(self, master: tk.Tk, area: tuple[int, int, int, int]):
        self.area = area
        self.win = tk.Toplevel(master)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.configure(bg="#010101")
        self.win.wm_attributes("-transparentcolor", "#010101")
        img = Image.new("RGBA", (28, 28), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.ellipse([2, 2, 25, 25], fill=(255, 90, 70, 255), outline=(200, 40, 40, 255))
        d.ellipse([8, 7, 14, 13], fill=(255, 180, 160, 220))
        self._photo = ImageTk.PhotoImage(_flatten_on_key(img))
        tk.Label(self.win, image=self._photo, bg="#010101", bd=0).pack()
        self.x = float((area[0] + area[2]) // 2)
        self.y = float(area[3] - 80)
        self.active = False
        self.win.withdraw()
        self.win.bind("<Button-1>", self._toss)

    def _toss(self, _e=None) -> None:
        left, top, right, bottom = self.area
        self.x = random.uniform(left + 40, right - 60)
        self.y = random.uniform(top + 80, bottom - 60)
        self._place()

    def spawn_near(self, px: float, py: float) -> None:
        left, top, right, bottom = self.area
        self.x = min(right - 40, max(left + 20, px + random.choice([-120, 120])))
        self.y = min(bottom - 40, max(top + 40, py + 40))
        self.active = True
        self._place()
        self.win.deiconify()

    def hide(self) -> None:
        self.active = False
        self.win.withdraw()

    def _place(self) -> None:
        self.win.geometry(f"28x28+{int(self.x)}+{int(self.y)}")

    def destroy(self) -> None:
        try:
            self.win.destroy()
        except Exception:
            pass


def _draw_treat_icon(kind: str, size: int = 32) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if kind == "bone":
        d.ellipse([2, 10, 12, 22], fill=(245, 230, 200, 255))
        d.ellipse([20, 10, 30, 22], fill=(245, 230, 200, 255))
        d.rectangle([8, 13, 24, 19], fill=(245, 230, 200, 255))
    elif kind == "cookie":
        d.ellipse([3, 3, 28, 28], fill=(210, 150, 80, 255), outline=(160, 100, 50, 255))
        for cx, cy in ((10, 12), (18, 10), (14, 20), (20, 18)):
            d.ellipse([cx, cy, cx + 3, cy + 3], fill=(120, 70, 40, 255))
    else:  # apple
        d.ellipse([5, 8, 27, 30], fill=(220, 60, 55, 255), outline=(170, 30, 30, 255))
        d.rectangle([14, 3, 17, 10], fill=(90, 140, 60, 255))
        d.ellipse([16, 4, 24, 12], fill=(70, 160, 70, 220))
    return img


class TreatRain:
    """零食从天而降，狗跑去接。"""

    SIZE = 32

    def __init__(self, master: tk.Tk, area: tuple[int, int, int, int]):
        self.master = master
        self.area = area
        self.active = False
        self.spawned = 0
        self.max_spawn = 5
        self._spawn_cd = 0.0
        self._items: list[dict] = []

    def start(self) -> None:
        self.clear()
        self.active = True
        self.spawned = 0
        self._spawn_cd = 0.15

    def clear(self) -> None:
        for it in self._items:
            try:
                it["win"].destroy()
            except Exception:
                pass
        self._items.clear()
        self.active = False

    def _spawn_one(self, prefer_x: float) -> None:
        left, top, right, bottom = self.area
        kind = random.choice(("bone", "cookie", "apple"))
        img = _flatten_on_key(_draw_treat_icon(kind, self.SIZE))
        photo = ImageTk.PhotoImage(img)
        win = tk.Toplevel(self.master)
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.configure(bg="#010101")
        win.wm_attributes("-transparentcolor", "#010101")
        tk.Label(win, image=photo, bg="#010101", bd=0).pack()
        x = min(right - 40, max(left + 20, prefer_x + random.uniform(-160, 160)))
        y = float(top + 40 + random.uniform(0, 60))
        win.geometry(f"{self.SIZE}x{self.SIZE}+{int(x)}+{int(y)}")
        self._items.append(
            {
                "win": win,
                "photo": photo,
                "x": x,
                "y": y,
                "vy": random.uniform(90, 140),
                "kind": kind,
            }
        )
        self.spawned += 1

    def update(
        self,
        dt: float,
        pet_cx: float,
        pet_cy: float,
        prefer_x: float,
    ) -> list[str]:
        """返回本帧接到的零食种类列表。"""
        if not self.active:
            return []
        left, top, right, bottom = self.area
        floor = bottom - 36
        caught: list[str] = []

        self._spawn_cd -= dt
        if self.spawned < self.max_spawn and self._spawn_cd <= 0 and len(self._items) < 3:
            self._spawn_one(prefer_x)
            self._spawn_cd = random.uniform(0.7, 1.2)

        remain = []
        for it in self._items:
            it["y"] += it["vy"] * dt
            it["win"].geometry(f"{self.SIZE}x{self.SIZE}+{int(it['x'])}+{int(it['y'])}")
            if math.hypot(pet_cx - (it["x"] + 16), pet_cy - (it["y"] + 16)) < 46:
                caught.append(it["kind"])
                try:
                    it["win"].destroy()
                except Exception:
                    pass
                continue
            if it["y"] > floor:
                try:
                    it["win"].destroy()
                except Exception:
                    pass
                continue
            remain.append(it)
        self._items = remain

        if self.spawned >= self.max_spawn and not self._items:
            self.active = False
        return caught

    def destroy(self) -> None:
        self.clear()


class RpsPanel:
    """和小七猜拳：选拳 → 倒数揭晓 → 计分再来。"""

    BG = "#FFF8F2"
    CARD = "#FFFFFF"

    def __init__(self, master: tk.Tk, on_pick):
        self.on_pick = on_pick
        self.score = {"you": 0, "pet": 0, "draw": 0}
        self._busy = False
        self._last_player = "rock"

        self.win = tk.Toplevel(master)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.configure(bg=self.BG)
        self.win.withdraw()

        tk.Label(
            self.win,
            text="和小七猜拳",
            bg=self.BG,
            fg="#2c342f",
            font=("Microsoft YaHei UI", 12, "bold"),
        ).pack(padx=14, pady=(12, 2))

        self.score_lbl = tk.Label(
            self.win,
            text=self._score_text(),
            bg=self.BG,
            fg="#6b756f",
            font=("Microsoft YaHei UI", 9),
        )
        self.score_lbl.pack(pady=(0, 6))

        arena = tk.Frame(self.win, bg=self.BG)
        arena.pack(padx=12, pady=4)
        self.you_hand = tk.Label(
            arena, text="❔", width=4, bg=self.CARD, font=("Segoe UI Emoji", 22),
            relief="solid", bd=1,
        )
        self.you_hand.grid(row=1, column=0, padx=8, pady=4)
        tk.Label(arena, text="你", bg=self.BG, fg="#6b756f", font=("Microsoft YaHei UI", 8)).grid(
            row=0, column=0
        )
        tk.Label(
            arena, text="VS", bg=self.BG, fg="#d4786a", font=("Microsoft YaHei UI", 10, "bold")
        ).grid(row=1, column=1, padx=6)
        self.pet_hand = tk.Label(
            arena, text="❔", width=4, bg=self.CARD, font=("Segoe UI Emoji", 22),
            relief="solid", bd=1,
        )
        self.pet_hand.grid(row=1, column=2, padx=8, pady=4)
        tk.Label(
            arena, text=PET_NAME, bg=self.BG, fg="#6b756f", font=("Microsoft YaHei UI", 8)
        ).grid(row=0, column=2)

        self.status = tk.Label(
            self.win,
            text="选一个出拳吧",
            bg=self.BG,
            fg="#2c342f",
            font=("Microsoft YaHei UI", 10),
            wraplength=260,
            justify="center",
        )
        self.status.pack(padx=12, pady=6)

        self.choice_row = tk.Frame(self.win, bg=self.BG)
        self.choice_row.pack(padx=10, pady=4)
        for key, label in (("rock", "✊ 石头"), ("scissors", "✌ 剪刀"), ("paper", "✋ 布")):
            tk.Button(
                self.choice_row,
                text=label,
                width=9,
                command=lambda k=key: self._choose(k),
                font=("Microsoft YaHei UI", 9),
                bg="#FFFFFF",
                relief="solid",
                bd=1,
            ).pack(side="left", padx=4)

        self.action_row = tk.Frame(self.win, bg=self.BG)
        self.btn_again = tk.Button(
            self.action_row,
            text="再来一局",
            command=self._reset_round,
            font=("Microsoft YaHei UI", 9),
            bg="#d4786a",
            fg="#fff",
            relief="flat",
            padx=10,
        )
        self.btn_again.pack(side="left", padx=4)
        tk.Button(
            self.action_row,
            text="先这样",
            command=self.hide,
            font=("Microsoft YaHei UI", 9),
            bg=self.BG,
            relief="flat",
        ).pack(side="left", padx=4)

    def _score_text(self) -> str:
        return (
            f"你 {self.score['you']}  ·  {PET_NAME} {self.score['pet']}  ·  平 {self.score['draw']}"
        )

    def show_near(self, x: int, y: int) -> None:
        self._reset_round()
        self.win.update_idletasks()
        w = self.win.winfo_reqwidth()
        h = self.win.winfo_reqheight()
        self.win.geometry(f"+{int(x - w // 2)}+{int(y - h - 12)}")
        self.win.deiconify()
        self.win.lift()

    def _reset_round(self) -> None:
        self._busy = False
        self.you_hand.configure(text="❔", bg=self.CARD)
        self.pet_hand.configure(text="❔", bg=self.CARD)
        self.status.configure(text="选一个出拳吧")
        self.choice_row.pack(padx=10, pady=4)
        self.action_row.pack_forget()
        for child in self.choice_row.winfo_children():
            child.configure(state="normal")

    def _choose(self, key: str) -> None:
        if self._busy:
            return
        self._busy = True
        self._last_player = key
        for child in self.choice_row.winfo_children():
            child.configure(state="disabled")
        self.you_hand.configure(text=RPS_ICONS[key], bg="#FFFFFF")
        self.pet_hand.configure(text="❔")
        self.status.configure(text="石头…")
        self.win.after(350, lambda: self.status.configure(text="剪刀…"))
        self.win.after(700, lambda: self.status.configure(text="布！"))
        self.win.after(1000, lambda: self._reveal(key))

    def _reveal(self, player: str) -> None:
        result, pet_choice, line = self.on_pick(player)
        self.pet_hand.configure(text=RPS_ICONS[pet_choice])
        if result == "you":
            self.score["you"] += 1
            self.you_hand.configure(bg="#e8f6ea")
            self.pet_hand.configure(bg="#f8e8e6")
        elif result == "pet":
            self.score["pet"] += 1
            self.you_hand.configure(bg="#f8e8e6")
            self.pet_hand.configure(bg="#e8f6ea")
        else:
            self.score["draw"] += 1
            self.you_hand.configure(bg="#eef4ff")
            self.pet_hand.configure(bg="#eef4ff")
        self.score_lbl.configure(text=self._score_text())
        self.status.configure(
            text=f"你出{RPS_NAMES[player]}，{PET_NAME}出{RPS_NAMES[pet_choice]}\n{line}"
        )
        self.choice_row.pack_forget()
        self.action_row.pack(pady=(4, 10))
        self._busy = False

    def hide(self) -> None:
        self.win.withdraw()

    def destroy(self) -> None:
        try:
            self.win.destroy()
        except Exception:
            pass


def apply_window_styles(hwnd: int, click_through: bool) -> None:
    try:
        import win32con
        import win32gui
    except ImportError:
        return
    ex = win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE)
    ex |= win32con.WS_EX_LAYERED | win32con.WS_EX_TOOLWINDOW
    if click_through:
        ex |= win32con.WS_EX_TRANSPARENT
    else:
        ex &= ~win32con.WS_EX_TRANSPARENT
    win32gui.SetWindowLong(hwnd, win32con.GWL_EXSTYLE, ex)


def get_work_area() -> tuple[int, int, int, int]:
    try:
        import ctypes
        from ctypes import wintypes

        class RECT(ctypes.Structure):
            _fields_ = [
                ("left", wintypes.LONG),
                ("top", wintypes.LONG),
                ("right", wintypes.LONG),
                ("bottom", wintypes.LONG),
            ]

        rect = RECT()
        ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0)
        return rect.left, rect.top, rect.right, rect.bottom
    except Exception:
        r = tk.Tk()
        r.withdraw()
        w, h = r.winfo_screenwidth(), r.winfo_screenheight()
        r.destroy()
        return 0, 0, w, h - 48


def get_cursor_pos() -> tuple[int, int]:
    try:
        import ctypes

        class POINT(ctypes.Structure):
            _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

        pt = POINT()
        ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
        return pt.x, pt.y
    except Exception:
        return 0, 0


def key_down(vk: int) -> bool:
    """全局按键检测（穿透模式下也能用）。"""
    try:
        import ctypes

        return bool(ctypes.windll.user32.GetAsyncKeyState(vk) & 0x8000)
    except Exception:
        return False


VK_LEFT = 0x25
VK_RIGHT = 0x27
VK_UP = 0x26
VK_DOWN = 0x28
VK_A = 0x41
VK_D = 0x44
VK_W = 0x57
VK_S = 0x53


class TrayIcon:
    def __init__(self, pet: "DesktopPet"):
        self.pet = pet
        self._icon = None

    def start(self) -> None:
        try:
            import pystray
            from PIL import Image as PILImage
        except ImportError:
            return
        icon_path = ASSETS_CUSTOM / "preview.png"
        if not icon_path.exists():
            icon_path = ASSETS_DEFAULT / "preview.png"
        if not icon_path.exists():
            return
        menu = pystray.Menu(
            pystray.MenuItem("摸摸", lambda: self.pet.root.after(0, self.pet._on_pet)),
            pystray.MenuItem("喂食", lambda: self.pet.root.after(0, self.pet._on_feed)),
            pystray.MenuItem("锁定位置", lambda: self.pet.root.after(0, self.pet._on_stay_toggle)),
            pystray.MenuItem("蹦跳", lambda: self.pet.root.after(0, self.pet._on_jump)),
            pystray.MenuItem("暂停/继续", self._toggle_pause),
            pystray.MenuItem("退出", self._quit),
        )
        self._icon = pystray.Icon("desktop_pet", PILImage.open(icon_path), PET_NAME, menu)
        threading.Thread(target=self._icon.run, daemon=True).start()

    def _toggle_pause(self, *_a) -> None:
        self.pet.paused = not self.pet.paused

    def _quit(self, *_a) -> None:
        self.pet.root.after(0, self.pet.shutdown)

    def stop(self) -> None:
        if self._icon:
            try:
                self._icon.stop()
            except Exception:
                pass


class DesktopPet:
    TRANSPARENT_KEY = "#010101"

    def __init__(self):
        self.cfg = load_config()
        self.paused = False
        self._alive = True
        self._dragging = False
        self._drag_ox = 0
        self._drag_oy = 0
        self._press_t = 0.0
        self._press_xy = (0, 0)
        self._user_pinned = False
        self._drop_start_y = 0.0
        self._chase_mouse = False
        self._say_cd = 0.0
        self._flinging = False
        self._f_vx = 0.0
        self._f_vy = 0.0
        self._ground_y = 0.0
        self._drag_samples: list[tuple[float, float, float]] = []
        self._long_press_done = False
        self._click_times: list[float] = []
        self._near_tilt_cd = 0.0
        self._catch_burst = 0
        self._ignore_next_pet = False

        folder = ensure_sprites()
        self.sprites = SpriteBank(folder, scale=float(self.cfg["scale"]))
        self.brain = PetBrain()

        self.root = tk.Tk()
        self.root.title("DesktopPetDog")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.configure(bg=self.TRANSPARENT_KEY)
        self.root.wm_attributes("-transparentcolor", self.TRANSPARENT_KEY)

        self.pet_w, self.pet_h = self.sprites.size
        left, top, right, bottom = get_work_area()
        self.area = (left, top, right, bottom)
        margin = int(self.cfg["bottom_margin"])
        self.y = float(bottom - self.pet_h - margin)
        # 默认右下角，不自动横跑
        self.x = float(right - self.pet_w - 28)
        self.base_speed = float(self.cfg["speed"])
        self.vx = self.base_speed
        self._key_dir = (0, 0)  # (dx, dy) 按键移动

        self.root.geometry(f"{self.pet_w}x{self.pet_h}+{int(self.x)}+{int(self.y)}")
        self.label = tk.Label(
            self.root, bg=self.TRANSPARENT_KEY, bd=0, highlightthickness=0, cursor="hand2"
        )
        self.label.pack(fill="both", expand=True)

        self._frame_i = 0
        self._anim_acc = 0.0
        self._bridge_t = 0.0
        self._last_t = time.time()
        self._action = "walk"
        self._jump_phase = 0.0

        self.bubble = SpeechBubble(self.root)
        self.ball = BallToy(self.root, self.area)
        self.treats = TreatRain(self.root, self.area)
        self.rps = RpsPanel(self.root, self._on_rps_pick)

        self._menu = tk.Menu(self.root, tearoff=0)
        self._menu.add_command(label="摸摸", command=self._on_pet)
        self._menu.add_command(label="喂食（中键）", command=self._on_feed)
        self._menu.add_command(label="投喂零食", command=self._on_treat_game)
        self._menu.add_command(label="看心情", command=self._on_mood)
        self._menu.add_separator()
        self._menu.add_command(label="计分追球", command=self._on_fetch_game)
        self._menu.add_command(label="扔球玩", command=self._on_play_ball)
        self._menu.add_command(label="和小七猜拳", command=self._on_rps)
        self._menu.add_separator()
        self._menu.add_command(label="蹦跳（双击）", command=self._on_jump)
        self._menu.add_command(label="连跳", command=self._on_hop)
        self._menu.add_command(label="晃身子", command=self._on_wiggle)
        self._menu.add_command(label="转圈开心", command=self._on_spin)
        self._menu.add_command(label="睡觉 / 叫醒", command=self._on_sleep_toggle)
        self._menu.add_command(label="跟随鼠标 开/关", command=self._on_chase_toggle)
        self._menu.add_command(label="锁定位置 开/关", command=self._on_stay_toggle)
        self._menu.add_separator()
        self._menu.add_command(label="暂停 / 继续", command=self._toggle_pause)
        self._menu.add_command(label="回到桌面底部", command=self._snap_bottom)
        self._menu.add_command(label="切换点击穿透", command=self._toggle_click_through)
        self._menu.add_command(label="重新加载素材", command=self.reload_sprites)
        self._menu.add_separator()
        self._menu.add_command(label="退出", command=self.shutdown)

        for w in (self.root, self.label):
            w.bind("<ButtonPress-1>", self._on_press)
            w.bind("<B1-Motion>", self._on_drag)
            w.bind("<ButtonRelease-1>", self._on_release)
            w.bind("<Double-Button-1>", self._on_double)
            w.bind("<Button-2>", lambda e: self._on_feed())
            w.bind("<Button-3>", self._on_right_click)

        self.root.bind("<Escape>", lambda e: self.shutdown())
        self.root.update_idletasks()
        self.root.after(80, self._setup_win32)
        self.tray = TrayIcon(self)
        self.tray.start()
        self._say("嗨～", 1200)
        self._tick()

    def _say(self, text: str, ms: int = 1800) -> None:
        if self._say_cd > 0 and ms < 2000:
            return
        self._say_cd = 0.35
        self.bubble.show(text, int(self.x + self.pet_w / 2), int(self.y), ms)

    def _hwnd(self) -> int | None:
        try:
            import win32gui

            return win32gui.FindWindow(None, "DesktopPetDog") or self.root.winfo_id()
        except Exception:
            return None

    def _setup_win32(self) -> None:
        hwnd = self._hwnd()
        if hwnd:
            apply_window_styles(hwnd, bool(self.cfg.get("click_through", False)))

    def _toggle_pause(self) -> None:
        self.paused = not self.paused
        self._say("暂停啦" if self.paused else "继续玩！")

    def _toggle_click_through(self) -> None:
        self.cfg["click_through"] = not bool(self.cfg.get("click_through", False))
        save_config(self.cfg)
        self._setup_win32()
        on = self.cfg["click_through"]
        messagebox.showinfo(
            PET_NAME,
            "已开启点击穿透。" if on else "已关闭点击穿透，可互动。",
        )

    def _snap_bottom(self) -> None:
        left, top, right, bottom = get_work_area()
        self.area = (left, top, right, bottom)
        self.ball.area = self.area
        self.treats.area = self.area
        self.y = float(bottom - self.pet_h - int(self.cfg["bottom_margin"]))
        self._ground_y = self.y
        self._user_pinned = False
        self._flinging = False

    def _stop_minigames(self) -> None:
        self.treats.clear()
        self.brain.treat_mode = False
        self.brain.fetch_mode = False
        self.ball.hide()
        self.rps.hide()
        if self.brain.state in (State.TREAT, State.PLAY):
            self.brain.state = State.IDLE
            self.brain.speed_mul = 1.0

    def _on_treat_game(self) -> None:
        if self.brain.state == State.SLEEP:
            self._say(self.brain.wake())
        self._chase_mouse = False
        self.ball.hide()
        self.rps.hide()
        self._say(self.brain.start_treat_game())
        self.treats.start()
        self._frame_i = 0

    def _on_fetch_game(self) -> None:
        if self.brain.state == State.SLEEP:
            self._say(self.brain.wake())
        self._chase_mouse = False
        self.treats.clear()
        self.rps.hide()
        self._say(self.brain.play(fetch_game=True), 2000)
        self.ball.spawn_near(self.x, self.y)
        self._catch_burst = 0
        self._frame_i = 0

    def _on_rps(self) -> None:
        if self.brain.state == State.SLEEP:
            self._say(self.brain.wake())
        self._stop_minigames()
        self._say(f"{PET_NAME}准备好啦，来猜拳！")
        self.rps.show_near(int(self.x + self.pet_w / 2), int(self.y))

    def _on_rps_pick(self, choice: str) -> tuple[str, str, str]:
        result, pet_choice, line = self.brain.play_rps(choice)
        self._say(line, 2600)
        self._frame_i = 0
        self._jump_phase = 0.0
        return result, pet_choice, line

    def _floor_y(self) -> float:
        _l, _t, _r, bottom = self.area
        return float(bottom - self.pet_h - int(self.cfg["bottom_margin"]))

    def _on_press(self, event) -> None:
        if self.cfg.get("click_through"):
            return
        self._dragging = True
        self._long_press_done = False
        self._flinging = False
        self._press_t = time.time()
        self._press_xy = (event.x_root, event.y_root)
        self._drop_start_y = self.y
        self._drag_ox = event.x_root - int(self.x)
        self._drag_oy = event.y_root - int(self.y)
        self._drag_samples = [(self._press_t, float(event.x_root), float(event.y_root))]

    def _on_drag(self, event) -> None:
        if not self._dragging:
            return
        now = time.time()
        self.x = float(event.x_root - self._drag_ox)
        self.y = float(event.y_root - self._drag_oy)
        left, top, right, bottom = self.area
        self.x = max(left, min(self.x, right - self.pet_w))
        self.y = max(top, min(self.y, bottom - self.pet_h))
        self._drag_samples.append((now, float(event.x_root), float(event.y_root)))
        if len(self._drag_samples) > 8:
            self._drag_samples = self._drag_samples[-8:]
        # 长按几乎不动 = 蹭蹭
        dx = abs(event.x_root - self._press_xy[0])
        dy = abs(event.y_root - self._press_xy[1])
        if (
            not self._long_press_done
            and now - self._press_t >= 0.7
            and dx < 8
            and dy < 8
        ):
            self._long_press_done = True
            if self.brain.state == State.SLEEP:
                self._say(self.brain.wake())
            else:
                self._say(self.brain.cuddle())
                self._frame_i = 0
        self.root.geometry(f"{self.pet_w}x{self.pet_h}+{int(self.x)}+{int(self.y)}")

    def _release_velocity(self) -> tuple[float, float]:
        samples = self._drag_samples
        if len(samples) < 2:
            return 0.0, 0.0
        t0, x0, y0 = samples[0]
        t1, x1, y1 = samples[-1]
        dt = max(0.016, t1 - t0)
        # 用末尾几帧估速，更接近甩的瞬间
        if len(samples) >= 3:
            t0, x0, y0 = samples[-3]
            dt = max(0.016, t1 - t0)
        return (x1 - x0) / dt / 60.0, (y1 - y0) / dt / 60.0

    def _on_release(self, event) -> None:
        if not self._dragging:
            return
        self._dragging = False
        dx = abs(event.x_root - self._press_xy[0])
        dy = abs(event.y_root - self._press_xy[1])
        held = time.time() - self._press_t
        fall = self.y - self._drop_start_y
        vx, vy = self._release_velocity()
        speed = math.hypot(vx, vy)

        if self._long_press_done:
            self._user_pinned = True
            return

        if dx < 6 and dy < 6 and held < 0.45:
            self._register_click_combo()
            return

        self._user_pinned = True
        # 甩飞：速度够大则抛物线
        if speed > 4.5 or (held < 0.35 and speed > 2.8):
            self._start_fling(vx * 14, vy * 14)
            return
        if fall > 120:
            self._say(self.brain.scare())
            self._frame_i = 0

    def _register_click_combo(self) -> None:
        now = time.time()
        self._click_times = [t for t in self._click_times if now - t < 1.0]
        self._click_times.append(now)
        n = len(self._click_times)
        if n >= 3:
            self._click_times.clear()
            self._ignore_next_pet = True
            if self.brain.state == State.SLEEP:
                self._say(self.brain.wake())
            else:
                self._say(self.brain.spin())
                self._frame_i = 0
                self._jump_phase = 0.0
            return
        # 单击摸摸；双击由 Double-Button 处理蹦跳，这里仍摸一下也无妨，
        # 但第二次点击若很快到来会被 double 覆盖。为减少连点冲突：仅第 1 次摸。
        if n == 1:
            self._on_pet()

    def _start_fling(self, vx: float, vy: float) -> None:
        self._flinging = True
        self._chase_mouse = False
        self.ball.hide()
        self._f_vx = max(-28.0, min(28.0, vx))
        self._f_vy = max(-32.0, min(18.0, vy - 4))
        self._ground_y = self._floor_y()
        self._user_pinned = False
        self._say("呜哇——", 900)

    def _update_fling(self, dt: float) -> None:
        left, top, right, bottom = self.area
        self._f_vy += 55.0 * dt
        self.x += self._f_vx * dt * 60
        self.y += self._f_vy * dt * 60
        # 撞墙反弹
        if self.x <= left:
            self.x = float(left)
            self._f_vx *= -0.55
        elif self.x + self.pet_w >= right:
            self.x = float(right - self.pet_w)
            self._f_vx *= -0.55
        if self.y < top:
            self.y = float(top)
            self._f_vy = abs(self._f_vy) * 0.4

        floor = self._floor_y()
        if self.y >= floor:
            self.y = floor
            impact = abs(self._f_vy)
            self._flinging = False
            self._f_vx = 0.0
            self._f_vy = 0.0
            hard = impact > 12 or (self._drop_start_y + 40 < floor and impact > 7)
            line = self.brain.fling_land(hard=hard)
            self._say(line)
            self._frame_i = 0
            self._jump_phase = 0.0

        photo = self.sprites.get_tk("jump", self._frame_i, self.brain.facing)
        self.label.configure(image=photo)
        self.label.image = photo
        self.root.geometry(f"{self.pet_w}x{self.pet_h}+{int(self.x)}+{int(self.y)}")
        self._frame_i += 1

    def _on_right_click(self, event) -> None:
        if self.cfg.get("click_through"):
            return
        try:
            self._menu.tk_popup(event.x_root, event.y_root)
        except tk.TclError:
            return
        finally:
            try:
                self._menu.grab_release()
            except tk.TclError:
                pass

    def _on_double(self, _e=None) -> None:
        # 双击优先蹦跳；清掉连点以免马上转圈
        self._click_times.clear()
        self._ignore_next_pet = True
        self._on_jump()

    def _on_pet(self) -> None:
        if self._ignore_next_pet:
            self._ignore_next_pet = False
            return
        if self.brain.state == State.SLEEP:
            self._say(self.brain.wake())
            return
        line = self.brain.pet()
        if self.brain.affection > 0 and self.brain.affection % 5 == 0:
            line = f"{line}（亲密度 {self.brain.affection}）"
        self._say(line)
        self._frame_i = 0

    def _on_mood(self) -> None:
        self._say(self.brain.mood_text(), 2400)

    def _on_feed(self) -> None:
        if self.brain.state == State.SLEEP:
            self._say(self.brain.wake())
        self._say(self.brain.feed())
        self._frame_i = 0

    def _on_jump(self) -> None:
        if self.brain.state == State.SLEEP:
            self._say(self.brain.wake())
            return
        line = self.brain.jump()
        if line:
            self._say(line)
        self._frame_i = 0
        self._jump_phase = 0.0

    def _on_hop(self) -> None:
        if self.brain.state == State.SLEEP:
            self._say(self.brain.wake())
            return
        line = self.brain.hop()
        if line:
            self._say(line)
        self._frame_i = 0
        self._jump_phase = 0.0

    def _on_tilt(self) -> None:
        if self.brain.state == State.SLEEP:
            self._say(self.brain.wake())
            return
        line = self.brain.tilt()
        if line:
            self._say(line)
        self._frame_i = 0

    def _on_wiggle(self) -> None:
        if self.brain.state == State.SLEEP:
            self._say(self.brain.wake())
            return
        line = self.brain.wiggle()
        if line:
            self._say(line)
        self._frame_i = 0

    def _on_spin(self) -> None:
        if self.brain.state == State.SLEEP:
            self._say(self.brain.wake())
            return
        self._say(self.brain.spin())
        self._frame_i = 0
        self._jump_phase = 0.0

    def _on_play_ball(self) -> None:
        if self.brain.state == State.SLEEP:
            self._say(self.brain.wake())
        self.treats.clear()
        self.brain.treat_mode = False
        self._say(self.brain.play(fetch_game=False))
        self.ball.spawn_near(self.x, self.y)
        self._catch_burst = 0
        self._frame_i = 0

    def _on_sleep_toggle(self) -> None:
        if self.brain.state == State.SLEEP:
            self._say(self.brain.wake())
        else:
            self._stop_minigames()
            self._chase_mouse = False
            self._say(self.brain.sleep(), 2200)

    def _on_chase_toggle(self) -> None:
        self._chase_mouse = not self._chase_mouse
        if self._chase_mouse:
            self.brain.stay_put = False
            self._stop_minigames()
            self._say(self.brain.chase(True))
        else:
            self._say(self.brain.chase(False))

    def _on_stay_toggle(self) -> None:
        self.brain.stay_put = not self.brain.stay_put
        if self.brain.stay_put:
            self._chase_mouse = False
            if self.brain.state == State.CHASE:
                self.brain.chase(False)
            if self.brain.state == State.WALK:
                self.brain.state = State.IDLE
            self.brain.speed_mul = 1.0
            self._key_dir = (0, 0)
            self._user_pinned = True
            self._say("锁定啦，按键也不动～")
        else:
            self._say("方向键或 WASD 移动哦")
            self.brain.state = State.IDLE
            self.brain._next_decision = time.time() + 1.5

    def _poll_move_keys(self) -> tuple[int, int]:
        """返回按键方向 (dx, dy)：-1/0/1。"""
        left = key_down(VK_LEFT) or key_down(VK_A)
        right = key_down(VK_RIGHT) or key_down(VK_D)
        up = key_down(VK_UP) or key_down(VK_W)
        down = key_down(VK_DOWN) or key_down(VK_S)
        dx = (-1 if left and not right else 1 if right and not left else 0)
        dy = (-1 if up and not down else 1 if down and not up else 0)
        return dx, dy

    def reload_sprites(self) -> None:
        self.cfg = load_config()
        folder = ensure_sprites()
        self.sprites = SpriteBank(folder, scale=float(self.cfg["scale"]))
        self.pet_w, self.pet_h = self.sprites.size
        left, top, right, bottom = get_work_area()
        self.area = (left, top, right, bottom)
        self.ball.area = self.area
        self.treats.area = self.area
        if not self._user_pinned:
            self.y = float(bottom - self.pet_h - int(self.cfg["bottom_margin"]))
        self._say("换好造型啦")

    def _tick(self) -> None:
        if not self._alive:
            return
        now = time.time()
        dt = min(0.1, now - self._last_t)
        self._last_t = now
        self._say_cd = max(0.0, self._say_cd - dt)
        self._near_tilt_cd = max(0.0, self._near_tilt_cd - dt)

        if self._flinging and not self.paused:
            self._update_fling(dt)
        elif not self.paused and not self._dragging:
            self._update(dt)
        elif self._dragging:
            photo = self.sprites.get_tk(self._action, self._frame_i, self.brain.facing)
            self.label.configure(image=photo)
            self.label.image = photo
        self.root.after(16, self._tick)

    def _move_toward(self, tx: float, ty: float, speed: float) -> None:
        cx = self.x + self.pet_w / 2
        cy = self.y + self.pet_h / 2
        dx, dy = tx - cx, ty - cy
        dist = math.hypot(dx, dy) or 1.0
        if dist < 18:
            return
        self.brain.facing = "right" if dx > 0 else "left"
        self.x += speed * dx / dist
        if abs(dy) > 30:
            self.y += speed * 0.55 * dy / dist
        left, top, right, bottom = self.area
        self.x = max(left, min(self.x, right - self.pet_w))
        self.y = max(top, min(self.y, bottom - self.pet_h))

    def _cursor_near(self, radius: float = 180.0) -> tuple[bool, float, float, float]:
        mx, my = get_cursor_pos()
        cx = self.x + self.pet_w / 2
        cy = self.y + self.pet_h / 2
        dist = math.hypot(mx - cx, my - cy)
        return dist <= radius, mx, my, dist

    def _update(self, dt: float) -> None:
        # 无聊时自己求扔球（待命时不乱跑去追）
        if (
            self.brain.want_ball
            and not self.brain.stay_put
            and self.brain.state in (State.WALK, State.IDLE, State.TILT, State.HOP)
        ):
            self.brain.want_ball = False
            if self.brain.last_line:
                self._say(self.brain.last_line, 1400)
            self.brain.play(fetch_game=False)
            self.ball.spawn_near(self.x, self.y)
            self._frame_i = 0

        if self.brain.just_woke:
            self.brain.just_woke = False
            if self.brain.last_line:
                self._say(self.brain.last_line, 1400)
            # 睡醒 → 站姿桥接 → 待机
            self._bridge_t = 0.28
            self._frame_i = 0

        prev_state = self.brain.state
        prev_fetch = self.brain.fetch_mode
        self._action = self.brain.update(dt)
        if self.brain.state != prev_state and self.brain.state in (
            State.TILT,
            State.WIGGLE,
            State.HOP,
            State.JUMP,
            State.SPIN,
            State.SLEEP,
            State.EAT,
            State.HAPPY,
        ):
            # 接零食时的 EAT 已在碰撞处冒泡，避免重复
            if not (self.brain.state == State.EAT and self.brain.treat_mode):
                if self.brain.last_line:
                    self._say(self.brain.last_line, 1400)
            self._frame_i = 0
            self._jump_phase = 0.0
            # 切入主动作前先短站姿匹配
            if self.brain.state != State.SLEEP:
                self._bridge_t = 0.18
        if prev_state == State.SLEEP and self.brain.state != State.SLEEP:
            self._bridge_t = 0.28
            self._frame_i = 0
        # PLAY / 计分追球结束
        if prev_state == State.PLAY and self.brain.state != State.PLAY:
            if self.brain.last_line:
                self._say(self.brain.last_line, 1600)
            if not self.brain.fetch_mode:
                self.ball.hide()
            self._catch_burst = 0
        if prev_fetch and not self.brain.fetch_mode and self.brain.state == State.SPIN:
            self.ball.hide()

        fps = max(1, int(self.cfg["fps"]))
        if self.brain.state in (
            State.PLAY,
            State.CHASE,
            State.TREAT,
            State.JUMP,
            State.HOP,
            State.SPIN,
            State.WIGGLE,
            State.TILT,
        ):
            fps = max(fps, 12)
        # 主动作后段减速缓冲
        try:
            seq_n = max(1, len(self.sprites.frames.get(self._action, [])))
            prog = (self._frame_i % seq_n) / seq_n
            if prog > 0.7 and self.brain.state in (
                State.JUMP,
                State.HOP,
                State.SPIN,
                State.WIGGLE,
                State.TILT,
                State.HAPPY,
                State.EAT,
            ):
                fps = max(6, int(fps * 0.65))
        except Exception:
            pass
        if self._bridge_t > 0:
            self._bridge_t = max(0.0, self._bridge_t - dt)
            fps = max(6, int(fps * 0.5))
        self._anim_acc += dt
        frame_dur = 1.0 / fps
        while self._anim_acc >= frame_dur:
            self._anim_acc -= frame_dur
            if self._bridge_t <= 0:
                self._frame_i += 1

        speed = self.base_speed * self.brain.speed_mul

        draw_y = self.y
        draw_x = self.x
        if self.brain.state == State.JUMP:
            self._jump_phase += dt * 9
            draw_y = self.y - abs(math.sin(self._jump_phase)) * 34
        elif self.brain.state == State.HOP:
            self._jump_phase += dt * 14
            draw_y = self.y - abs(math.sin(self._jump_phase)) * 22
            draw_x = self.x + math.sin(self._jump_phase * 0.5) * 6
        elif self.brain.state == State.SPIN:
            self._jump_phase += dt * 12
            draw_y = self.y - abs(math.sin(self._jump_phase)) * 18
            draw_x = self.x + math.sin(self._jump_phase) * 10
        elif self.brain.state == State.WIGGLE:
            self._jump_phase += dt * 16
            draw_x = self.x + math.sin(self._jump_phase) * 5
            draw_y = self.y - abs(math.sin(self._jump_phase * 2)) * 3
        elif self.brain.state == State.SCARE:
            self._jump_phase += dt * 20
            draw_x = self.x + math.sin(self._jump_phase) * 8
            draw_y = self.y - abs(math.sin(self._jump_phase)) * 12

        near, mx, my, _dist = self._cursor_near(180)
        pet_cx = self.x + self.pet_w / 2
        pet_cy = self.y + self.pet_h / 2

        # 按键上下左右移动（全局检测，不自动乱跑）
        busy_game = self.brain.state in (State.PLAY, State.TREAT, State.CHASE, State.SLEEP) or self._chase_mouse
        key_dx, key_dy = (0, 0) if (self.brain.stay_put or busy_game) else self._poll_move_keys()
        self._key_dir = (key_dx, key_dy)
        key_moving = key_dx != 0 or key_dy != 0
        if key_moving:
            move_speed = max(2.2, self.base_speed * 4.5)
            self.x += move_speed * key_dx
            self.y += move_speed * key_dy
            left, top, right, bottom = self.area
            self.x = max(left, min(self.x, right - self.pet_w))
            self.y = max(top, min(self.y, bottom - self.pet_h))
            if key_dx != 0:
                self.brain.facing = "right" if key_dx > 0 else "left"
            if self.brain.state in (State.IDLE, State.WALK):
                self.brain.state = State.WALK
            self._action = "walk_blink" if self.brain.blink else "walk"
            draw_x, draw_y = self.x, self.y
            pet_cx = self.x + self.pet_w / 2
            pet_cy = self.y + self.pet_h / 2
            self._user_pinned = True

        # 接零食：下落 + 追逐
        if self.brain.treat_mode or self.treats.active:
            if self.brain.state == State.EAT:
                # 吃的时候零食继续掉，暂不跑
                caught = self.treats.update(dt, pet_cx, pet_cy, pet_cx)
            else:
                target = None
                if self.treats._items:
                    target = min(
                        self.treats._items,
                        key=lambda it: abs(it["x"] - pet_cx),
                    )
                if target is not None and self.brain.state in (State.TREAT, State.WALK, State.IDLE):
                    if self.brain.state != State.TREAT:
                        self.brain.state = State.TREAT
                        self.brain.speed_mul = 2.0
                    self._move_toward(target["x"] + 16, target["y"] + 16, speed * 1.15)
                    draw_x, draw_y = self.x, self.y
                    pet_cx = self.x + self.pet_w / 2
                    pet_cy = self.y + self.pet_h / 2
                caught = self.treats.update(dt, pet_cx, pet_cy, pet_cx)
            for _kind in caught:
                self._say(self.brain.on_catch_treat(), 900)
                self._frame_i = 0
            if (
                self.brain.treat_mode
                and not self.treats.active
                and self.brain.state != State.EAT
            ):
                self._say(self.brain.end_treat_game(), 2000)
                self._frame_i = 0
                self._jump_phase = 0.0

        if self.brain.state == State.SLEEP:
            pass
        elif self.brain.state == State.CHASE or self._chase_mouse:
            self._move_toward(mx, my, speed)
            draw_x, draw_y = self.x, self.y
        elif self.brain.state == State.PLAY and self.ball.active:
            self._move_toward(self.ball.x + 14, self.ball.y + 14, speed)
            draw_x, draw_y = self.x, self.y
            if math.hypot(
                self.x + self.pet_w / 2 - self.ball.x,
                self.y + self.pet_h / 2 - self.ball.y,
            ) < 40:
                line = self.brain.on_catch_ball()
                self._catch_burst += 1
                self._say(line, 1200)
                self._frame_i = 0
                if self.brain.state == State.SPIN:
                    self.ball.hide()
                else:
                    self.ball._toss()
                if random.random() < 0.5 and self.brain.state == State.PLAY:
                    self._jump_phase = 0.0
                    draw_y = self.y - 10
        elif self.brain.state == State.TREAT:
            # 位移已在零食逻辑里处理
            draw_x, draw_y = self.x, min(draw_y, self.y)
        elif self.brain.state in (State.WALK, State.IDLE) and near and not self.brain.treat_mode and not key_moving:
            self.brain.facing = "right" if mx >= self.x + self.pet_w / 2 else "left"
            if self._near_tilt_cd <= 0 and random.random() < 0.02:
                self.brain.tilt(silent=False)
                self._near_tilt_cd = 3.2
                self._frame_i = 0
                if self.brain.last_line:
                    self._say(self.brain.last_line, 900)
            draw_x = self.x
        elif self.brain.state == State.WALK and not key_moving:
            # 松开按键后站定，改 idle
            self.brain.state = State.IDLE
            self._action = "idle_blink" if self.brain.blink else "idle"
            draw_x = self.x

        # 接零食时动作帧
        if self.brain.state == State.TREAT:
            self._action = "walk_blink" if self.brain.blink else "walk"

        if getattr(self, "_bridge_t", 0) > 0 and "stand" in self.sprites.frames:
            photo = self.sprites.get_tk("stand", 0, self.brain.facing)
        else:
            photo = self.sprites.get_tk(self._action, self._frame_i, self.brain.facing)
        self.label.configure(image=photo)
        self.label.image = photo
        self.root.geometry(f"{self.pet_w}x{self.pet_h}+{int(draw_x)}+{int(draw_y)}")

    def shutdown(self) -> None:
        self._alive = False
        self.bubble.destroy()
        self.ball.destroy()
        self.treats.destroy()
        self.rps.destroy()
        self.tray.stop()
        try:
            self.root.destroy()
        except Exception:
            pass

    def run(self) -> None:
        print(f"{PET_NAME}已启动")
        print("方向键或 WASD 四向移动 | 右键小游戏 | 锁定位置可关掉按键")
        self._say(f"我是{PET_NAME}～", 1600)
        self.root.mainloop()


def write_custom_readme() -> None:
    ASSETS_CUSTOM.mkdir(parents=True, exist_ok=True)
    (ASSETS_CUSTOM / "如何自定义.txt").write_text(
        """自定义 + 互动说明
================
素材: python make_pet_from_photo.py 透明图.png

小游戏（右键）:
  投喂零食 = 天上掉零食，跑去接
  计分追球 = 接到 5 个庆祝
  和小七猜拳 = 石头剪刀布（计分）

其它:
  单击摸摸 / 连点转圈 / 长按蹭蹭 / 中键喂食
""",
        encoding="utf-8",
    )


def write_default_config() -> None:
    save_config(load_config())


def main() -> None:
    write_default_config()
    write_custom_readme()
    ensure_sprites()
    DesktopPet().run()


if __name__ == "__main__":
    main()
