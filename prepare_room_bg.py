"""
用阿里云万相 remove_watermark 处理房间图，裁成手机竖屏比例并写入 web/docs。
用法: python prepare_room_bg.py
"""
from __future__ import annotations

import base64
import io
import os
import sys
import time
from http import HTTPStatus
from pathlib import Path

import cv2
import numpy as np
import requests
from dotenv import load_dotenv
from PIL import Image

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "豆包 (4).png"
OUTS = [ROOT / "web" / "decor" / "room_bg.jpg", ROOT / "docs" / "decor" / "room_bg.jpg"]

# 现代手机常见竖屏比例
PHONE_W, PHONE_H = 1080, 2340  # 9:19.5


def load_key() -> str:
    load_dotenv(ROOT / ".env")
    key = (os.getenv("DASHSCOPE_API_KEY") or "").strip()
    if not key or key.startswith("sk-xxx") or "替换" in key:
        print("请先在 .env 填写 DASHSCOPE_API_KEY")
        sys.exit(1)
    return key


def crop_phone_chrome(im: Image.Image) -> Image.Image:
    """去掉顶部状态栏与圆形按钮区域。"""
    w, h = im.size
    top = int(h * 0.072)  # 状态栏 + 顶栏图标
    return im.crop((0, top, w, h))


def to_data_url(im: Image.Image, max_side: int = 1280) -> str:
    img = im.convert("RGB")
    w, h = img.size
    scale = min(1.0, max_side / max(w, h))
    if scale < 1:
        img = img.resize((int(w * scale), int(h * scale)), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=88, optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def api_remove_watermark(api_key: str, data_url: str) -> Image.Image | None:
    """调用 wanx2.1-imageedit / remove_watermark。"""
    from dashscope import ImageSynthesis
    import dashscope

    base = (os.getenv("DASHSCOPE_BASE_URL") or "https://dashscope.aliyuncs.com/api/v1").rstrip("/")
    dashscope.base_http_api_url = base

    print("调用万相去水印…")
    task = ImageSynthesis.async_call(
        api_key=api_key,
        model="wanx2.1-imageedit",
        function="remove_watermark",
        prompt="去除图像中的文字和水印，包括右下角豆包AI生成字样，以及顶部状态栏残留文字",
        base_image_url=data_url,
        n=1,
        watermark=False,
    )
    if task.status_code != HTTPStatus.OK:
        print(
            "提交失败:",
            getattr(task, "status_code", None),
            getattr(task, "code", None),
            getattr(task, "message", None),
        )
        return None

    print("等待任务完成…")
    rsp = ImageSynthesis.wait(task, api_key=api_key)
    if rsp.status_code != HTTPStatus.OK:
        print(
            "任务失败:",
            getattr(rsp, "status_code", None),
            getattr(rsp, "code", None),
            getattr(rsp, "message", None),
        )
        return None

    results = getattr(rsp.output, "results", None) or []
    if not results:
        print("无结果图")
        return None
    url = results[0].url
    print("下载结果…")
    raw = requests.get(url, timeout=120).content
    return Image.open(io.BytesIO(raw)).convert("RGB")


def local_inpaint(im: Image.Image) -> Image.Image:
    """API 失败时的本地兜底：强力修补右下角水印。"""
    print("使用本地 inpaint 去水印…")
    bgr = cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR)
    h, w = bgr.shape[:2]
    mask = np.zeros((h, w), np.uint8)
    # 右下角水印区
    cv2.rectangle(mask, (int(w * 0.55), int(h * 0.92)), (w - 1, h - 1), 255, -1)
    # 顶部若仍有图标残留（已裁切，这里再清一点边角）
    cv2.rectangle(mask, (0, 0), (int(w * 0.12), int(h * 0.04)), 255, -1)
    cv2.rectangle(mask, (int(w * 0.88), 0), (w - 1, int(h * 0.04)), 255, -1)
    fixed = cv2.inpaint(bgr, mask, 9, cv2.INPAINT_TELEA)
    # 用上方木地板纹理覆盖右下角，消除糊斑
    y0, y1 = int(h * 0.925), h
    x0, x1 = int(w * 0.58), w
    band = fixed[y0 - (y1 - y0) - 30 : y0 - 30, x0:x1]
    if band.size:
        band = cv2.resize(band, (x1 - x0, y1 - y0))
        alpha = np.linspace(0.4, 1.0, y1 - y0)[:, None, None]
        xx = np.linspace(0.3, 1.0, x1 - x0)[None, :, None]
        a = np.clip(alpha * xx, 0, 1)
        dest = fixed[y0:y1, x0:x1].astype(np.float32)
        fixed[y0:y1, x0:x1] = np.clip(dest * (1 - a) + band.astype(np.float32) * a, 0, 255).astype(
            np.uint8
        )
    return Image.fromarray(cv2.cvtColor(fixed, cv2.COLOR_BGR2RGB))


def fit_phone(im: Image.Image, tw: int = PHONE_W, th: int = PHONE_H) -> Image.Image:
    """cover 裁切到手机比例，偏下保留地毯/狗窝。"""
    img = im.convert("RGB")
    sw, sh = img.size
    scale = max(tw / sw, th / sh)
    nw, nh = int(sw * scale + 0.5), int(sh * scale + 0.5)
    img = img.resize((nw, nh), Image.Resampling.LANCZOS)
    left = (nw - tw) // 2
    # 略偏下：让沙发+地毯进画
    top = int((nh - th) * 0.35)
    top = max(0, min(top, nh - th))
    return img.crop((left, top, left + tw, top + th))


def main() -> None:
    if not SRC.exists():
        print("找不到源图:", SRC)
        sys.exit(1)

    api_key = load_key()
    im = Image.open(SRC).convert("RGB")
    print("源图", im.size)
    im = crop_phone_chrome(im)
    print("去顶栏后", im.size)

    data_url = to_data_url(im)
    cleaned = api_remove_watermark(api_key, data_url)
    if cleaned is None:
        cleaned = local_inpaint(im)
    else:
        # API 结果再本地扫一遍右下角，防残留
        cleaned = local_inpaint(cleaned)

    phone = fit_phone(cleaned)
    print("手机比例输出", phone.size, f"({PHONE_W}:{PHONE_H} ≈ 9:19.5)")

    for path in OUTS:
        path.parent.mkdir(parents=True, exist_ok=True)
        phone.save(path, "JPEG", quality=90, optimize=True)
        print("已保存", path)

    # 同步 CSS 比例变量提示
    print("完成。请强刷手机页。")


if __name__ == "__main__":
    main()
