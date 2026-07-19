@echo off
chcp 65001 >nul
title 🦞 uClaw v4.0 王牌AI系统

echo.
echo  ╔══════════════════════════════════════════════════════════╗
echo  ║   🦞 uClaw v4.0 - 龙虾U盘王牌AI系统                      ║
echo  ║   零依赖 · 六大王牌Agent · 27+内置工具                    ║
echo  ╚══════════════════════════════════════════════════════════╝
echo.

cd /d "%~dp0"

REM 检查Python
python --version >nul 2>&1
if errorlevel 1 (
    echo  [错误] 未检测到Python，请先安装Python 3.8+
    echo  下载地址: https://www.python.org/downloads/
    pause
    exit /b 1
)

echo  [启动] 正在启动uClaw Web服务器...
echo.

REM 启动Web服务器（自动打开浏览器）
start "" http://127.0.0.1:7860
python ai_unified_bus\webui\web_server.py --port 7860

echo.
echo  [停止] 服务器已停止
pause
