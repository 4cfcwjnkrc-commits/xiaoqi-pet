"""
用阿里云百炼（DashScope / 通义万相）生成房间装饰图：破沙发、立式空调。
用法:
  1. 复制 .env.example 为 .env，填入 DASHSCOPE_API_KEY
  2. pip install -r requirements.txt
  3. python generate_decor.py
  4. python generate_decor.py --only sofa
  5. python generate_decor.py --no-rembg   # 跳过抠图
"""

from __future__ import annotations

import argparse
import io
import os
import sys
from http import HTTPStatus
from pathlib import Path

import requests
from dotenv import load_dotenv
from PIL import Image

ROOT = Path(__file__).resolve().parent
OUT_DIRS = [ROOT / "web" / "decor", ROOT / "docs" / "decor"]

PROMPTS = {
    "sofa": {
        "file": "sofa.png",
        "size": "1280*720",
        "prompt": (
            "isolated product photo of a worn olive-green fabric sofa against a plain light cream wall, "
            "front three-quarter view, sofa clearly damaged by a pet dog: torn armrests, shredded seat cushions, "
            "stuffing and cotton fluff spilling out, frayed fabric edges, one throw pillow ripped, "
            "realistic photography, soft indoor lighting, full sofa visible, "
            "pure solid light cream background, no floor pattern, no carpet, no people, no dog"
        ),
        "negative": (
            "intact new sofa, clean furniture, carpet, rug, floorboards, dog, person, text, watermark, "
            "cluttered room, dark background, cut off sofa"
        ),
    },
    "ac": {
        "file": "ac.png",
        "size": "720*1280",
        "prompt": (
            "isolated product photo of a slim white tower standing air conditioner against a plain light cream wall, "
            "front view, modern floor AC unit with rounded top, small blue LED panel near the top, "
            "clean simple appliance, realistic photography, soft indoor lighting, full unit visible from base to top, "
            "pure solid light cream background, no carpet, no furniture, no people"
        ),
        "negative": (
            "wall-mounted AC, window AC, carpet, rug, furniture, person, text, watermark, "
            "cluttered room, dark background, cut off"
        ),
    },
}


def load_api() -> tuple[str, str, str]:
    load_dotenv(ROOT / ".env")
    key = (os.getenv("DASHSCOPE_API_KEY") or "").strip()
    if not key or key.startswith("sk-xxx") or "替换" in key:
        print("请先在 .env 里填写真实的 DASHSCOPE_API_KEY（阿里云百炼 API Key）")
        print("获取地址: https://bailian.console.aliyun.com/")
        sys.exit(1)
    base = (os.getenv("DASHSCOPE_BASE_URL") or "https://dashscope.aliyuncs.com/api/v1").rstrip("/")
    model = os.getenv("DASHSCOPE_IMAGE_MODEL") or "wan2.5-t2i-preview"
    return key, base, model


def generate_one(name: str, api_key: str, base_url: str, model: str) -> Image.Image:
    from dashscope import ImageSynthesis
    import dashscope

    dashscope.base_http_api_url = base_url
    cfg = PROMPTS[name]
    print(f"[{name}] 调用 {model} 生成中…")
    rsp = ImageSynthesis.call(
        api_key=api_key,
        model=model,
        prompt=cfg["prompt"],
        negative_prompt=cfg["negative"],
        n=1,
        size=cfg["size"],
        prompt_extend=True,
        watermark=False,
    )
    if rsp.status_code != HTTPStatus.OK:
        raise RuntimeError(
            f"生成失败 status={rsp.status_code} code={getattr(rsp, 'code', None)} "
            f"message={getattr(rsp, 'message', None)}"
        )
    url = rsp.output.results[0].url
    print(f"[{name}] 下载 {url[:80]}…")
    raw = requests.get(url, timeout=120).content
    return Image.open(io.BytesIO(raw)).convert("RGBA")


def remove_bg(img: Image.Image) -> Image.Image:
    from rembg import new_session, remove

    print("抠透明背景中…")
    session = new_session("u2net")
    return remove(img, session=session).convert("RGBA")


def save_all(name: str, img: Image.Image) -> None:
    cfg = PROMPTS[name]
    for d in OUT_DIRS:
        d.mkdir(parents=True, exist_ok=True)
        path = d / cfg["file"]
        img.save(path, "PNG")
        print(f"已保存 {path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="用阿里云万相生成房间装饰图")
    parser.add_argument("--only", choices=sorted(PROMPTS), help="只生成指定物品")
    parser.add_argument("--no-rembg", action="store_true", help="跳过抠图，保留原图背景")
    args = parser.parse_args()

    api_key, base_url, model = load_api()
    names = [args.only] if args.only else list(PROMPTS)
    for name in names:
        img = generate_one(name, api_key, base_url, model)
        if not args.no_rembg:
            img = remove_bg(img)
        save_all(name, img)
    print("完成。刷新手机页即可看到（必要时强刷缓存）。")


if __name__ == "__main__":
    main()
