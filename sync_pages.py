#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""同步 web/ → docs/，并可选强制发布到 gh-pages。

用法:
  python sync_pages.py           # 仅同步到 docs/
  python sync_pages.py --publish # 同步并 force-push gh-pages（需 git 远程权限）
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
DOCS = ROOT / "docs"

COPY_FILES = [
    "index.html",
    "app.js",
    "sw.js",
    "style.css",
    "manifest.json",
]
COPY_DIRS = ["sprites", "decor", "audio", "icons"]


def sync_docs() -> None:
    if not WEB.exists():
        raise SystemExit(f"missing {WEB}")
    DOCS.mkdir(exist_ok=True)
    for name in COPY_FILES:
        src = WEB / name
        if src.exists():
            shutil.copy2(src, DOCS / name)
            print("file", name)
    for name in COPY_DIRS:
        src = WEB / name
        dst = DOCS / name
        if not src.exists():
            continue
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("_dl", "*.tmp"))
        print("dir", name)
    # keep README in docs in sync with web if present
    readme = WEB / "README.md"
    if readme.exists():
        shutil.copy2(readme, DOCS / "README.md")
    (DOCS / ".nojekyll").write_text("", encoding="utf-8")
    print("synced web → docs")


def publish_gh_pages() -> None:
    sync_docs()
    tmp = Path(tempfile.mkdtemp(prefix="xiaoqi-gh-pages-"))
    try:
        for item in DOCS.iterdir():
            target = tmp / item.name
            if item.is_dir():
                shutil.copytree(item, target, ignore=shutil.ignore_patterns("_dl"))
            else:
                shutil.copy2(item, target)
        (tmp / ".nojekyll").write_text("", encoding="utf-8")
        def run(cmd: list[str]) -> None:
            print("+", " ".join(cmd))
            subprocess.check_call(cmd, cwd=tmp)

        run(["git", "init", "-b", "gh-pages"])
        run(["git", "add", "-A"])
        run(
            [
                "git",
                "-c",
                "user.email=pages@local",
                "-c",
                "user.name=pages",
                "commit",
                "-m",
                "Deploy site from sync_pages.py",
            ]
        )
        run(
            [
                "git",
                "remote",
                "add",
                "origin",
                "https://github.com/4cfcwjnkrc-commits/xiaoqi-pet.git",
            ]
        )
        run(["git", "push", "-f", "origin", "gh-pages"])
        print("published gh-pages")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--publish", action="store_true", help="force-push docs to gh-pages")
    args = ap.parse_args()
    if args.publish:
        publish_gh_pages()
    else:
        sync_docs()
        print("Tip: python sync_pages.py --publish  # 发布到 gh-pages")


if __name__ == "__main__":
    main()
