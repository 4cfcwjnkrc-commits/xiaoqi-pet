(() => {
  const $ = (s) => document.querySelector(s);
  const petEl = $("#pet");
  const stage = $("#stage");
  const bubble = $("#bubble");
  const ballEl = $("#ball");
  const treatEl = $("#treat");
  const rpsEl = $("#rps");
  const meters = $("#meters");

  const frames = {
    idle: ["sprites/idle_0.png", "sprites/idle_1.png", "sprites/idle_2.png", "sprites/idle_3.png"],
    walk: ["sprites/walk_0.png", "sprites/walk_1.png", "sprites/walk_2.png", "sprites/walk_3.png"],
    happy: ["sprites/happy_0.png"],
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
    rpsWin: ["你赢啦！小七认输～(>_<)", "好厉害！再来嘛♡", "被你看穿了…(汗)"],
    rpsLose: ["小七赢啦！嘿嘿 (≧▽≦)", "这局我厉害吧♡", "再试一次嘛～"],
    rpsDraw: ["平手！心有灵犀♡", "一样诶，再来 (≧ω≦)", "默契满分✧"],
  };

  const EMOTE = ["♡", "✧", "♪", "★", "✿", "(≧▽≦)", "ʕ•ᴥ•ʔ", "✨", "💕", "🌸"];

  const state = {
    x: 0.5,
    y: 0.62,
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
    rpsScore: { you: 0, pet: 0, draw: 0 },
    rpsBusy: false,
  };

  function clamp(v, a, b) {
    return Math.max(a, Math.min(b, v));
  }

  function say(text, ms = 1800) {
    bubble.textContent = text;
    bubble.classList.remove("hidden");
    state.bubbleT = ms / 1000;
    placeBubble();
    spawnEmotes();
  }

  function spawnEmotes() {
    const rect = stage.getBoundingClientRect();
    const count = 2 + Math.floor(Math.random() * 2);
    for (let i = 0; i < count; i++) {
      const el = document.createElement("span");
      el.className = "float-emote";
      el.textContent = EMOTE[(Math.random() * EMOTE.length) | 0];
      const ox = (Math.random() - 0.5) * 70;
      const oy = -20 - Math.random() * 30;
      el.style.left = `${state.x * rect.width + ox}px`;
      el.style.top = `${state.y * rect.height + oy}px`;
      el.style.setProperty("--drift", `${(Math.random() - 0.5) * 40}px`);
      el.style.setProperty("--rise", `${40 + Math.random() * 36}px`);
      stage.appendChild(el);
      setTimeout(() => el.remove(), 1200);
    }
  }

  function placeBubble() {
    const rect = stage.getBoundingClientRect();
    bubble.style.left = `${state.x * rect.width}px`;
    bubble.style.top = `${state.y * rect.height - 70}px`;
  }

  function placePet() {
    const rect = stage.getBoundingClientRect();
    petEl.style.left = `${state.x * rect.width}px`;
    petEl.style.top = `${state.y * rect.height}px`;
    petEl.style.setProperty("--face", String(state.facing));
    petEl.classList.toggle("flip", state.facing < 0);
    placeBubble();
  }

  function setAnim(name) {
    petEl.classList.remove("happy", "jump", "spin", "wiggle");
    if (name) {
      // reflow to restart animation
      void petEl.offsetWidth;
      petEl.classList.add(name);
    }
  }

  function pick(arr) {
    return arr[Math.floor(Math.random() * arr.length)];
  }

  function updateMeters() {
    $("#m-hunger").style.setProperty("--v", `${state.hunger}%`);
    $("#m-fun").style.setProperty("--v", `${state.fun}%`);
    $("#m-energy").style.setProperty("--v", `${state.energy}%`);
  }

  function showMood() {
    meters.classList.toggle("show");
    updateMeters();
    say(`饱 ${state.hunger | 0} · 玩 ${state.fun | 0} · 精神 ${state.energy | 0}（亲密度 ${state.affection}）`, 2400);
  }

  function onPet() {
    state.affection += 1;
    state.fun = clamp(state.fun + 6, 0, 100);
    setAnim(Math.random() < 0.4 ? "wiggle" : "happy");
    say(pick(lines.pet));
  }

  function onFeed() {
    state.hunger = clamp(state.hunger + 28, 0, 100);
    state.affection += 2;
    setAnim("happy");
    say(pick(lines.feed));
  }

  function onJump() {
    state.fun = clamp(state.fun + 8, 0, 100);
    setAnim("jump");
    say(pick(lines.jump));
  }

  function spawnBall() {
    state.mode = "ball";
    state.fetchScore = 0;
    state.ball = {
      x: clamp(state.x + (Math.random() > 0.5 ? 0.22 : -0.22), 0.12, 0.88),
      y: clamp(state.y - 0.18, 0.15, 0.75),
    };
    ballEl.classList.remove("hidden");
    placeBall();
    say(`来追球！目标 ${state.fetchGoal} 个`, 2000);
  }

  function placeBall() {
    if (!state.ball) return;
    const rect = stage.getBoundingClientRect();
    ballEl.style.left = `${state.ball.x * rect.width}px`;
    ballEl.style.top = `${state.ball.y * rect.height}px`;
  }

  function tossBall() {
    state.ball.x = clamp(Math.random() * 0.8 + 0.1, 0.1, 0.9);
    state.ball.y = clamp(Math.random() * 0.55 + 0.15, 0.12, 0.78);
    placeBall();
  }

  function startTreats() {
    state.mode = "treat";
    state.treatLeft = 5;
    state.treatCaught = 0;
    dropTreat();
    say("零食从天而降！");
  }

  function dropTreat() {
    const kinds = ["bone", "cookie", "apple"];
    const kind = pick(kinds);
    state.treat = {
      x: clamp(state.x + (Math.random() - 0.5) * 0.4, 0.12, 0.88),
      y: 0.08,
      vy: 0.22 + Math.random() * 0.12,
      kind,
    };
    treatEl.className = `treat ${kind}`;
    treatEl.classList.remove("hidden");
    placeTreat();
  }

  function placeTreat() {
    if (!state.treat) return;
    const rect = stage.getBoundingClientRect();
    treatEl.style.left = `${state.treat.x * rect.width}px`;
    treatEl.style.top = `${state.treat.y * rect.height}px`;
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
    rpsEl.classList.remove("hidden");
    resetRpsRoundUI();
    syncRpsScore();
    say(`${NAME}准备好啦，来猜拳！`);
  }

  function closeRps() {
    rpsEl.classList.add("hidden");
    state.rpsBusy = false;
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

    let result = "draw";
    let msg;
    if (player === pet) {
      result = "draw";
      state.rpsScore.draw += 1;
      state.fun = clamp(state.fun + 4, 0, 100);
      setAnim("wiggle");
      msg = pick(lines.rpsDraw);
      youHand.classList.add("win");
      petHand.classList.add("win");
    } else if (beats[player] === pet) {
      result = "you";
      state.rpsScore.you += 1;
      state.affection += 2;
      state.fun = clamp(state.fun + 12, 0, 100);
      setAnim("spin");
      msg = pick(lines.rpsWin);
      youHand.classList.add("win");
      petHand.classList.add("lose");
    } else {
      result = "pet";
      state.rpsScore.pet += 1;
      state.fun = clamp(state.fun + 6, 0, 100);
      setAnim("wiggle");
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
  }

  function wait(ms) {
    return new Promise((r) => setTimeout(r, ms));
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
  });

  petEl.addEventListener("pointermove", (e) => {
    if (!state.drag) return;
    const rect = stage.getBoundingClientRect();
    const nx = (e.clientX - state.drag.ox) / rect.width;
    const ny = (e.clientY - state.drag.oy) / rect.height;
    if (Math.hypot(nx - state.x, ny - state.y) > 0.01) state.drag.moved = true;
    if (nx > state.x + 0.01) state.facing = 1;
    if (nx < state.x - 0.01) state.facing = -1;
    state.x = clamp(nx, 0.08, 0.92);
    state.y = clamp(ny, 0.12, 0.88);
    placePet();
  });

  petEl.addEventListener("pointerup", () => {
    if (!state.drag) return;
    const held = performance.now() - state.drag.t;
    const moved = state.drag.moved;
    state.drag = null;
    if (!moved && held < 450) onPet();
    else if (!moved && held >= 450) {
      setAnim("wiggle");
      say("蹭蹭～");
      state.fun = clamp(state.fun + 8, 0, 100);
    }
  });

  stage.addEventListener("pointerdown", (e) => {
    if (e.target === petEl) return;
    // tap empty stage: if ball mode, toss toward point? skip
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
  $("#rps-close").addEventListener("click", closeRps);
  $("#rps-again").addEventListener("click", resetRpsRoundUI);
  document.querySelectorAll("[data-rps]").forEach((btn) => {
    btn.addEventListener("click", () => playRps(btn.dataset.rps));
  });

  let last = performance.now();
  function tick(now) {
    const dt = Math.min(0.05, (now - last) / 1000);
    last = now;

    state.animT += dt;
    state.hunger = clamp(state.hunger - 0.35 * dt, 0, 100);
    state.fun = clamp(state.fun - 0.5 * dt, 0, 100);
    state.energy = clamp(state.energy - 0.25 * dt, 0, 100);
    if (meters.classList.contains("show")) updateMeters();

    if (state.bubbleT > 0) {
      state.bubbleT -= dt;
      if (state.bubbleT <= 0) bubble.classList.add("hidden");
    }

    // sprite frame
    const list = state.mode === "ball" || state.mode === "treat" || state.drag ? frames.walk : frames.idle;
    if (state.animT > 0.18) {
      state.animT = 0;
      state.frame = (state.frame + 1) % list.length;
      petEl.src = list[state.frame];
    }

    // chase ball
    if (state.mode === "ball" && state.ball) {
      const dx = state.ball.x - state.x;
      const dy = state.ball.y - state.y;
      const dist = Math.hypot(dx, dy) || 1;
      const sp = 0.55 * dt;
      state.x += (dx / dist) * sp;
      state.y += (dy / dist) * sp;
      state.facing = dx >= 0 ? 1 : -1;
      placePet();
      placeBall();
      if (dist < 0.07) {
        state.fetchScore += 1;
        state.affection += 1;
        state.fun = clamp(state.fun + 8, 0, 100);
        if (state.fetchScore >= state.fetchGoal) {
          state.mode = "idle";
          state.ball = null;
          ballEl.classList.add("hidden");
          setAnim("spin");
          say(`真棒！${state.fetchGoal} 个全接到！`, 2200);
        } else {
          say(`${state.fetchScore}/${state.fetchGoal}！`, 1000);
          tossBall();
        }
      }
    }

    // treat fall + chase
    if (state.mode === "treat" && state.treat) {
      state.treat.y += state.treat.vy * dt;
      const dx = state.treat.x - state.x;
      const dy = state.treat.y - state.y;
      const dist = Math.hypot(dx, dy) || 1;
      state.x += (dx / dist) * 0.5 * dt;
      state.y += (dy / dist) * 0.35 * dt;
      state.facing = dx >= 0 ? 1 : -1;
      placePet();
      placeTreat();
      if (dist < 0.08) {
        state.treatCaught = (state.treatCaught || 0) + 1;
        state.hunger = clamp(state.hunger + 12, 0, 100);
        state.affection += 1;
        say(pick(lines.treat), 900);
        setAnim("happy");
        state.treatLeft -= 1;
        state.treat = null;
        treatEl.classList.add("hidden");
        if (state.treatLeft > 0) setTimeout(dropTreat, 450);
        else {
          state.mode = "idle";
          say(`吃到 ${state.treatCaught} 个！好饱～`, 2000);
        }
      } else if (state.treat.y > 0.92) {
        state.treatLeft -= 1;
        state.treat = null;
        treatEl.classList.add("hidden");
        if (state.treatLeft > 0) setTimeout(dropTreat, 350);
        else {
          state.mode = "idle";
          say(`吃到 ${state.treatCaught || 0} 个！`, 1800);
        }
      }
    }

    requestAnimationFrame(tick);
  }

  // init
  petEl.src = frames.idle[0];
  placePet();
  say(`我是${NAME}～点我摸摸，下面可以玩`, 2400);
  window.addEventListener("resize", () => {
    placePet();
    placeBall();
    placeTreat();
  });
  requestAnimationFrame(tick);

  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("sw.js").catch(() => {});
  }
})();
