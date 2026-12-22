@echo off
chcp 65001 >nul
cd /d "%~dp0"
title 理想汽车真实能耗账本

set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"

%PY% -c "import flask, requests, cryptography, bcrypt, nacl" >nul 2>&1
if errorlevel 1 (
  echo 检测到缺少运行依赖，正在为当前 Python 安装 requirements.txt ...
  %PY% -m pip install -r requirements.txt
  if errorlevel 1 (
    echo.
    echo 依赖安装失败。请确认已安装 Python 3.10+，并检查网络或 pip 源。
    pause
    exit /b 1
  )
)

%PY% run.py
echo.
echo 程序已退出。
pause
