"""
小七 · pygame 桌宠（地面物理版）
- 平地跑/走/闲逛：锁定 ground_y，只允许水平移动
- 跳跃：抛物线离地，落地立刻回 ground_y
- 落地校验：非跳跃态高于地面强制拉回
- 参数全部来自 config.json
禁止 ffmpeg。
用法: python pygame_pet.py
"""
from __future__ import annotations

import json
import math
import random
import sys
import time
from pathlib import Path

import pygame

from audio_manager import PetAudioManager

ROOT = Path(__file__).resolve().parent
CUSTOM = ROOT / "assets" / "custom"
DEFAULT = ROOT / "assets" / "default"
CFG_PATH = ROOT / "config.json"

# Win32 置顶（可选）
try:
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    HAS_WIN32 = True
except Exception:
    HAS_WIN32 = False


def load_cfg() -> dict:
    defaults = {
        "scale": 0.53,
        "speed": 2.4,
        "fps": 12,
        "bottom_margin": 48,
        "use_custom": True,
        "anim": {
            "idle_fps": 3.2,
            "walk_fps": 12,
            "sleep_fps": 5,
            "jump_fps": 14,
            "happy_fps": 10,
            "sleep_loop": False,
        },
        "physics": {
            "ground_y": None,
            "home_x": None,
            "walk_bob_amp": 2.0,
            "walk_bob_hz": 7.0,
            "jump_height": 72,
            "jump_duration": 0.55,
            "hop_height": 48,
            "hop_duration": 0.4,
            "fade_min": 0.15,
            "fade_max": 0.22,
            "airborne_actions": ["jump", "hop"],
            "ground_actions": ["idle", "walk", "sleep", "happy", "stand"],
        },
        "audio": {
            "enabled": True,
            "master_volume": 0.35,
            "vol_ambient": 0.45,
            "vol_run": 0.4,
            "vol_oneshot": 0.55,
            "files": {},
        },
        "window": {"title": "小七", "always_on_top": True, "colorkey": [255, 0, 255]},
    }
    if CFG_PATH.exists():
        data = json.loads(CFG_PATH.read_text(encoding="utf-8"))
        defaults.update(
            {k: v for k, v in data.items() if k not in ("physics", "window", "anim", "audio")}
        )
        if "physics" in data:
            defaults["physics"].update(data["physics"])
        if "window" in data:
            defaults["window"].update(data["window"])
        if "anim" in data:
            defaults["anim"].update(data["anim"])
        if "audio" in data:
            defaults["audio"].update({k: v for k, v in data["audio"].items() if k != "files"})
            if "files" in data["audio"]:
                defaults["audio"].setdefault("files", {}).update(data["audio"]["files"])
    return defaults


def sprite_folder(cfg: dict) -> Path:
    if cfg.get("use_custom") and (CUSTOM / "walk_0.png").exists():
        return CUSTOM
    if (DEFAULT / "walk_0.png").exists():
        return DEFAULT
    return CUSTOM


def load_sequence(folder: Path, prefix: str, scale: float, colorkey: tuple[int, int, int]) -> list[pygame.Surface]:
    frames: list[pygame.Surface] = []
    i = 0
    while True:
        path = folder / f"{prefix}_{i}.png"
        if not path.exists():
            break
        img = pygame.image.load(str(path)).convert_alpha()
        if scale != 1.0:
            w = max(1, int(img.get_width() * scale))
            h = max(1, int(img.get_height() * scale))
            img = pygame.transform.smoothscale(img, (w, h))
        frames.append(img)
        i += 1
    return frames


class PetPhysics:
    """地面锁定 + 抛物线跳跃 + 落地校验。"""

    def __init__(self, cfg: dict, screen_h: int, sprite_h: int):
        phy = cfg["physics"]
        margin = int(cfg.get("bottom_margin", 48))
        # ground_y = 角色顶部 Y（脚贴地时的窗口/角色原点）
        gy = phy.get("ground_y")
        self.ground_y = float(gy if gy is not None else screen_h - sprite_h - margin)
        hx = phy.get("home_x")
        self.home_x = float(hx if hx is not None else 80)
        self.home_y = self.ground_y
        self.walk_bob_amp = float(phy.get("walk_bob_amp", 2.0))
        self.walk_bob_hz = float(phy.get("walk_bob_hz", 7.0))
        self.jump_height = float(phy.get("jump_height", 72))
        self.jump_duration = float(phy.get("jump_duration", 0.55))
        self.hop_height = float(phy.get("hop_height", 48))
        self.hop_duration = float(phy.get("hop_duration", 0.4))
        self.airborne = set(phy.get("airborne_actions", ["jump", "hop"]))
        self.ground_actions = set(phy.get("ground_actions", ["idle", "walk", "sleep", "happy", "stand"]))

        self.x = self.home_x
        self.y = self.ground_y
        self.facing = 1
        self.action = "idle"
        self.air_t = 0.0
        self.air_dur = 0.0
        self.air_h = 0.0
        self.bob_t = 0.0
        self._draw_y_off = 0.0

    def start_jump(self, kind: str = "jump") -> None:
        self.action = kind if kind in self.airborne else "jump"
        self.air_t = 0.0
        if self.action == "hop":
            self.air_dur = self.hop_duration
            self.air_h = self.hop_height
        else:
            self.air_dur = self.jump_duration
            self.air_h = self.jump_height
        self.y = self.ground_y

    def end_action_to_idle(self) -> None:
        """动画结束：垂直中心复位到待机地面基准 ground_y。"""
        self.action = "idle"
        self.air_t = 0.0
        self.air_dur = 0.0
        self._draw_y_off = 0.0
        self.y = self.ground_y

    def is_airborne(self) -> bool:
        return self.action in self.airborne and self.air_t < self.air_dur

    def enforce_ground(self) -> None:
        """落地校验：非跳跃态一旦高于地面立刻回 ground_y。"""
        if self.is_airborne():
            return
        if self.y != self.ground_y:
            self.y = self.ground_y
        self._draw_y_off = min(self._draw_y_off, self.walk_bob_amp)

    def update(self, dt: float, moving_x: bool) -> None:
        if self.is_airborne():
            self.air_t += dt
            # 抛物线：y = ground - 4h t (1-t)，t∈[0,1]
            t = min(1.0, self.air_t / max(1e-6, self.air_dur))
            lift = 4.0 * self.air_h * t * (1.0 - t)
            self.y = self.ground_y - lift
            self._draw_y_off = 0.0
            if self.air_t >= self.air_dur:
                self.y = self.ground_y
                self.end_action_to_idle()
        else:
            # 平地：锁定 ground_y
            self.y = self.ground_y
            if moving_x and self.action in ("walk", "idle"):
                self.action = "walk"
                self.bob_t += dt
                # 极微小脚步起伏，不会浮空
                self._draw_y_off = -abs(math.sin(self.bob_t * self.walk_bob_hz * math.tau)) * self.walk_bob_amp
            else:
                if self.action == "walk":
                    self.action = "idle"
                self._draw_y_off = 0.0
                self.bob_t = 0.0

        self.enforce_ground()

    def draw_y(self) -> float:
        if self.is_airborne():
            return self.y
        return self.ground_y + self._draw_y_off


class PetApp:
    def __init__(self) -> None:
        self.cfg = load_cfg()
        pygame.init()
        pygame.display.set_caption(str(self.cfg["window"].get("title", "小七")))

        # 透明色键窗口：铺满工作区宽、高度仅宠物层
        info = pygame.display.Info()
        self.screen_w = int(info.current_w)
        self.screen_h = int(info.current_h)
        flags = pygame.NOFRAME
        self.screen = pygame.display.set_mode((self.screen_w, self.screen_h), flags)
        self.colorkey = tuple(self.cfg["window"].get("colorkey", [255, 0, 255]))
        self.screen.fill(self.colorkey)
        pygame.display.set_colorkey(self.colorkey)

        if HAS_WIN32 and self.cfg["window"].get("always_on_top", True):
            hwnd = pygame.display.get_wm_info().get("window")
            if hwnd:
                HWND_TOPMOST = -1
                SWP_NOMOVE = 0x0002
                SWP_NOSIZE = 0x0001
                user32.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE)

        folder = sprite_folder(self.cfg)
        scale = float(self.cfg.get("scale", 0.53))
        ck = self.colorkey
        self.seqs: dict[str, list[pygame.Surface]] = {}
        for pref in ("idle", "walk", "jump", "sleep", "happy"):
            seq = load_sequence(folder, pref, scale, ck)
            if seq:
                self.seqs[pref] = seq
        if "walk" not in self.seqs and "idle" in self.seqs:
            self.seqs["walk"] = self.seqs["idle"]
        if "jump" not in self.seqs:
            self.seqs["jump"] = self.seqs.get("happy") or self.seqs.get("walk") or self.seqs["idle"]
        if "idle" not in self.seqs:
            raise SystemExit(f"找不到精灵，请先生成 assets/custom：{folder}")

        sh = self.seqs["idle"][0].get_height()
        self.phys = PetPhysics(self.cfg, self.screen_h, sh)
        self.speed = float(self.cfg.get("speed", 2.4))
        self.fps = int(self.cfg.get("fps", 12))
        self.anim_cfg = self.cfg.get("anim", {})
        self.frame_i = 0
        self.frame_t = 0.0
        self.clock = pygame.time.Clock()
        self.running = True
        self.vx = self.speed
        self.fade_a = 255
        self.fade_t = 0.0
        self.fade_dur = 0.0
        self.prev_surf: pygame.Surface | None = None
        phy = self.cfg["physics"]
        self.fade_min = float(phy.get("fade_min", 0.15))
        self.fade_max = float(phy.get("fade_max", 0.22))
        self.sleep_hold = False

        # 音效：对接动画状态机
        self.audio = PetAudioManager(ROOT, self.cfg.get("audio"))
        self.audio.init_mixer()
        self.audio.load_all()
        self.audio.start_bgm()

    def current_seq(self) -> list[pygame.Surface]:
        act = self.phys.action
        if act == "hop":
            act = "jump"
        return self.seqs.get(act) or self.seqs["idle"]

    def start_fade(self) -> None:
        seq = self.current_seq()
        # 直接引用当前帧，避免每帧 copy 造成切换卡顿
        self.prev_surf = seq[self.frame_i % len(seq)]
        self.fade_dur = self.fade_min + random.random() * (self.fade_max - self.fade_min)
        self.fade_t = self.fade_dur
        self.fade_a = 255

    def set_action(self, name: str, *, from_click: bool = False) -> None:
        prev = self.phys.action
        if name == prev and not from_click:
            return
        self.start_fade()
        if name in ("jump", "hop"):
            self.phys.start_jump(name)
            self.audio.notify_jump_start()
        else:
            if prev == "sleep" and name != "sleep":
                self.audio.notify_wake()
            self.phys.action = name
            self.phys.y = self.phys.ground_y
            self.phys.enforce_ground()
            if name == "sleep":
                self.audio.stop_action_audio()
            elif name == "happy" and not from_click:
                self.audio.notify_scratch()
                self.audio.notify_excited()
        if from_click:
            self.audio.notify_click()
        self.frame_i = 0
        self.frame_t = 0.0
        self.sleep_hold = False

    def _set_locomotion(self, name: str) -> None:
        """idle↔walk 硬切，不走淡入，避免歪头切跑掉帧。"""
        if name == self.phys.action:
            return
        if self.phys.action in ("idle", "walk") and name in ("idle", "walk"):
            old_len = max(1, len(self.current_seq()))
            self.phys.action = name
            new_len = max(1, len(self.current_seq()))
            self.frame_i = 0 if name == "walk" else int(self.frame_i * new_len / old_len) % new_len
            self.frame_t = 0.0
            self.fade_t = 0.0
            self.prev_surf = None
            return
        self.set_action(name)

    def action_fps(self) -> float:
        a = self.phys.action
        cfg = self.anim_cfg
        if a == "idle":
            return float(cfg.get("idle_fps", 3.2))
        if a == "walk":
            return float(cfg.get("walk_fps", 12))
        if a == "sleep":
            return float(cfg.get("sleep_fps", 5))
        if a in ("jump", "hop"):
            return float(cfg.get("jump_fps", 14))
        if a == "happy":
            return float(cfg.get("happy_fps", 10))
        return float(self.fps)
    def handle_input(self) -> None:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                self.running = False
            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    self.running = False
                elif e.key == pygame.K_SPACE:
                    self.set_action("jump")
                elif e.key == pygame.K_s:
                    self.set_action("sleep" if self.phys.action != "sleep" else "idle")
                elif e.key == pygame.K_h:
                    self.set_action("happy")
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                mx, my = e.pos
                seq = self.current_seq()
                fr = seq[self.frame_i % len(seq)]
                rect = fr.get_rect(topleft=(int(self.phys.x), int(self.phys.draw_y())))
                if rect.collidepoint(mx, my):
                    self.set_action("happy", from_click=True)

        keys = pygame.key.get_pressed()
        moving = False
        if self.phys.action not in ("sleep",) and not self.phys.is_airborne():
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                self.phys.x -= self.speed
                self.phys.facing = -1
                moving = True
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                self.phys.x += self.speed
                self.phys.facing = 1
                moving = True
        # 闲逛：非锁定时缓慢来回
        if (
            not moving
            and self.phys.action in ("idle", "walk")
            and not self.cfg.get("stay_put")
            and not self.phys.is_airborne()
        ):
            self.phys.x += self.vx * 0.35
            moving = abs(self.vx) > 0
            edge_l, edge_r = 20, self.screen_w - 120
            if self.phys.x < edge_l:
                self.vx = abs(self.speed)
                self.phys.facing = 1
            elif self.phys.x > edge_r:
                self.vx = -abs(self.speed)
                self.phys.facing = -1
            self.phys.facing = 1 if self.vx >= 0 else -1

        if moving and self.phys.action in ("idle", "walk"):
            self._set_locomotion("walk")
        elif not moving and self.phys.action == "walk" and not self.phys.is_airborne():
            self._set_locomotion("idle")

        # 水平夹紧；垂直由物理管
        self.phys.x = max(0, min(self.phys.x, self.screen_w - 40))
        return

    def update(self, dt: float) -> None:
        moving_x = self.phys.action == "walk" or abs(self.vx) > 0
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT] or keys[pygame.K_RIGHT] or keys[pygame.K_a] or keys[pygame.K_d]:
            moving_x = True
        self.phys.update(dt, moving_x=moving_x and not self.phys.is_airborne())
        self.phys.enforce_ground()

        # 帧动画：按动作分 fps；睡觉播完停住
        self.frame_t += dt
        frame_dur = 1.0 / max(0.1, self.action_fps())
        seq = self.current_seq()
        sleep_loop = bool(self.anim_cfg.get("sleep_loop", False))
        while self.frame_t >= frame_dur and seq:
            self.frame_t -= frame_dur
            if self.phys.action == "sleep" and not sleep_loop:
                if self.frame_i >= len(seq) - 1:
                    self.frame_i = len(seq) - 1
                    self.sleep_hold = True
                    break
                self.frame_i += 1
            else:
                self.frame_i = (self.frame_i + 1) % len(seq)

        if self.fade_t > 0:
            self.fade_t = max(0.0, self.fade_t - dt)
            self.fade_a = int(255 * (self.fade_t / max(1e-6, self.fade_dur)))

        # 音效跟随动画状态机
        self.audio.sync(
            action=self.phys.action,
            y=self.phys.y,
            ground_y=self.phys.ground_y,
            airborne=self.phys.is_airborne(),
        )

    def draw(self) -> None:
        self.screen.fill(self.colorkey)
        seq = self.current_seq()
        fr = seq[self.frame_i % len(seq)]
        if self.phys.facing < 0:
            fr = pygame.transform.flip(fr, True, False)
        x = int(self.phys.x)
        y = int(self.phys.draw_y())
        if self.prev_surf is not None and self.fade_t > 0:
            old = self.prev_surf
            if self.phys.facing < 0:
                old = pygame.transform.flip(old, True, False)
            # 用临时 surface 设 alpha，避免污染缓存帧
            old_b = old.copy()
            old_b.set_alpha(self.fade_a)
            cur_b = fr.copy()
            cur_b.set_alpha(255 - self.fade_a)
            self.screen.blit(old_b, (x, y))
            self.screen.blit(cur_b, (x, y))
        else:
            self.screen.blit(fr, (x, y))
            self.prev_surf = None
        pygame.display.update()

    def run(self) -> None:
        while self.running:
            dt = self.clock.tick(60) / 1000.0
            self.handle_input()
            self.update(dt)
            # 每次更新后再强制落地校验
            self.phys.enforce_ground()
            self.draw()
        self.audio.shutdown()
        pygame.quit()


def main() -> None:
    PetApp().run()


if __name__ == "__main__":
    main()
