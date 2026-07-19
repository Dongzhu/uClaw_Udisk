@echo off
chcp 65001 >nul 2>&1
title uClaw v4.0 王牌AI系统
echo ========================================
echo   uClaw v4.0 王牌AI系统 启动中...
echo ========================================
echo.

cd /d "%~dp0"

REM 检查Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到Python，请先安装Python 3.8+
    echo 下载地址: https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [1/2] 检查配置...
if not exist "config_center\api-keys-active.json" (
    echo {} > config_center\api-keys-active.json
    echo [提示] 未检测到API密钥配置，将以无密钥模式启动
    echo        可在Web界面中配置API密钥（推荐智谱GLM-4-Flash免费）
)

echo [2/2] 启动Web服务器...
echo.
echo ========================================
echo   启动成功后将自动打开浏览器
echo   如未自动打开，请访问: http://127.0.0.1:7860
echo   按 Ctrl+C 停止服务器
echo ========================================
echo.

python ai_unified_bus\webui\web_server.py --host 127.0.0.1 --port 7860

pause
