@echo off
chcp 65001 >nul
title uClaw v4.0 王牌AI系统

echo.
echo   🦞 🦞 🦞 🦞 🦞 🦞 🦞 🦞 🦞 🦞 🦞 🦞
echo   🦞                             🦞
echo   🦞    uClaw v4.0 ACE 王牌版    🦞
echo   🦞   会思考 · 能干活 · 交付成果  🦞
echo   🦞                             🦞
echo   🦞 🦞 🦞 🦞 🦞 🦞 🦞 🦞 🦞 🦞 🦞 🦞
echo.

cd /d "%~dp0"

:: 检查Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到Python，请先安装Python 3.8+
    echo 下载地址: https://www.python.org/downloads/
    pause
    exit /b 1
)

:: 确保目录存在
if not exist cache_pool mkdir cache_pool
if not exist logs mkdir logs
if not exist memory_store mkdir memory_store
if not exist reports mkdir reports
if not exist scripts\auto mkdir scripts\auto

:: 设置环境变量（隔离主机）
set "CLAWS_ROOT=%cd%"
set "TEMP=%cd%\cache_pool\tmp"
set "TMP=%cd%\cache_pool\tmp"
set "PYTHONNOUSERSITE=1"
set "PYTHONPATH=%cd%\ai_unified_bus;%cd%"

if not exist "%TEMP%" mkdir "%TEMP%"

echo [启动] 正在启动uClaw v4.0 Web UI...
echo.

cd ai_unified_bus\webui
python web_server.py --port 18790

pause
