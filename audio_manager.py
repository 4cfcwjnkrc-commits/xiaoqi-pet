"""
小七 · 桌宠音效管理（pygame.mixer）

职责：
- 加载 / 播放 / 暂停 / 停止本地音频
- 按动画状态机自动切换环境循环音与一次性音效
- 切换动作时终止上一动作音频，避免大量叠加
- 全局音量可调，整体偏轻柔

禁止 ffmpeg；音频路径全部来自 config.json 的 audio 段。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pygame


# ---------------------------------------------------------------------------
# 默认路径（相对项目根目录）；可被 config.json["audio"]["files"] 覆盖
# ---------------------------------------------------------------------------
DEFAULT_AUDIO_FILES: dict[str, str] = {
    # 背景音乐（pygame.mixer.music 流式循环）
    "bgm": "assets/audio/bgm_cheerful.wav",
    # 循环音效
    "idle_breath": "assets/audio/idle_breath.wav",  # 待机轻柔呼吸
    "sleep_breath": "assets/audio/sleep_breath.wav",  # 熟睡呼吸
    "run_paw": "assets/audio/run_paw.wav",  # 木地板爪踏
    "run_pant": "assets/audio/run_pant.wav",  # 跑动轻微喘气
    # 单次
    "jump_start": "assets/audio/jump_start.wav",  # 起跳
    "jump_land": "assets/audio/jump_land.wav",  # 落地啪嗒
    "scratch_fur": "assets/audio/scratch_fur.wav",  # 挠头毛发摩擦（happy）
    "wake_stretch": "assets/audio/wake_stretch.wav",  # 唤醒伸懒腰
    # 真实小狗叫声（用户提供的 maltese / small_dog mp3）
    "bark_1": "assets/audio/bark_1.mp3",       # maltese_dog3 短叫
    "bark_2": "assets/audio/bark_2.mp3",       # maltese_dog7
    "bark_excited": "assets/audio/bark_excited.mp3",  # small_dog1 兴奋
}

# 声道分配：循环主层 / 跑动附带喘气 / 单次音效
CH_AMBIENT = 0
CH_RUN_SIDE = 1
CH_ONESHOT = 2


class PetAudioManager:
    """
    动画状态绑定的音效管理器。

    典型用法（对接 pygame_pet 状态机）::

        audio = PetAudioManager(root, cfg["audio"])
        audio.init_mixer()
        audio.load_all()

        # 每帧
        audio.sync(
            action=phys.action,
            y=phys.y,
            ground_y=phys.ground_y,
            airborne=phys.is_airborne(),
        )

        # 事件
        audio.notify_jump_start()
        audio.notify_click()
        audio.notify_wake()
        audio.notify_scratch()  # 进入挠头/happy
    """

    def __init__(self, root: Path, audio_cfg: dict[str, Any] | None = None) -> None:
        self.root = Path(root)
        cfg = dict(audio_cfg or {})

        # ----- 配置变量 -----
        self.enabled: bool = bool(cfg.get("enabled", True))
        # 全局主音量 0~1，整体轻柔默认 0.35
        self.master_volume: float = float(cfg.get("master_volume", 0.35))
        # 各层相对音量（再乘 master）
        self.vol_ambient: float = float(cfg.get("vol_ambient", 0.45))
        self.vol_run: float = float(cfg.get("vol_run", 0.40))
        self.vol_oneshot: float = float(cfg.get("vol_oneshot", 0.55))
        self.vol_bgm: float = float(cfg.get("vol_bgm", 0.28))
        self.bgm_enabled: bool = bool(cfg.get("bgm_enabled", True))

        files_cfg = cfg.get("files") or {}
        self.file_map: dict[str, Path] = {}
        for key, rel in DEFAULT_AUDIO_FILES.items():
            rel_path = files_cfg.get(key, rel)
            self.file_map[key] = (self.root / rel_path).resolve()

        # Sound 缓存（不含 bgm；bgm 走 mixer.music）
        self._sounds: dict[str, pygame.mixer.Sound] = {}
        self._bgm_path: Path | None = self.file_map.get("bgm")
        # 当前环境循环标记："idle" | "sleep" | "run" | None
        self._ambient_mode: str | None = None
        # 上一帧是否腾空（用于检测落地）
        self._was_airborne: bool = False
        # 上一动作
        self._last_action: str | None = None
        self._ready: bool = False
        self._bgm_playing: bool = False

    # ------------------------------------------------------------------
    # 初始化 / 加载
    # ------------------------------------------------------------------
    def init_mixer(self, frequency: int = 22050, size: int = -16, channels: int = 2, buffer: int = 512) -> None:
        """初始化 pygame.mixer（可在 pygame.init 之后调用）。"""
        if not self.enabled:
            return
        if pygame.mixer.get_init() is None:
            pygame.mixer.init(frequency=frequency, size=size, channels=channels, buffer=buffer)
        # 预留足够声道
        pygame.mixer.set_num_channels(max(8, pygame.mixer.get_num_channels()))
        self._ready = True

    def load_all(self) -> None:
        """加载配置中的全部本地音效；BGM 路径校验后供 music 模块使用。"""
        if not self.enabled or not self._ready:
            return
        for key, path in self.file_map.items():
            if key == "bgm":
                if path.exists():
                    self._bgm_path = path
                else:
                    print(f"[audio] 缺少 BGM: {path}")
                    self._bgm_path = None
                continue
            if not path.exists():
                print(f"[audio] 缺少文件，跳过 {key}: {path}")
                continue
            try:
                snd = pygame.mixer.Sound(str(path))
                self._sounds[key] = snd
            except pygame.error as exc:
                print(f"[audio] 加载失败 {key}: {exc}")
        self._apply_volumes()

    def set_master_volume(self, volume: float) -> None:
        """设置全局音量 0~1，并刷新已加载 Sound / BGM。"""
        self.master_volume = max(0.0, min(1.0, float(volume)))
        self._apply_volumes()

    def _apply_volumes(self) -> None:
        m = self.master_volume
        for key, snd in self._sounds.items():
            if key in ("idle_breath", "sleep_breath"):
                snd.set_volume(m * self.vol_ambient)
            elif key in ("run_paw", "run_pant"):
                snd.set_volume(m * self.vol_run)
            else:
                snd.set_volume(m * self.vol_oneshot)
        if self._ready:
            try:
                pygame.mixer.music.set_volume(m * self.vol_bgm)
            except pygame.error:
                pass

    def start_bgm(self) -> None:
        """循环播放欢快轻音乐（不占用 Sound 声道，避免与状态音效抢通道）。"""
        if not self.enabled or not self._ready or not self.bgm_enabled:
            return
        if self._bgm_path is None or not self._bgm_path.exists():
            return
        try:
            if self._bgm_playing:
                return
            pygame.mixer.music.load(str(self._bgm_path))
            pygame.mixer.music.set_volume(self.master_volume * self.vol_bgm)
            pygame.mixer.music.play(loops=-1)
            self._bgm_playing = True
        except pygame.error as exc:
            print(f"[audio] BGM 播放失败: {exc}")
            self._bgm_playing = False

    def stop_bgm(self) -> None:
        """停止背景音乐。"""
        if not self._ready:
            return
        try:
            pygame.mixer.music.stop()
        except pygame.error:
            pass
        self._bgm_playing = False

    def pause_bgm(self) -> None:
        if self._ready and self._bgm_playing:
            pygame.mixer.music.pause()

    def unpause_bgm(self) -> None:
        if self._ready and self._bgm_playing:
            pygame.mixer.music.unpause()

    def _get(self, key: str) -> pygame.mixer.Sound | None:
        return self._sounds.get(key)

    # ------------------------------------------------------------------
    # 基础播放控制
    # ------------------------------------------------------------------
    def play(self, key: str, *, loops: int = 0, channel: int | None = None) -> None:
        """
        播放指定键名音频。
        loops=0 播一次；loops=-1 无限循环。
        """
        if not self.enabled or not self._ready:
            return
        snd = self._get(key)
        if snd is None:
            return
        ch = pygame.mixer.Channel(channel) if channel is not None else pygame.mixer.find_channel(True)
        if ch is None:
            return
        ch.play(snd, loops=loops)

    def stop(self, key: str | None = None) -> None:
        """停止某个音效；key=None 时停止全部声道。"""
        if not self.enabled or not self._ready:
            return
        if key is None:
            pygame.mixer.stop()
            self._ambient_mode = None
            return
        snd = self._get(key)
        if snd is None:
            return
        # 停掉所有正在播该 Sound 的声道
        for i in range(pygame.mixer.get_num_channels()):
            ch = pygame.mixer.Channel(i)
            if ch.get_sound() is snd:
                ch.stop()

    def pause(self) -> None:
        """暂停全部混音。"""
        if self._ready:
            pygame.mixer.pause()

    def unpause(self) -> None:
        """恢复全部混音。"""
        if self._ready:
            pygame.mixer.unpause()

    def stop_action_audio(self) -> None:
        """
        切换动作时调用：终止上一动作相关音频
        （环境循环 + 跑动附带 + 单次层，避免叠加）。
        """
        if not self._ready:
            return
        pygame.mixer.Channel(CH_AMBIENT).stop()
        pygame.mixer.Channel(CH_RUN_SIDE).stop()
        pygame.mixer.Channel(CH_ONESHOT).stop()
        self._ambient_mode = None

    # ------------------------------------------------------------------
    # 事件：一次性音效
    # ------------------------------------------------------------------
    def _oneshot(self, key: str) -> None:
        """单次播放；会打断上一单次音效，不打断必要的环境循环由调用方决定。"""
        if not self.enabled or not self._ready:
            return
        snd = self._get(key)
        if snd is None:
            return
        ch = pygame.mixer.Channel(CH_ONESHOT)
        ch.play(snd, loops=0)

    def notify_jump_start(self) -> None:
        """跑跳起跳：立刻关闭跑动循环，播放一次起跳音。"""
        self._stop_run_layers()
        self._ambient_mode = None
        pygame.mixer.Channel(CH_AMBIENT).stop()
        self._oneshot("jump_start")

    def notify_land(self) -> None:
        """落地：播放一次啪嗒脚步。"""
        self._oneshot("jump_land")

    def notify_scratch(self) -> None:
        """挠头（happy）：终止上一动作循环，播放毛发摩擦。"""
        self.stop_action_audio()
        self._oneshot("scratch_fur")

    def notify_wake(self) -> None:
        """唤醒起身：终止睡觉循环，播放伸懒腰细碎声。"""
        self.stop_action_audio()
        self._oneshot("wake_stretch")

    def notify_click(self) -> None:
        """鼠标点击小狗：随机播放真实小狗短叫（单次）。"""
        import random

        keys = [
            k
            for k in self._sounds
            if k.startswith("bark_") and k != "bark_excited"
        ]
        if not keys:
            return
        self._oneshot(random.choice(keys))

    def notify_excited(self) -> None:
        """兴奋连叫（跳跃/开心等可选用）。"""
        if "bark_excited" in self._sounds:
            self._oneshot("bark_excited")
        else:
            self.notify_click()

    # ------------------------------------------------------------------
    # 环境循环切换
    # ------------------------------------------------------------------
    def _stop_run_layers(self) -> None:
        pygame.mixer.Channel(CH_AMBIENT).stop()
        pygame.mixer.Channel(CH_RUN_SIDE).stop()
        if self._ambient_mode == "run":
            self._ambient_mode = None

    def _play_loop_on(self, channel: int, key: str) -> None:
        snd = self._get(key)
        if snd is None:
            return
        ch = pygame.mixer.Channel(channel)
        # 已在播同一 Sound 则不打断，避免循环咔哒
        if ch.get_busy() and ch.get_sound() is snd:
            return
        ch.play(snd, loops=-1)

    def _ensure_idle(self) -> None:
        if self._ambient_mode == "idle":
            return
        pygame.mixer.Channel(CH_RUN_SIDE).stop()
        self._play_loop_on(CH_AMBIENT, "idle_breath")
        self._ambient_mode = "idle"

    def _ensure_sleep(self) -> None:
        if self._ambient_mode == "sleep":
            return
        pygame.mixer.Channel(CH_RUN_SIDE).stop()
        self._play_loop_on(CH_AMBIENT, "sleep_breath")
        self._ambient_mode = "sleep"

    def _ensure_run(self) -> None:
        """平地跑：爪踏 + 轻微喘气（双循环）。"""
        if self._ambient_mode != "run":
            self._play_loop_on(CH_AMBIENT, "run_paw")
            self._play_loop_on(CH_RUN_SIDE, "run_pant")
            self._ambient_mode = "run"
        else:
            # 确保两层都在
            self._play_loop_on(CH_AMBIENT, "run_paw")
            self._play_loop_on(CH_RUN_SIDE, "run_pant")

    # ------------------------------------------------------------------
    # 与动画状态机对接（每帧调用）
    # ------------------------------------------------------------------
    def sync(
        self,
        *,
        action: str,
        y: float,
        ground_y: float,
        airborne: bool,
    ) -> None:
        """
        每帧对接动画状态机：落地检测 + 循环层切换。

        一次性事件（起跳 / 挠头 / 唤醒 / 点击）由 PetApp.set_action /
        notify_* 显式触发，避免与 sync 重复播放。
        """
        if not self.enabled or not self._ready:
            self._was_airborne = airborne
            self._last_action = action
            return

        # 落地：腾空 -> 着地，播一次啪嗒
        if self._was_airborne and not airborne:
            self.notify_land()

        on_ground = (not airborne) and abs(float(y) - float(ground_y)) < 0.75

        if airborne:
            # 腾空立刻关闭跑动音效
            self._stop_run_layers()
            self._ambient_mode = None
        elif action == "walk" and on_ground:
            self._ensure_run()
        elif action == "sleep":
            self._ensure_sleep()
        elif action in ("idle", "stand"):
            self._ensure_idle()
        elif action == "happy":
            # 挠头单次由 notify_scratch 负责；此处不启新循环
            pygame.mixer.Channel(CH_RUN_SIDE).stop()
            if self._ambient_mode == "run":
                pygame.mixer.Channel(CH_AMBIENT).stop()
                self._ambient_mode = None
        else:
            if not airborne:
                self._ensure_idle()

        self._was_airborne = airborne
        self._last_action = action

    def shutdown(self) -> None:
        """退出前停止全部音频。"""
        self.stop_bgm()
        if self._ready:
            pygame.mixer.stop()
        self._ambient_mode = None
