const CACHE = "pet-web-v46";
const ASSETS = [
  "./",
  "./index.html",
  "./style.css",
  "./app.js",
  "./manifest.json",
  "./icons/apple-touch-icon.png",
  "./icons/icon-192.png",
  "./icons/icon-512.png",
  "./audio/bgm_soft.wav",
  "./audio/bark_1.mp3",
  "./audio/bark_2.mp3",
  "./audio/bark_excited.mp3",
  "./audio/sleep_sigh.wav",
  "./sprites/walk_0.png",
  "./sprites/walk_1.png",
  "./sprites/walk_2.png",
  "./sprites/walk_3.png",
  "./sprites/walk_4.png",
  "./sprites/walk_5.png",
  "./sprites/idle_0.png",
  "./sprites/idle_1.png",
  "./sprites/idle_2.png",
  "./sprites/idle_3.png",
  "./sprites/idle_4.png",
  "./sprites/idle_5.png",
  "./sprites/idle_6.png",
  "./sprites/idle_7.png",
  "./sprites/happy_0.png",
  "./sprites/happy_1.png",
  "./sprites/happy_2.png",
  "./sprites/happy_3.png",
  "./sprites/jump_0.png",
  "./sprites/jump_1.png",
  "./sprites/jump_2.png",
  "./sprites/jump_3.png",
  "./sprites/jump_4.png",
  "./sprites/jump_5.png",
  "./sprites/jump_6.png",
  "./sprites/jump_7.png",
  "./sprites/sleep_0.png",
  "./sprites/sleep_1.png",
  "./sprites/sleep_2.png",
  "./sprites/sleep_3.png",
  "./sprites/sleep_4.png",
  "./sprites/sleep_5.png",
  "./decor/room_bg_8.jpg",
];

self.addEventListener("install", (e) => {
  e.waitUntil(
    caches.open(CACHE).then((c) => c.addAll(ASSETS)).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  const isPage =
    req.mode === "navigate" ||
    url.pathname.endsWith(".html") ||
    url.pathname.endsWith(".js") ||
    url.pathname.endsWith(".css") ||
    url.pathname.endsWith("/");

  if (isPage) {
    e.respondWith(
      fetch(req)
        .then((res) => {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put(req, copy));
          return res;
        })
        .catch(() => caches.match(req))
    );
    return;
  }

  e.respondWith(
    caches.match(req).then((cached) => {
      const network = fetch(req).then((res) => {
        const copy = res.clone();
        caches.open(CACHE).then((c) => c.put(req, copy));
        return res;
      });
      // 装饰图/精灵：优先网络，避免背景换了还显示旧缓存
      if (url.pathname.includes("/decor/") || url.pathname.includes("/sprites/")) {
        return network.catch(() => cached);
      }
      return cached || network;
    })
  );
});
