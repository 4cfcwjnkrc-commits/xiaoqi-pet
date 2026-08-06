# Windows 桌面动态宠物 · 小七

置顶悬浮的桌面宠物「小七」：摸摸、喂食、追球、猜拳等互动，不挡你操作其它窗口。

## 手机网页版（iPhone）

见 [web/README.md](web/README.md)。

**主链接：** https://4cfcwjnkrc-commits.github.io/xiaoqi-pet/

**备用（国内更稳）：** https://cdn.jsdelivr.net/gh/4cfcwjnkrc-commits/xiaoqi-pet@gh-pages/index.html

本机预览：

```bash
cd web
python -m http.server 8765
```

同一 WiFi 时也可：`http://电脑IP:8765`，Safari「添加到主屏幕」。

更新线上页：改 `web/` 后执行 `python sync_pages.py --publish`（Pages 分支为 `gh-pages`）。

## 快速开始

```bash
pip install -r requirements.txt
# 推荐（含 BGM / 狗叫）：
启动宠物.bat
# 或
python pygame_pet.py
```

备选旧版 Tk 窗口：`python desktop_pet.py`。

首次运行会自动生成默认卡通狗素材到 `assets/default/`。

## 自定义外形（上传自己的图 / 视频）

### 方式 A：从视频生成（推荐，动作更真）

宠物会自己左右走、眨眼、歪头——但**单张照片**只能靠程序变形「假动」。
给你一段宠物视频，可抽帧做成真正的动作循环：

```bash
python make_pet_from_video.py "D:\视频\小狗.mp4"
# 朝向反了就加 --flip
python make_pet_from_video.py "D:\视频\小狗.mp4" --flip
```

建议：侧面走路 / 转头 / 晃身子的短视频（5～15 秒）效果最好；正脸坐着的视频也会有自然微动。

### 方式 B：直接用你抠好的透明 PNG（推荐）

把 remove.bg / Photoshop 抠好的图放到任意路径，然后：

```bash
python make_pet_from_photo.py "你的透明图.png"
```

程序会**识别透明通道并跳过自动抠图**，只做缩放和走路/眨眼帧。比视频自动抠干净得多。

### 方式 C：一键从普通照片生成

1. 把宠物照片存为 `assets/source_dog.png`（或任意路径）
2. 运行：

```bash
python make_pet_from_photo.py
# 或指定路径
python make_pet_from_photo.py "D:\照片\我的狗.png"
```

会自动抠图并生成 `assets/custom/` 下的走路 / 踱步 / 眨眼帧。

### 方式 C：手动放 PNG

1. 打开 `assets/custom/`
2. 放入透明背景 PNG，按命名规则：

| 文件名 | 用途 |
|--------|------|
| `walk_0.png` ~ `walk_3.png` | **必填**，走路循环（至少一张 `walk_0.png`） |
| `idle_0.png` ~ `idle_3.png` | 原地踱步 |
| `walk_blink_*.png` | 走路时眨眼（可选） |
| `idle_blink_*.png` | 踱步时眨眼（可选） |

3. 角色请画成**朝右**；程序会自动镜像成朝左。
4. 建议尺寸 64～256 像素，正方形，真透明通道（不要用白底冒充透明）。
5. 放好后重启，或点托盘菜单「重新加载素材」。

只要 `assets/custom/walk_0.png` 存在，就会优先用你的图。

## 用阿里云万相生成房间装饰（沙发 / 空调）

1. 在 [百炼控制台](https://bailian.console.aliyun.com/) 创建 API Key  
2. 把项目根目录 `.env` 里的 `DASHSCOPE_API_KEY=sk-xxx` 换成你的密钥（也可复制 `.env.example`）  
3. 安装依赖并生成：

```bash
pip install -r requirements.txt
python generate_decor.py
```

会生成透明底的 `web/decor/sofa.png`、`web/decor/ac.png`（并同步到 `docs/decor/`）。只生成沙发：`python generate_decor.py --only sofa`

## 配置 `config.json`

| 字段 | 含义 | 默认 |
|------|------|------|
| `scale` | 显示缩放 | `1.0` |
| `speed` | 游走速度 | `2.2` |
| `fps` | 动画帧率 | `12` |
| `bottom_margin` | 距工作区底边 | `48` |
| `use_custom` | 启用自定义素材 | `true` |
| `click_through` | 点击穿透 | `true` |

## 控制

| 操作 | 效果 |
|------|------|
| 单击 | 摸摸：爱心 / 歪头 / 晃身子 |
| 连点 3 次 | 兴奋转圈（约 1 秒内） |
| 长按 | 蹭蹭 |
| 双击 | 开心蹦跳（压扁→弹起） |
| 中键 | 喂食（直接啃一口） |
| 右键 → 投喂零食 | 天上掉骨头/饼干/苹果，跑去接，吃完结算 |
| 右键 → 计分追球 | 接到 5 个转圈庆祝 |
| 右键 → 猜拳 | 石头剪刀布，赢跳输晃 |
| 右键 → 扔球玩 | 随便追球（不计分） |
| 快速甩出 | 抛物线飞出；落地轻抛开心 / 重摔吓到 |
| 靠近鼠标 | 看向你，偶尔好奇歪头（不旋转图片） |
| 拖动轻放 | 搬位置；从高处放下会吓一跳 |
| 右键 | 看心情 / 连跳 / 晃身子 / 转圈 / 扔球 / 睡觉 / 跟随 |
| 心情 | 会饿、无聊、困，主动求关注；睡饱自动醒 |
| 方向键 / WASD | 上下左右移动（默认不自动乱跑） |
| 右键 → 锁定位置 | 锁定后按键也不动；再点解锁 |
| 右键 → 跟随鼠标 | 跟着光标跑 |
| 托盘 | 摸摸、喂食、锁定位置、蹦跳、暂停、退出 |

默认可点击互动。需要鼠标穿透时，右键选「切换点击穿透」。

## 素材建议

- **风格**：Q 版侧视图，轮廓清晰，腿部分开便于走路动画  
- **帧数**：走路 4 帧足够；踱步 2～4 帧左右晃动  
- **眨眼**：单独做闭眼帧，或复制走路帧只改眼睛  
- **工具**：Aseprite、Photoshop、Photopea、Piskel；也可用 AI 出图后抠成透明 PNG  
- **一键重生成默认狗**：`python generate_sprites.py`

## 文件结构

```
桌面宠物/
  desktop_pet.py        # 主程序
  generate_sprites.py   # 默认卡通狗绘制
  config.json           # 运行配置（首次自动创建）
  requirements.txt
  assets/
    default/            # 内置精灵
    custom/             # 你的自定义图
```
