@echo off
chcp 65001 >nul
cd /d "%~dp0"
python -c "import pygame" 2>nul
if errorlevel 1 (
  echo 正在安装 pygame ...
  pip install pygame -q
)
python pygame_pet.py
if errorlevel 1 pause
