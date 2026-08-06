const CACHE = "pet-web-v47";
// 安装只预缓存核心与常用帧；大 WAV / 全精灵不阻塞 SW 安装
const CORE = [
  "./",
  "./index.html",
  "./style.css",
  "./app.js",
  "./manifest.json",
  "./icons/apple-touch-icon.png",
  "./icons/icon-192.png",
  "./icons/icon-512.png",
  "./decor/room_bg_m.jpg",
  "./sprites/idle_0.png",
  "./sprites/idle_1.png",
  "./sprites/idle_2.png",
  "./sprites/idle_3.png",
  "./sprites/walk_0.png",
  "./sprites/walk_1.png",
  "./sprites/walk_2.png",
  "./sprites/walk_3.png",
];

self.addEventListener("install", (e) => {
  e.waitUntil(
    caches
      .open(CACHE)
      .then((c) =>
        Promise.allSettled(CORE.map((u) => c.add(u).catch(() => null)))
      )
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))
      )
      .then(() => self.clients.claim())
  );
});

function isAsset(url) {
  const p = url.pathname;
  return (
    p.includes("/sprites/") ||
    p.includes("/decor/") ||
    p.includes("/audio/") ||
    p.includes("/icons/")
  );
}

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

  // HTML/JS/CSS：网络优先，保证发版能更新
  if (isPage) {
    e.respondWith(
      fetch(req)
        .then((res) => {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put(req, copy));
          return res;
        })
        .catch(() => caches.match(req, { ignoreSearch: true }))
    );
    return;
  }

  // 精灵/背景/音频：缓存优先（忽略 ?v=），避免手机每次等网络卡顿
  if (isAsset(url)) {
    e.respondWith(
      caches.match(req, { ignoreSearch: true }).then((cached) => {
        if (cached) {
          // 后台刷新
          fetch(req)
            .then((res) => {
              if (res && res.ok) {
                caches.open(CACHE).then((c) => c.put(req, res.clone()));
              }
            })
            .catch(() => {});
          return cached;
        }
        return fetch(req).then((res) => {
          if (res && res.ok) {
            const copy = res.clone();
            caches.open(CACHE).then((c) => c.put(req, copy));
          }
          return res;
        });
      })
    );
    return;
  }

  e.respondWith(fetch(req).catch(() => caches.match(req, { ignoreSearch: true })));
});
