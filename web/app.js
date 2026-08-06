(() => {
  const $ = (s) => document.querySelector(s);
  const petEl = $("#pet");
  const petGhost = $("#pet-ghost");
  const petCtx = petEl && petEl.getContext ? petEl.getContext("2d", { alpha: true }) : null;
  let drawnSrc = "";
  let canvasCssW = 0;
  let canvasCssH = 0;
  const stage = $("#stage");
  const bubble = $("#bubble");
  const ballEl = $("#ball");
  const treatEl = $("#treat");
  const rpsEl = $("#rps");
  const needChip = $("#need-chip");
  const titleEl = $("#title");
  const SAVE_KEY = "xiaoqi-pet-v1";

  const SV = (window.__SPRITE_V || "48");
  const AUDIO_V = "48";
  const SOUND_KEY = "xiaoqi-sound-on";

  /** 背景音乐 + 用户提供的小狗叫声（maltese / small_dog） */
  const SFX = {
    bgm: `audio/bgm_soft.wav?v=${AUDIO_V}`,
    bark: [
      `audio/bark_1.mp3?v=${AUDIO_V}`,
      `audio/bark_2.mp3?v=${AUDIO_V}`,
    ],
    excited: `audio/bark_excited.mp3?v=${AUDIO_V}`,
    sleep: `audio/sleep_sigh.wav?v=${AUDIO_V}`,
  };

  const sound = {
    on: localStorage.getItem(SOUND_KEY) !== "0",
    unlocked: false,
    bgm: null,
    lastBarkAt: 0,
    ensureBgm() {
      if (this.bgm) return this.bgm;
      const a = new Audio(SFX.bgm);
      a.loop = true;
      a.preload = "auto";
      a.volume = 0.26;
      this.bgm = a;
      return a;
    },
    unlock() {
      if (this.unlocked) return;
      this.unlocked = true;
      this.ensureBgm();
      // 静音短播解锁浏览器限制
      try {
        const a = new Audio(SFX.bark[0]);
        a.volume = 0.001;
        a.play().then(() => {
          a.pause();
          if (this.on) this.startBgm();
        }).catch(() => {});
      } catch (_) {}
    },
    startBgm() {
      if (!this.on) return;
      const a = this.ensureBgm();
      a.volume = 0.26;
      a.play().catch(() => {});
    },
    stopBgm() {
      if (!this.bgm) return;
      this.bgm.pause();
    },
    setOn(on) {
      this.on = !!on;
      localStorage.setItem(SOUND_KEY, this.on ? "1" : "0");
      if (this.on) {
        this.unlock();
        this.startBgm();
      } else {
        this.stopBgm();
      }
      syncSoundBtn();
    },
    playUrl(url, vol = 0.55) {
      if (!this.on) return;
      this.unlock();
      try {
        const a = new Audio(url);
        a.volume = vol;
        a.play().catch(() => {});
      } catch (_) {}
    },
    bark(force) {
      const now = performance.now();
      if (!force && now - this.lastBarkAt < 280) return;
      this.lastBarkAt = now;
      this.playUrl(SFX.bark[(Math.random() * SFX.bark.length) | 0], 0.5);
    },
    excited() {
      this.lastBarkAt = performance.now();
      this.playUrl(SFX.excited, 0.58);
    },
    sleep() {
      this.playUrl(SFX.sleep, 0.35);
    },
  };

  function syncSoundBtn() {
    const btn = $("#btn-sound");
    if (!btn) return;
    btn.textContent = sound.on ? "🔊" : "🔇";
    btn.setAttribute("aria-pressed", String(sound.on));
    btn.title = sound.on ? "关闭声音" : "打开声音";
  }
  const PHYSICS = {
    home_x: 0.55,
    home_y: 0.7,
    /** 活动区（归一化舞台坐标；y 越小越靠墙/沙发） */
    play: {
      x_min: 0.08,
      x_max: 0.92,
      y_min: 0.54, // 沙发前缘，不可越过
      y_max: 0.84, // 底部 dock 上方
    },
    /** 背景狗窝入口（红垫子/帐篷口附近） */
    doghouse: { x: 0.5, y: 0.76 },
    walk_bob_amp: 0, // 跑步关闭颠簸，避免每帧改位置发卡
    walk_bob_hz: 7,
    jump_height: 0.12,
    jump_duration: 0.48,
    fade_min: 0.12,
    fade_max: 0.18,
    airborne_actions: ["jump"],
  };
  // 兼容旧字段名
  PHYSICS.ground_y = PHYSICS.home_y;
  /** 动画节奏（秒/帧） */
  const ANIM_TIMING = {
    idle: 0.34,
    walk: 0.08,
    sleep: 0.2,
    happy: 0.1,
    jump: 0.07,
  };
  const rawFrames = {
    idle: [0, 1, 2, 3, 4, 5, 6, 7].map((i) => `sprites/idle_${i}.png?v=${SV}`),
    walk: [0, 1, 2, 3, 4, 5].map((i) => `sprites/walk_${i}.png?v=${SV}`),
    happy: [0, 1, 2, 3].map((i) => `sprites/happy_${i}.png?v=${SV}`),
    jump: [0, 1, 2, 3, 4, 5, 6, 7].map((i) => `sprites/jump_${i}.png?v=${SV}`),
    sleep: [0, 1, 2, 3, 4, 5].map((i) => `sprites/sleep_${i}.png?v=${SV}`),
  };
  // 双脚站立待机姿势（姿势匹配锚点）
  const STAND = rawFrames.idle[0];
  // 不再首尾塞 STAND：过渡由 crossfade 负责，避免切换时连停多帧站姿
  const frames = {
    stand: [STAND],
    idle: rawFrames.idle,
    walk: rawFrames.walk,
    happy: rawFrames.happy,
    jump: rawFrames.jump,
    sleep: rawFrames.sleep,
  };

  const FADE_MIN = PHYSICS.fade_min;
  const FADE_MAX = PHYSICS.fade_max;
  function fadeDur() {
    return FADE_MIN + Math.random() * (FADE_MAX - FADE_MIN);
  }

  /** 预解码，避免切动作时 img.src 换图空白掉帧 */
  const imgCache = new Map();
  const imgReady = new Map();
  function preloadSrc(src) {
    if (imgReady.has(src)) return Promise.resolve(imgReady.get(src));
    if (imgCache.has(src)) return imgCache.get(src);
    const p = new Promise((resolve) => {
      const im = new Image();
      im.decoding = "async";
      im.onload = () => {
        const finish = () => {
          imgReady.set(src, im);
          resolve(im);
        };
        if (im.decode) im.decode().then(finish).catch(finish);
        else finish();
      };
      im.onerror = () => resolve(im);
      im.src = src;
    });
    imgCache.set(src, p);
    return p;
  }
  function preloadAll() {
    // 先待机/走路，其余动作空闲时再补，减轻开局解码卡顿
    const first = [...(rawFrames.idle || []), ...(rawFrames.walk || [])];
    const rest = Object.entries(rawFrames)
      .filter(([k]) => k !== "idle" && k !== "walk")
      .flatMap(([, list]) => list);
    Promise.all(first.map(preloadSrc)).then(() => {
      const idle = window.requestIdleCallback || ((fn) => setTimeout(fn, 180));
      idle(() => rest.forEach(preloadSrc));
    });
  }
  preloadAll();

  let ghostTimer = 0;

  /**
   * 动作导演：淡入淡出 + 待机-预备-主动作-减速-待机 + 姿势匹配（经站姿桥接）
   * phase: idle | to_stand | prep | main | settle | to_sleep | sleep | wake
   */
  const anim = {
    phase: "idle",
    clip: "idle",
    list: frames.idle,
    frame: 0,
    t: 0,
    clock: 0,
    frameDur: 0.16,
    fadeT: 0,
    fadeDur: 0.22,
    pending: null,
    oneshot: null,
    cssFx: null,
  };

  const NAME = "小七";
  const HAND = { rock: "✊", scissors: "✌️", paper: "✋" };
  const HAND_NAME = { rock: "石头", scissors: "剪刀", paper: "布" };

  const lines = {
    pet: [
      "汪！(≧▽≦)",
      "摸摸我～♡",
      "好开心！＼(^ω^)／",
      "蹭蹭～(*￣³￣)",
      "爱你哦 ♡♡",
      "再摸一下！(⁄ ⁄•⁄ω⁄•⁄ ⁄)",
      "嘿嘿 (≧∇≦)ﾉ",
      "小七在这儿！(^・ω・^)",
      "脸红红…(〃▽〃)",
    ],
    feed: ["好吃！(≧∇≦)", "还要！(๑´ڡ`๑)", "香喷喷～♡", "谢谢主人 (≧◡≦)", "嚼嚼…真香！"],
    treat: ["真香！✧", "好吃！(≧∇≦)", "还要～♡", "零食仙人！"],
    ball: ["球！球！(≧ω≦)", "我追！＼(^o^)／", "接到了！♡", "冲鸭！"],
    jump: ["蹦蹦！(^O^)/", "耶！＼(≧▽≦)／", "跳跳～♡", "弹弹弹～"],
    idle: ["发呆中…(・ω・)", "今天天气不错♡", "主人～", "想吃小饼干…", "哼哼～"],
    hunger: ["想吃零食…(´；ω；`)", "肚子咕咕叫", "喂我嘛～♡", "好饿…"],
    bored: ["陪我玩嘛 (≧ω≦)", "好无聊…", "扔球球！♡", "理理我～"],
    tired: ["好困…(。-ω-)", "哈欠～", "想睡觉…zzz", "眼皮好重"],
    wake: ["醒啦 (≧▽≦)", "哈欠～又见面了", "小七上线！♡"],
    rpsWin: ["你赢啦！小七认输～(>_<)", "好厉害！再来嘛♡", "被你看穿了…(汗)"],
    rpsLose: ["小七赢啦！嘿嘿 (≧▽≦)", "这局我厉害吧♡", "再试一次嘛～"],
    rpsDraw: ["平手！心有灵犀♡", "一样诶，再来 (≧ω≦)", "默契满分✧"],
  };

  const EMOTE = ["♡", "✧", "♪", "★", "✿", "(≧▽≦)", "✨", "💕", "🌸"];
  const TITLES = [
    [0, "新朋友"],
    [8, "小伙伴"],
    [20, "好朋友"],
    [40, "亲密搭档"],
    [70, "家人♡"],
    [120, "灵魂搭子"],
  ];

  const state = {
    x: PHYSICS.home_x,
    y: PHYSICS.home_y,
    foot_y: PHYSICS.home_y,
    facing: 1,
    hunger: 78,
    fun: 72,
    energy: 88,
    affection: 0,
    mode: "idle",
    frame: 0,
    animT: 0,
    bubbleT: 0,
    drag: null,
    ball: null,
    treat: null,
    fetchScore: 0,
    fetchGoal: 5,
    treatLeft: 0,
    treatCaught: 0,
    rpsScore: { you: 0, pet: 0, draw: 0 },
    rpsBusy: false,
    walkTarget: null,
    idleCd: 2.5,
    needCd: 6,
    saveCd: 0,
    sleeping: false,
    goingToDen: false,
    air_t: 0,
    air_dur: 0,
    air_h: 0,
    bob_t: 0,
    draw_y_off: 0,
  };

  function playBox() {
    return PHYSICS.play;
  }

  function clampPlay(x, y) {
    const p = playBox();
    return {
      x: clamp(x, p.x_min, p.x_max),
      y: clamp(y, p.y_min, p.y_max),
    };
  }

  function isAirborne() {
    return state.air_dur > 0 && state.air_t < state.air_dur;
  }

  function startJumpArc() {
    // 从当前落脚点起跳，落地仍回该点（可在活动区内任意位置跳）
    state.foot_y = clampPlay(state.x, state.y).y;
    state.air_t = 0;
    const framesN = Math.max(1, (frames.jump && frames.jump.length) || 8);
    state.air_dur = Math.max(PHYSICS.jump_duration, framesN * ANIM_TIMING.jump * 0.85);
    state.air_h = PHYSICS.jump_height;
    state.y = state.foot_y;
    state.draw_y_off = 0;
  }

  function endAirToGround() {
    state.air_t = 0;
    state.air_dur = 0;
    state.air_h = 0;
    state.y = state.foot_y;
    state.draw_y_off = 0;
    const c = clampPlay(state.x, state.y);
    state.x = c.x;
    state.y = c.y;
    state.foot_y = c.y;
  }

  /** 活动区校验：沙发前缘～地毯下沿；跳跃中只夹 X */
  function enforceGround() {
    const p = playBox();
    state.x = clamp(state.x, p.x_min, p.x_max);
    if (isAirborne()) {
      // 跳跃允许短暂高于沙发线（视觉升空），但不超过顶太多
      state.y = Math.min(state.y, p.y_max);
      return;
    }
    state.y = clamp(state.y, p.y_min, p.y_max);
    state.foot_y = state.y;
    if (Math.abs(state.draw_y_off) > PHYSICS.walk_bob_amp) {
      state.draw_y_off = Math.sign(state.draw_y_off) * PHYSICS.walk_bob_amp;
    }
  }

  function resetToHomePose() {
    endAirToGround();
    state.draw_y_off = 0;
    state.bob_t = 0;
  }

  // 轻微微颠：降采样，减少每帧改 top
  function updateGroundPhysics(dt, moving) {
    if (isAirborne()) {
      state.air_t += dt;
      const t = Math.min(1, state.air_t / Math.max(1e-6, state.air_dur));
      const lift = 4 * state.air_h * t * (1 - t);
      state.y = state.foot_y - lift;
      state.draw_y_off = 0;
      if (state.air_t >= state.air_dur) endAirToGround();
    } else if (moving) {
      state.bob_t += dt;
      const raw =
        -Math.abs(Math.sin(state.bob_t * PHYSICS.walk_bob_hz * Math.PI * 2)) *
        PHYSICS.walk_bob_amp;
      // 量化到更少档位，降低布局抖动
      state.draw_y_off = Math.round(raw * 400) / 400;
    } else {
      state.draw_y_off = 0;
      state.bob_t = 0;
    }
    enforceGround();
  }

  function clamp(v, a, b) {
    return Math.max(a, Math.min(b, v));
  }

  function pick(arr) {
    return arr[Math.floor(Math.random() * arr.length)];
  }

  function loadSave() {
    try {
      const raw = localStorage.getItem(SAVE_KEY);
      if (!raw) return;
      const data = JSON.parse(raw);
      ["hunger", "fun", "energy", "affection", "x", "y"].forEach((k) => {
        if (typeof data[k] === "number") state[k] = data[k];
      });
      const c = clampPlay(state.x, state.y);
      state.x = c.x;
      state.y = c.y;
      state.foot_y = c.y;
      if (data.rpsScore) state.rpsScore = { ...state.rpsScore, ...data.rpsScore };
      if (typeof data.facing === "number") state.facing = data.facing;
    } catch (_) {}
  }

  function saveNow() {
    const payload = {
      hunger: state.hunger,
      fun: state.fun,
      energy: state.energy,
      affection: state.affection,
      x: state.x,
      y: state.y,
      facing: state.facing,
      rpsScore: state.rpsScore,
      t: Date.now(),
    };
    try {
      localStorage.setItem(SAVE_KEY, JSON.stringify(payload));
    } catch (_) {}
  }

  function affectionTitle() {
    let title = TITLES[0][1];
    for (const [n, t] of TITLES) {
      if (state.affection >= n) title = t;
    }
    return title;
  }

  function updateHud() {
    const hunger = $("#m-hunger");
    const fun = $("#m-fun");
    const energy = $("#m-energy");
    const aff = $("#m-aff");
    if (!hunger || !fun || !energy || !aff) return;
    hunger.style.setProperty("--v", `${state.hunger}%`);
    fun.style.setProperty("--v", `${state.fun}%`);
    energy.style.setProperty("--v", `${state.energy}%`);
    aff.textContent = String(state.affection | 0);
    if (titleEl) titleEl.textContent = affectionTitle();
    hunger.parentElement.classList.toggle("low", state.hunger < 28);
    fun.parentElement.classList.toggle("low", state.fun < 28);
    energy.parentElement.classList.toggle("low", state.energy < 28);

    if (!needChip) return;
    let need = "";
    if (state.hunger < 28) need = "饿饿…想吃饭";
    else if (state.energy < 28) need = "困困…想休息";
    else if (state.fun < 28) need = "无聊…陪我玩";
    if (need) {
      needChip.textContent = need;
      needChip.classList.remove("hidden");
    } else {
      needChip.classList.add("hidden");
    }
  }

  function say(text, ms = 1800) {
    bubble.textContent = text;
    bubble.classList.remove("hidden");
    state.bubbleT = ms / 1000;
    placeBubble();
    spawnEmotes();
  }

  function spawnEmotes() {
    const count = 1 + Math.floor(Math.random() * 2);
    for (let i = 0; i < count; i++) {
      const el = document.createElement("span");
      el.className = "float-emote";
      el.textContent = EMOTE[(Math.random() * EMOTE.length) | 0];
      const ox = (Math.random() - 0.5) * 70;
      const oy = -20 - Math.random() * 30;
      el.style.left = `${state.x * stageSize.w + ox}px`;
      el.style.top = `${state.y * stageSize.h + oy}px`;
      el.style.setProperty("--drift", `${(Math.random() - 0.5) * 40}px`);
      el.style.setProperty("--rise", `${40 + Math.random() * 36}px`);
      stage.appendChild(el);
      setTimeout(() => el.remove(), 1000);
    }
  }

  function placeBubble() {
    if (bubble.classList.contains("hidden")) return;
    const x = state.x * stageSize.w;
    const y = state.y * stageSize.h - 70;
    const tf = `translate3d(${x}px, ${y}px, 0) translate(-50%, -120%)`;
    if (bubble.style.transform !== tf) bubble.style.transform = tf;
  }

  const stageSize = { w: 0, h: 0 };
  let lastPetTf = "";
  function refreshStageSize() {
    const rect = stage.getBoundingClientRect();
    stageSize.w = rect.width;
    stageSize.h = rect.height;
    syncPetCanvas();
  }

  function syncPetCanvas() {
    if (!petEl || !petCtx) return;
    const cssW = petEl.clientWidth || 140;
    const cssH = petEl.clientHeight || 140;
    if (cssW === canvasCssW && cssH === canvasCssH && petEl.width) return;
    canvasCssW = cssW;
    canvasCssH = cssH;
    // 手机限制 DPR，减小 canvas 像素量
    const dpr = Math.min(1.5, window.devicePixelRatio || 1);
    petEl.width = Math.max(1, Math.round(cssW * dpr));
    petEl.height = Math.max(1, Math.round(cssH * dpr));
    petCtx.setTransform(dpr, 0, 0, dpr, 0, 0);
    petCtx.imageSmoothingEnabled = true;
    if (drawnSrc) paintPet(drawnSrc, true);
  }

  function paintPet(src, force) {
    if (!petCtx || !src) return;
    const im = imgReady.get(src);
    if (!im || !im.complete || !im.naturalWidth) {
      preloadSrc(src).then(() => paintPet(src, true));
      return;
    }
    if (!force && drawnSrc === src && state._lastFace === state.facing) return;
    const w = canvasCssW || petEl.clientWidth || 140;
    const h = canvasCssH || petEl.clientHeight || 140;
    petCtx.clearRect(0, 0, w, h);
    if (state.facing < 0) {
      petCtx.save();
      petCtx.translate(w, 0);
      petCtx.scale(-1, 1);
      petCtx.drawImage(im, 0, 0, w, h);
      petCtx.restore();
    } else {
      petCtx.drawImage(im, 0, 0, w, h);
    }
    drawnSrc = src;
    state._lastFace = state.facing;
  }

  function placePet() {
    if (!stageSize.w) refreshStageSize();
    const drawY = isAirborne() ? state.y : state.y + state.draw_y_off;
    const x = state.x * stageSize.w;
    const y = drawY * stageSize.h;
    const tf = `translate3d(${x}px, ${y}px, 0) translate(-50%, -50%)`;
    if (tf !== lastPetTf) {
      lastPetTf = tf;
      petEl.style.transform = tf;
      if (petGhost) petGhost.style.transform = tf;
    }
    if (state._lastFace !== state.facing && drawnSrc) paintPet(drawnSrc, true);
    placeBubble();
  }

  function currentSrc() {
    return anim.list[anim.frame] || STAND;
  }

  function showSrc(src) {
    if (!src) return;
    paintPet(src, false);
  }

  function clearGhost() {
    if (ghostTimer) {
      window.clearTimeout(ghostTimer);
      ghostTimer = 0;
    }
    if (!petGhost) return;
    petGhost.classList.remove("show");
    petGhost.style.transition = "none";
    petGhost.style.opacity = "0";
    petEl.classList.remove("fading");
    petEl.style.transition = "none";
    petEl.style.opacity = "1";
  }

  /** 同步切帧 */
  function hardCut(toSrc) {
    clearGhost();
    paintPet(toSrc, true);
    petEl.style.transition = "none";
    petEl.style.opacity = "1";
  }

  /**
   * 淡入淡出（睡眠等少用）：ghost 用 img，主画面用 canvas
   */
  function startCrossfade(toSrc, dur) {
    const d = Math.min(PHYSICS.fade_max, Math.max(PHYSICS.fade_min, dur || fadeDur()));
    if (!petGhost) {
      showSrc(toSrc);
      return;
    }
    const from = drawnSrc || currentSrc() || STAND;
    if (from === toSrc) {
      showSrc(toSrc);
      return;
    }
    if (ghostTimer) {
      window.clearTimeout(ghostTimer);
      ghostTimer = 0;
    }

    petGhost.style.transition = "none";
    petEl.style.transition = "none";
    petGhost.src = from;
    petGhost.style.opacity = "1";
    petGhost.classList.add("show");
    placePet();

    const applyFade = () => {
      paintPet(toSrc, true);
      petEl.style.opacity = "0";
      requestAnimationFrame(() => {
        petGhost.style.transition = `opacity ${d}s linear`;
        petEl.style.transition = `opacity ${d}s linear`;
        petGhost.style.opacity = "0";
        petEl.style.opacity = "1";
      });
      anim.fadeT = d;
      anim.fadeDur = d;
      ghostTimer = window.setTimeout(() => {
        clearGhost();
        ghostTimer = 0;
      }, Math.ceil(d * 1000) + 40);
    };

    if (imgReady.has(toSrc)) applyFade();
    else preloadSrc(toSrc).then(applyFade);
  }

  function clearCssFx() {
    petEl.classList.remove("happy", "jump", "spin", "wiggle");
    anim.cssFx = null;
  }

  function enterIdleLoop() {
    anim.phase = "idle";
    anim.clip = "idle";
    anim.list = frames.idle;
    anim.frame = 0;
    anim.t = 0;
    anim.frameDur = ANIM_TIMING.idle;
    anim.oneshot = null;
    clearCssFx();
    endAirToGround();
    hardCut(frames.idle[0]);
  }

  /** 主动作一律硬切，避免点击淡入掉帧；不再强制 CSS reflow */
  function beginAction(name, cssFx) {
    const clip = frames[name] || frames.happy;
    anim.pending = null;
    anim.oneshot = { name, list: clip, cssFx: cssFx || null };
    anim.phase = "main";
    anim.t = 0;
    anim.frame = 0;
    anim.list = clip;
    anim.frameDur = ANIM_TIMING[name] || 0.1;
    clearCssFx();
    // 仅 spin 保留轻量 CSS；happy/wiggle 用序列帧，避免 transform 动画抢位置掉帧
    if (cssFx === "spin") {
      anim.cssFx = cssFx;
      petEl.classList.add(cssFx);
    }
    if (PHYSICS.airborne_actions.includes(name)) startJumpArc();
    else endAirToGround();
    hardCut(clip[0]);
  }

  function setAnim(name) {
    if (name === "wiggle" || name === "spin") {
      beginAction("happy", name);
      return;
    }
    if (name === "jump" || name === "happy") {
      beginAction(name, name);
      return;
    }
    if (name) beginAction(name, name);
  }

  function startSleep() {
    state.sleeping = true;
    state.goingToDen = true;
    state.mode = "idle";
    state.walkTarget = null;
    state.ball = null;
    state.treat = null;
    if (ballEl) ballEl.classList.add("hidden");
    if (treatEl) treatEl.classList.add("hidden");
    anim.pending = null;
    anim.oneshot = null;
    clearCssFx();
    // 先跑回狗窝，到了再趴下
    anim.phase = "to_den";
    anim.clip = "walk";
    anim.list = frames.walk;
    anim.frame = -1;
    anim.clock = 0;
    anim.t = 0;
    anim.frameDur = ANIM_TIMING.walk;
    showSrc(frames.walk[0]);
    petEl.classList.remove("sleeping");
    say("回狗窝睡觉…zzz", 2000);
  }

  function beginLieDown() {
    state.goingToDen = false;
    state.walkTarget = null;
    const den = PHYSICS.doghouse;
    const c = clampPlay(den.x, den.y);
    state.x = c.x;
    state.y = c.y;
    state.foot_y = c.y;
    anim.phase = "to_sleep";
    anim.t = 0;
    anim.frameDur = fadeDur();
    anim.clip = "sleep";
    startCrossfade(frames.sleep[0], anim.frameDur);
    petEl.classList.add("sleeping");
    sound.sleep();
    placePet();
  }

  function finishWake() {
    state.sleeping = false;
    state.goingToDen = false;
    petEl.classList.remove("sleeping");
    state.energy = clamp(state.energy + 18, 0, 100);
    // 醒来：在窝口站起来，再挪到窝前一点
    anim.phase = "wake";
    anim.t = 0;
    anim.frameDur = fadeDur();
    startCrossfade(STAND, anim.frameDur);
    const den = PHYSICS.doghouse;
    state.x = den.x;
    state.y = clamp(den.y + 0.04, playBox().y_min, playBox().y_max);
    state.foot_y = state.y;
    placePet();
  }

  function wakeIfNeeded() {
    if (!state.sleeping) return false;
    say(pick(lines.wake));
    finishWake();
    return true;
  }

  /** 往狗窝跑 */
  function updateGoToDen(dt) {
    if (!state.goingToDen || anim.phase !== "to_den") return;
    const den = PHYSICS.doghouse;
    const dx = den.x - state.x;
    const dy = den.y - state.y;
    const dist = Math.hypot(dx, dy) || 1;
    const sp = 0.42 * dt;
    state.x += (dx / dist) * Math.min(sp, dist);
    state.y += (dy / dist) * Math.min(sp, dist);
    state.facing = dx >= 0 ? 1 : -1;
    enforceGround();
    // 走路帧
    anim.clock = (anim.clock || 0) + dt;
    const fi = Math.floor(anim.clock / ANIM_TIMING.walk) % frames.walk.length;
    if (fi !== anim.frame) {
      anim.frame = fi;
      showSrc(frames.walk[fi]);
    }
    if (dist < 0.035) beginLieDown();
  }

  function updateAnim(dt) {
    // 回窝路上由 updateGoToDen 负责
    if (anim.phase === "to_den") return;

    anim.t += dt;
    if (anim.fadeT > 0) anim.fadeT = Math.max(0, anim.fadeT - dt);

    // 未拖动时不算跑步，避免鼠标点一下就 idle↔walk 切帧掉帧
    const walking =
      !!state.walkTarget ||
      state.mode === "ball" ||
      state.mode === "treat" ||
      (!!state.drag && state.drag.moved);

    // 兼容旧相位：若还在 to_stand/prep，立刻并入 main
    if (anim.phase === "to_stand" || anim.phase === "prep") {
      const shot = anim.oneshot;
      if (shot) {
        anim.phase = "main";
        anim.frame = 0;
        anim.list = shot.list;
        anim.t = 0;
        if (PHYSICS.airborne_actions.includes(shot.name)) startJumpArc();
        startCrossfade(shot.list[0], fadeDur());
      } else {
        enterIdleLoop();
      }
      return;
    }

    if (anim.phase === "main") {
      const list = anim.list;
      const n = list.length;
      const isJump = anim.oneshot && anim.oneshot.name === "jump";
      anim.frameDur = isJump
        ? ANIM_TIMING.jump
        : anim.frame / Math.max(1, n - 1) > 0.7
          ? 0.14
          : 0.1;
      if (anim.t >= anim.frameDur) {
        anim.t -= anim.frameDur;
        if (anim.t > anim.frameDur) anim.t = 0;
        anim.frame += 1;
        if (anim.frame >= n) {
          anim.phase = "settle";
          anim.t = 0;
          anim.frameDur = 0.06;
          anim.frame = n - 1;
          clearCssFx();
          endAirToGround();
          hardCut(STAND);
        } else {
          showSrc(list[anim.frame]);
        }
      }
      return;
    }

    if (anim.phase === "settle") {
      if (anim.t >= anim.frameDur) {
        resetToHomePose();
        placePet();
        enterIdleLoop();
      }
      return;
    }

    if (anim.phase === "to_sleep") {
      if (anim.t >= anim.frameDur) {
        anim.phase = "sleep";
        anim.clip = "sleep";
        anim.list = frames.sleep;
        anim.frame = 0;
        anim.t = 0;
        anim.frameDur = ANIM_TIMING.sleep;
        showSrc(anim.list[0]);
      }
      return;
    }

    if (anim.phase === "sleep") {
      // 趴下播一遍后停在最后一帧，不循环
      const last = anim.list.length - 1;
      if (anim.frame >= last) {
        showSrc(anim.list[last]);
        return;
      }
      if (anim.t >= anim.frameDur) {
        anim.t = 0;
        anim.frame += 1;
        showSrc(anim.list[Math.min(anim.frame, last)]);
      }
      return;
    }

    if (anim.phase === "wake") {
      if (anim.t >= anim.frameDur) {
        anim.phase = "settle";
        anim.t = 0;
        anim.frameDur = 0.1;
        showSrc(STAND);
      }
      return;
    }

    // idle / walk：用累计时钟取帧，避免加减误差造成一卡一卡
    if (anim.phase === "idle") {
      if (walking && anim.clip !== "walk" && !anim.oneshot) {
        anim.clip = "walk";
        anim.list = frames.walk;
        anim.clock = 0;
        anim.frame = -1;
      } else if (!walking && anim.clip === "walk") {
        anim.clip = "idle";
        anim.list = frames.idle;
        anim.clock = 0;
        anim.frame = -1;
      }
      const list = anim.list;
      const dur = anim.clip === "walk" ? ANIM_TIMING.walk : ANIM_TIMING.idle;
      anim.clock += dt;
      const fi = Math.floor(anim.clock / dur) % list.length;
      if (fi !== anim.frame) {
        anim.frame = fi;
        showSrc(list[fi]);
      }
    }
  }

  function busy() {
    return (
      state.drag ||
      state.mode === "ball" ||
      state.mode === "treat" ||
      state.rpsBusy ||
      isAirborne() ||
      (anim.phase !== "idle" &&
        anim.phase !== "sleep" &&
        anim.phase !== "to_sleep" &&
        anim.phase !== "to_den") ||
      !rpsEl.classList.contains("hidden")
    );
  }

  function onPet() {
    wakeIfNeeded();
    state.affection += 1;
    state.fun = clamp(state.fun + 6, 0, 100);
    setAnim(Math.random() < 0.4 ? "wiggle" : "happy");
    sound.bark(true);
    say(pick(lines.pet), 1400);
    updateHud();
    state.saveCd = Math.min(state.saveCd, 0.25);
  }

  function onFeed() {
    wakeIfNeeded();
    state.hunger = clamp(state.hunger + 28, 0, 100);
    state.affection += 2;
    setAnim("happy");
    sound.bark(true);
    say(pick(lines.feed));
    updateHud();
    saveNow();
  }

  function onJump() {
    wakeIfNeeded();
    state.fun = clamp(state.fun + 8, 0, 100);
    state.energy = clamp(state.energy - 3, 0, 100);
    setAnim("jump");
    sound.excited();
    say(pick(lines.jump));
    updateHud();
    saveNow();
  }

  function spawnBall() {
    wakeIfNeeded();
    state.mode = "ball";
    state.walkTarget = null;
    state.fetchScore = 0;
    const p = playBox();
    state.ball = {
      x: clamp(state.x + (Math.random() > 0.5 ? 0.28 : -0.28), p.x_min, p.x_max),
      y: p.y_min - 0.08,
      vx: (Math.random() - 0.5) * 0.25,
      vy: 0.08 + Math.random() * 0.06,
    };
    ballEl.classList.remove("hidden");
    placeBall();
    sound.bark(true);
    say(`来追球！目标 ${state.fetchGoal} 个`, 2000);
  }

  function placeBall() {
    if (!state.ball) return;
    if (!stageSize.w) refreshStageSize();
    const x = state.ball.x * stageSize.w;
    const y = state.ball.y * stageSize.h;
    const tf = `translate3d(${x}px, ${y}px, 0) translate(-50%, -50%)`;
    if (ballEl.style.transform !== tf) ballEl.style.transform = tf;
  }

  function tossBall() {
    const p = playBox();
    state.ball.x = p.x_min + 0.06 + Math.random() * (p.x_max - p.x_min - 0.12);
    state.ball.y = p.y_min - 0.1 - Math.random() * 0.06;
    state.ball.vx = (Math.random() - 0.5) * 0.35;
    state.ball.vy = 0.05 + Math.random() * 0.08;
    placeBall();
  }

  /** 追球/零食时起跳（不走淡入） */
  function tryFetchJump(targetY) {
    if (isAirborne()) return;
    if (anim.phase === "main" || anim.phase === "settle") return;
    const lift = Math.max(0.06, state.foot_y - targetY + 0.04);
    state.foot_y = clampPlay(state.x, state.y).y;
    state.air_t = 0;
    state.air_dur = PHYSICS.jump_duration;
    state.air_h = clamp(lift, 0.08, 0.2);
    state.draw_y_off = 0;
    anim.oneshot = { name: "jump", list: frames.jump, cssFx: null };
    anim.phase = "main";
    anim.t = 0;
    anim.frame = 0;
    anim.list = frames.jump;
    anim.frameDur = ANIM_TIMING.jump;
    hardCut(frames.jump[0]);
  }

  function startTreats() {
    wakeIfNeeded();
    state.mode = "treat";
    state.walkTarget = null;
    state.treatLeft = 5;
    state.treatCaught = 0;
    dropTreat();
    sound.bark(true);
    say("零食从天而降！");
  }

  function dropTreat() {
    const kinds = ["bone", "cookie", "apple"];
    const kind = pick(kinds);
    const p = playBox();
    state.treat = {
      x: clamp(state.x + (Math.random() - 0.5) * 0.45, p.x_min, p.x_max),
      y: Math.max(0.08, p.y_min - 0.35),
      vy: 0.12 + Math.random() * 0.08,
      kind,
    };
    treatEl.className = `treat ${kind}`;
    treatEl.classList.remove("hidden");
    placeTreat();
  }

  function placeTreat() {
    if (!state.treat) return;
    if (!stageSize.w) refreshStageSize();
    const x = state.treat.x * stageSize.w;
    const y = state.treat.y * stageSize.h;
    const tf = `translate3d(${x}px, ${y}px, 0) translate(-50%, -50%)`;
    if (treatEl.style.transform !== tf) treatEl.style.transform = tf;
  }

  function syncRpsScore() {
    $("#rps-you").textContent = String(state.rpsScore.you);
    $("#rps-pet").textContent = String(state.rpsScore.pet);
    $("#rps-draw").textContent = String(state.rpsScore.draw);
  }

  function resetRpsRoundUI() {
    const youHand = $("#rps-you-hand");
    const petHand = $("#rps-pet-hand");
    youHand.textContent = "❔";
    petHand.textContent = "❔";
    youHand.className = "rps-hand";
    petHand.className = "rps-hand";
    $("#rps-status").textContent = "选一个出拳吧";
    $("#rps-choices").classList.remove("hidden");
    $("#rps-actions").classList.add("hidden");
    document.querySelectorAll(".rps-choice").forEach((b) => {
      b.disabled = false;
    });
    state.rpsBusy = false;
  }

  function openRps() {
    wakeIfNeeded();
    rpsEl.classList.remove("hidden");
    resetRpsRoundUI();
    syncRpsScore();
    say(`${NAME}准备好啦，来猜拳！`);
  }

  function closeRps() {
    rpsEl.classList.add("hidden");
    state.rpsBusy = false;
    saveNow();
  }

  function wait(ms) {
    return new Promise((r) => setTimeout(r, ms));
  }

  async function playRps(player) {
    if (state.rpsBusy) return;
    state.rpsBusy = true;
    document.querySelectorAll(".rps-choice").forEach((b) => {
      b.disabled = true;
    });

    const youHand = $("#rps-you-hand");
    const petHand = $("#rps-pet-hand");
    const status = $("#rps-status");
    const opts = ["rock", "scissors", "paper"];
    const pet = pick(opts);
    const beats = { rock: "scissors", scissors: "paper", paper: "rock" };

    youHand.textContent = HAND[player];
    petHand.textContent = "❔";
    youHand.className = "rps-hand";
    petHand.className = "rps-hand shake";
    status.textContent = "石头…";
    await wait(380);
    status.textContent = "剪刀…";
    await wait(380);
    status.textContent = "布！";
    await wait(280);

    petHand.classList.remove("shake");
    petHand.textContent = HAND[pet];

    let msg;
    if (player === pet) {
      state.rpsScore.draw += 1;
      state.fun = clamp(state.fun + 4, 0, 100);
      setAnim("wiggle");
      msg = pick(lines.rpsDraw);
      youHand.classList.add("win");
      petHand.classList.add("win");
    } else if (beats[player] === pet) {
      state.rpsScore.you += 1;
      state.affection += 2;
      state.fun = clamp(state.fun + 12, 0, 100);
      setAnim("spin");
      sound.excited();
      msg = pick(lines.rpsWin);
      youHand.classList.add("win");
      petHand.classList.add("lose");
    } else {
      state.rpsScore.pet += 1;
      state.fun = clamp(state.fun + 6, 0, 100);
      setAnim("wiggle");
      sound.bark(true);
      msg = pick(lines.rpsLose);
      youHand.classList.add("lose");
      petHand.classList.add("win");
    }

    syncRpsScore();
    status.textContent = `你出${HAND_NAME[player]}，${NAME}出${HAND_NAME[pet]} · ${msg}`;
    say(msg, 2200);
    $("#rps-choices").classList.add("hidden");
    $("#rps-actions").classList.remove("hidden");
    state.rpsBusy = false;
    updateHud();
    saveNow();
  }

  function pickWalkTarget() {
    // 沙发前～地毯下沿：自由闲逛
    const p = playBox();
    state.walkTarget = {
      x: p.x_min + 0.05 + Math.random() * (p.x_max - p.x_min - 0.1),
      y: p.y_min + 0.04 + Math.random() * (p.y_max - p.y_min - 0.08),
    };
  }

  function autonomy(dt) {
    if (busy()) return;

    if (state.energy < 18 && !state.sleeping) {
      startSleep();
      say(pick(lines.tired), 2200);
      return;
    }

    if (state.sleeping) {
      state.energy = clamp(state.energy + 6 * dt, 0, 100);
      if (state.energy > 55) {
        say(pick(lines.wake));
        finishWake();
      }
      return;
    }

    state.idleCd -= dt;
    state.needCd -= dt;

    if (state.needCd <= 0) {
      state.needCd = 10 + Math.random() * 8;
      if (state.hunger < 30) say(pick(lines.hunger), 2000);
      else if (state.fun < 30) say(pick(lines.bored), 2000);
      else if (state.energy < 35) say(pick(lines.tired), 2000);
      else if (Math.random() < 0.45) say(pick(lines.idle), 1600);
    }

    if (state.idleCd <= 0) {
      state.idleCd = 3.5 + Math.random() * 4;
      const roll = Math.random();
      if (roll < 0.55) pickWalkTarget();
      else if (roll < 0.75) {
        setAnim("wiggle");
        if (Math.random() < 0.5) say(pick(lines.idle), 1400);
      } else if (roll < 0.9) {
        setAnim("jump");
      } else {
        const home = clampPlay(PHYSICS.home_x, PHYSICS.home_y);
        state.x = clamp(state.x + (home.x - state.x) * 0.35, playBox().x_min, playBox().x_max);
        state.y = clamp(state.y + (home.y - state.y) * 0.35, playBox().y_min, playBox().y_max);
        state.foot_y = state.y;
        enforceGround();
        placePet();
        say("主人～过来嘛♡", 1600);
      }
    }

    if (state.walkTarget) {
      if (!isAirborne()) {
        const dx = state.walkTarget.x - state.x;
        const dy = state.walkTarget.y - state.y;
        const dist = Math.hypot(dx, dy) || 1;
        const sp = 0.32 * dt;
        state.x += (dx / dist) * Math.min(sp, dist);
        state.y += (dy / dist) * Math.min(sp, dist);
        state.facing = dx >= 0 ? 1 : -1;
        enforceGround();
        if (dist < 0.03) state.walkTarget = null;
      }
    }
  }

  function showMood() {
    const pressed = $("#btn-mood").getAttribute("aria-pressed") === "true";
    $("#btn-mood").setAttribute("aria-pressed", String(!pressed));
    updateHud();
    say(
      `饱 ${state.hunger | 0} · 玩 ${state.fun | 0} · 精神 ${state.energy | 0} · ${affectionTitle()}（♡${state.affection}）`,
      2600
    );
  }

  // Touch drag pet
  petEl.addEventListener("pointerdown", (e) => {
    e.preventDefault();
    petEl.setPointerCapture(e.pointerId);
    const rect = stage.getBoundingClientRect();
    state.drag = {
      ox: e.clientX - state.x * rect.width,
      oy: e.clientY - state.y * rect.height,
      t: performance.now(),
      moved: false,
    };
    state.walkTarget = null;
    wakeIfNeeded();
  });

  petEl.addEventListener("pointermove", (e) => {
    if (!state.drag) return;
    const rect = stage.getBoundingClientRect();
    const nx = (e.clientX - state.drag.ox) / rect.width;
    const ny = (e.clientY - state.drag.oy) / rect.height;
    if (Math.hypot(nx - state.x, ny - state.y) > 0.01) state.drag.moved = true;
    if (nx > state.x + 0.01) state.facing = 1;
    if (nx < state.x - 0.01) state.facing = -1;
    const c = clampPlay(nx, ny);
    state.x = c.x;
    state.y = c.y;
    state.foot_y = c.y;
    enforceGround();
    placePet();
  });

  petEl.addEventListener("pointerup", () => {
    if (!state.drag) return;
    const held = performance.now() - state.drag.t;
    const moved = state.drag.moved;
    state.drag = null;
    const c = clampPlay(state.x, state.y);
    state.x = c.x;
    state.y = c.y;
    state.foot_y = c.y;
    enforceGround();
    placePet();
    if (!moved && held < 450) onPet();
    else if (!moved && held >= 450) {
      setAnim("wiggle");
      say("蹭蹭～(*´∀`*)");
      state.fun = clamp(state.fun + 8, 0, 100);
      state.affection += 1;
      updateHud();
      saveNow();
    } else {
      saveNow();
    }
  });

  document.querySelectorAll(".dock [data-act]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const act = btn.dataset.act;
      if (act === "pet") onPet();
      else if (act === "feed") onFeed();
      else if (act === "jump") onJump();
      else if (act === "ball") spawnBall();
      else if (act === "treat") startTreats();
      else if (act === "rps") openRps();
    });
  });

  $("#btn-mood").addEventListener("click", showMood);
  const btnSound = $("#btn-sound");
  if (btnSound) {
    syncSoundBtn();
    btnSound.addEventListener("click", () => {
      sound.unlock();
      sound.setOn(!sound.on);
    });
  }
  // 首次点击/触摸解锁音频（浏览器策略）
  const unlockOnce = () => {
    sound.unlock();
    if (sound.on) sound.startBgm();
    window.removeEventListener("pointerdown", unlockOnce);
    window.removeEventListener("keydown", unlockOnce);
  };
  window.addEventListener("pointerdown", unlockOnce, { once: true });
  window.addEventListener("keydown", unlockOnce, { once: true });

  const rpsClose = $("#rps-close");
  const rpsAgain = $("#rps-again");
  if (rpsClose) rpsClose.addEventListener("click", closeRps);
  if (rpsAgain) rpsAgain.addEventListener("click", resetRpsRoundUI);
  document.querySelectorAll("[data-rps]").forEach((btn) => {
    btn.addEventListener("click", () => playRps(btn.dataset.rps));
  });

  let last = performance.now();
  let rafId = 0;
  let pageVisible = !document.hidden;
  function tick(now) {
    rafId = 0;
    if (!pageVisible) return;
    const dt = Math.min(0.05, (now - last) / 1000);
    last = now;

    state.animT += dt;
    if (!state.sleeping) {
      state.hunger = clamp(state.hunger - 0.32 * dt, 0, 100);
      state.fun = clamp(state.fun - 0.42 * dt, 0, 100);
      state.energy = clamp(state.energy - 0.22 * dt, 0, 100);
    }

    state.saveCd -= dt;
    if (state.saveCd <= 0) {
      state.saveCd = 8;
      saveNow();
      updateHud();
    }

    if (state.bubbleT > 0) {
      state.bubbleT -= dt;
      if (state.bubbleT <= 0) bubble.classList.add("hidden");
    }

    updateAnim(dt);
    updateGoToDen(dt);

    const moving =
      !!state.walkTarget ||
      state.mode === "ball" ||
      state.mode === "treat" ||
      state.goingToDen ||
      (!!state.drag && state.drag.moved);
    updateGroundPhysics(dt, moving && !isAirborne());

    autonomy(dt);

    if (state.mode === "ball" && state.ball) {
      const b = state.ball;
      const p = playBox();
      // 球重力 + 落到活动区地面（可贴着当前地毯深度）
      b.vy += 0.55 * dt;
      b.y += b.vy * dt;
      b.x += (b.vx || 0) * dt;
      b.x = clamp(b.x, p.x_min, p.x_max);
      if (b.x <= p.x_min || b.x >= p.x_max) b.vx *= -0.6;
      const floor = clamp(state.foot_y + 0.02, p.y_min + 0.02, p.y_max);
      if (b.y >= floor) {
        b.y = floor;
        if (Math.abs(b.vy) > 0.08) {
          b.vy *= -0.4;
          b.vx *= 0.85;
        } else {
          b.vy = 0;
          b.vx *= 0.92;
        }
      }

      const dx = b.x - state.x;
      const petY = isAirborne() ? state.y : state.y;
      const dy = b.y - petY;
      const dist = Math.hypot(dx, dy) || 1;
      const sp = 0.9 * dt;
      state.facing = dx >= 0 ? 1 : -1;
      if (!isAirborne()) {
        // 活动区内自由追（含前后）
        state.x += (dx / dist) * Math.min(sp, dist);
        if (b.vy === 0 || b.y >= floor - 0.01) {
          state.y += (dy / dist) * Math.min(sp, dist);
        } else {
          state.x += Math.sign(dx) * Math.min(sp * 0.3, Math.abs(dx));
          if (Math.abs(dx) < 0.14 && b.y < state.y - 0.04) tryFetchJump(b.y);
        }
        enforceGround();
      } else {
        state.x += Math.sign(dx) * Math.min(sp, Math.abs(dx));
        state.x = clamp(state.x, p.x_min, p.x_max);
      }
      placeBall();

      if (dist < 0.12) {
        state.fetchScore += 1;
        state.affection += 1;
        state.fun = clamp(state.fun + 8, 0, 100);
        endAirToGround();
        if (state.fetchScore >= state.fetchGoal) {
          state.mode = "idle";
          state.ball = null;
          ballEl.classList.add("hidden");
          setAnim("spin");
          sound.excited();
          say(`真棒！${state.fetchGoal} 个全接到！`, 2200);
          updateHud();
          saveNow();
        } else {
          sound.bark(true);
          say(`${state.fetchScore}/${state.fetchGoal}！`, 1000);
          tossBall();
        }
      }
    }

    if (state.mode === "treat" && state.treat) {
      const t = state.treat;
      const p = playBox();
      t.vy += 0.45 * dt;
      t.y += t.vy * dt;
      const floor = clamp(state.foot_y, p.y_min, p.y_max);
      if (t.y >= floor) {
        t.y = floor;
        t.vy = 0;
      }

      const dx = t.x - state.x;
      const petY = state.y;
      const dy = t.y - petY;
      const dist = Math.hypot(dx, dy) || 1;
      const sp = 0.95 * dt;
      state.facing = dx >= 0 ? 1 : -1;
      if (!isAirborne()) {
        state.x += (dx / dist) * Math.min(sp, dist);
        if (t.vy === 0) {
          state.y += (dy / dist) * Math.min(sp, dist);
        } else if (Math.abs(dx) < 0.16 && t.y < state.y - 0.06) {
          tryFetchJump(t.y);
        }
        enforceGround();
      } else {
        state.x += Math.sign(dx) * Math.min(sp, Math.abs(dx));
        state.x = clamp(state.x, p.x_min, p.x_max);
      }
      placeTreat();

      const nearX = Math.abs(dx) < 0.15;
      const reachable = dy > -0.2 && dy < 0.12;
      const onFloorBite = nearX && t.vy === 0 && dist < 0.14;
      if ((nearX && reachable) || onFloorBite || dist < 0.11) {
        state.treatCaught += 1;
        state.hunger = clamp(state.hunger + 12, 0, 100);
        state.affection += 1;
        say(pick(lines.treat), 900);
        sound.bark(true);
        endAirToGround();
        setAnim("happy");
        state.treatLeft -= 1;
        state.treat = null;
        treatEl.classList.add("hidden");
        if (state.treatLeft > 0) setTimeout(dropTreat, 450);
        else {
          state.mode = "idle";
          say(`吃到 ${state.treatCaught} 个！好饱～`, 2000);
          updateHud();
          saveNow();
        }
      }
    }

    enforceGround();
    placePet();
    rafId = requestAnimationFrame(tick);
  }

  function startLoop() {
    if (rafId) return;
    last = performance.now();
    rafId = requestAnimationFrame(tick);
  }

  loadSave();
  refreshStageSize();
  showSrc(STAND);
  if (petGhost) petGhost.src = STAND;
  anim.phase = "idle";
  anim.clip = "idle";
  anim.list = frames.idle;
  anim.frame = 0;
  placePet();
  updateHud();
  const hour = new Date().getHours();
  const hello =
    hour < 6
      ? `夜深了，我是${NAME}～轻声陪你`
      : hour < 11
        ? `早上好，我是${NAME}♡`
        : hour < 18
          ? `我是${NAME}～点我摸摸，下面可以玩`
          : `晚上好，我是${NAME}～`;
  say(hello, 2400);

  window.addEventListener("resize", () => {
    refreshStageSize();
    placePet();
    placeBall();
    placeTreat();
  });
  document.addEventListener("visibilitychange", () => {
    pageVisible = !document.hidden;
    if (document.hidden) {
      saveNow();
      if (sound.bgm) sound.bgm.pause();
      if (rafId) {
        cancelAnimationFrame(rafId);
        rafId = 0;
      }
    } else {
      if (sound.on && sound.unlocked) sound.startBgm();
      startLoop();
    }
  });
  startLoop();

  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("sw.js?v=48", { updateViaCache: "none" })
      .then((reg) => reg.update())
      .catch(() => {});
  }
})();
