# 手机网页版（iPhone 可用）

在 iPhone Safari 打开，可「添加到主屏幕」当小 App 用。

## 公网访问（推荐分享给别人）

任意网络下的手机可打开：

**https://4cfcwjnkrc-commits.github.io/xiaoqi-pet/**

仓库：https://github.com/4cfcwjnkrc-commits/xiaoqi-pet  

站点内容在 `docs/`（与 `web/` 同步）。更新网页后把改动复制到 `docs/` 再推送 `main` 即可。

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

> 公司/访客网络有时会隔离设备，公网 Pages 更稳。

## 功能

- 拖动小七移动；点一下摸摸；长按蹭蹭
- 底部按钮：喂食 / 投喂零食 / 计分追球 / 猜拳 / 蹦跳
- 右上角「心情」查看饱食、玩耍、精神

素材来自 `assets/custom/` 你的透明抠图。换造型后可再复制到 `web/sprites/`。
