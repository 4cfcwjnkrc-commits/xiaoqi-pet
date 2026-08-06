# 手机网页版（iPhone 可用）

在 iPhone Safari 打开，可「添加到主屏幕」当小 App 用。

## 公网访问（推荐分享给别人）

**主链接（GitHub Pages）：**

https://4cfcwjnkrc-commits.github.io/xiaoqi-pet/

**备用链接（国内更稳，jsDelivr；必须带 index.html）：**

https://cdn.jsdelivr.net/gh/4cfcwjnkrc-commits/xiaoqi-pet@gh-pages/index.html

若备用站还是旧版，用提交号锁定（当前 v48）：

https://cdn.jsdelivr.net/gh/4cfcwjnkrc-commits/xiaoqi-pet@82ad498/index.html

仓库：https://github.com/4cfcwjnkrc-commits/xiaoqi-pet

### 如何更新线上网页

1. 改 `web/` 里的页面与素材  
2. 运行：`python sync_pages.py`（会同步到 `docs/` 并提示推送）  
3. 推送 `main`，并更新 `gh-pages` 分支（脚本可代做）  
4. GitHub → Settings → Pages：Source 选分支 **`gh-pages`** / **`/` (root)**

> 说明：站点以 `gh-pages` 分支根目录为准；`docs/` 是备份镜像，需与 `web/` 保持同步。

## 本机预览

```bash
cd web
python -m http.server 8765
```

电脑浏览器访问：`http://127.0.0.1:8765`

## 同一 WiFi 临时打开

1. 查电脑局域网 IP（Windows：`ipconfig`，看无线网卡 IPv4）
2. 手机 Safari 打开：`http://你的IP:8765`
3. 点底部分享 → **添加到主屏幕**

> 公司/访客网络有时会隔离设备；若 `github.io` 打不开，改用上面的 jsDelivr 备用链接。

## 功能

- 拖动小七移动；点一下摸摸；长按蹭蹭
- 底部按钮：喂食 / 投喂零食 / 计分追球 / 猜拳 / 蹦跳
- 右上角「心情」查看饱食、玩耍、精神；🔊 开关声音

素材来自 `assets/custom/` 你的透明抠图。换造型后可再复制到 `web/sprites/`。
