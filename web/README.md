# 手机网页版（iPhone 可用）

在 iPhone Safari 打开，可「添加到主屏幕」当小 App 用。

## 公网访问（推荐分享给别人）

本仓库通过 GitHub Pages 发布 `web/`。部署成功后，任意网络下的手机可打开：

`https://<你的用户名>.github.io/xiaoqi-pet/`

（推送 `main` 后，在仓库 Actions 里看 Deploy GitHub Pages 是否成功；Settings → Pages 确认 Source 为 GitHub Actions。）

把该链接发给朋友即可，**不需要**同一 WiFi，也**不需要**你的电脑一直开着。每人手机里各自玩网页版小七，不会控制你电脑桌面上的宠物。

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
