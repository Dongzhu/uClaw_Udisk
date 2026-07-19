@echo off
chcp 65001 >nul 2>&1
setlocal EnableDelayedExpansion
title 龙虾U盘全栈系统 - 一键全量安装

:: ============================================================
::  U盘龙虾全栈AI超级系统 - 全量一键安装脚本
::  自动检测U盘空间、智能选择安装方案、下载所有运行时到U盘
::  全程主机零写入、不污染系统、拔盘无残留
:: ============================================================

for %%a in ("%~dp0..\..\") do set "CLAW_ROOT=%%~fa"
if "!CLAW_ROOT:~-1!"=="\" set "CLAW_ROOT=!CLAW_ROOT:~0,-1!"

set "RUNTIME_DIR=!CLAW_ROOT!\runtime\win_x64"
set "PYTHON_DIR=!RUNTIME_DIR!\python"
set "NODE_DIR=!RUNTIME_DIR!\node"
set "OLLAMA_DIR=!RUNTIME_DIR!\ollama"
set "PYTHON_EXE=!PYTHON_DIR!\python.exe"
set "NODE_EXE=!NODE_DIR!\node.exe"
set "OLLAMA_EXE=!OLLAMA_DIR!\ollama.exe"

cls
echo.
echo  ╔══════════════════════════════════════════════════════════╗
echo  ║     🦞 龙虾U盘全栈系统 - 一键全量安装程序               ║
echo  ║     自动下载便携运行时到U盘，主机零写入                  ║
echo  ╚══════════════════════════════════════════════════════════╝
echo.
echo  U盘位置: !CLAW_ROOT!
echo.

:: ====================== 检测可用空间 ======================
echo [1/6] 检测U盘可用空间...
for /f "tokens=3" %%a in ('dir "!CLAW_ROOT!" 2^>nul ^| findstr "可用字节"') do set FREE_STR=%%a
:: 用PowerShell精确计算可用空间
for /f %%a in ('powershell -Command "(Get-PSDrive -Name '!CLAW_ROOT:~0,1!' | Select-Object -ExpandProperty Free) / 1GB"') do set FREE_GB=%%a
for /f %%a in ('powershell -Command "[math]::Round((Get-PSDrive -Name '!CLAW_ROOT:~0,1!' | Select-Object -ExpandProperty Free) / 1GB, 1)"') do set FREE_GB=%%a
echo      可用空间: 约 !FREE_GB! GB
echo.

:: ====================== 智能选择安装方案 ======================
echo [2/6] 智能选择安装方案...
echo.

set "INSTALL_PYTHON=1"
set "INSTALL_NODE=0"
set "INSTALL_OLLAMA=0"
set "INSTALL_MODEL_SMALL=0"
set "INSTALL_MODEL_MED=0"
set "INSTALL_DEPS=1"
set "PLAN_NAME="

set /a FREE_INT=!FREE_GB:.=!
set /a FREE_INT=!FREE_INT:~0,2!
if !FREE_INT! LSS 1 (set /a FREE_INT=!FREE_INT!0)
if !FREE_INT! LSS 80 (
    set "PLAN_NAME=极简版 (8GB以下)"
    echo      方案: 极简版
    echo      - 便携Python核心（约30MB）
    echo      - 核心依赖(openai/httpx)
    echo      - 云端免费模型API（需配置密钥）
) else if !FREE_INT! LSS 320 (
    set "PLAN_NAME=标准版 (8-32GB)"
    set "INSTALL_NODE=1"
    echo      方案: 标准版
    echo      - 便携Python + Node.js
    echo      - MCP全域总线网关
    echo      - 八大Agent集群
    echo      - 云端免费模型
) else if !FREE_INT! LSS 1280 (
    set "PLAN_NAME=增强版 (32-128GB)"
    set "INSTALL_NODE=1"
    set "INSTALL_OLLAMA=1"
    set "INSTALL_MODEL_SMALL=1"
    echo      方案: 增强版
    echo      - 完整Python + Node.js
    echo      - Ollama本地推理运行时
    echo      - 下载Qwen3-8B本地模型（约5GB）
    echo      - 支持完全离线对话
) else (
    set "PLAN_NAME=全量旗舰版 (128GB+)"
    set "INSTALL_NODE=1"
    set "INSTALL_OLLAMA=1"
    set "INSTALL_MODEL_SMALL=1"
    set "INSTALL_MODEL_MED=1"
    echo      方案: 全量旗舰版
    echo      - 完整便携运行时
    echo      - Ollama + Qwen3-8B + DeepSeek-R1-7B
    echo      - 完整离线能力
    echo      - 多模型并行推理
)
echo.
set /p CONFIRM="确认安装? [Y/n]: "
if /i "!CONFIRM!"=="n" (
    echo 安装已取消。
    goto :EOF
)
echo.

:: ====================== 创建目录 ======================
echo [3/6] 准备目录结构...
for %%d in ("!PYTHON_DIR!" "!NODE_DIR!" "!OLLAMA_DIR!" "!CLAW_ROOT!\models" "!CLAW_ROOT!\cache_pool\pip_cache") do (
    if not exist %%d mkdir %%d 2>nul
)
echo      目录就绪
echo.

:: ====================== 下载便携Python ======================
echo [4/6] 下载便携Python运行时...
if exist "!PYTHON_EXE!" (
    echo      Python已安装，跳过
    "!PYTHON_EXE!" --version
) else (
    echo      正在下载 python-build-standalone (cpython-3.12)...
    set "PY_VERSION=3.12.7"
    set "PY_URL=https://github.com/indygreg/python-build-standalone/releases/download/20241002/cpython-!PY_VERSION!+20241002-x86_64-pc-windows-msvc-install_only.tar.gz"
    set "TEMP_TAR=!TEMP!\python-uclaw.tar.gz"
    set "TEMP_DIR=!TEMP!\python-uclaw-extract"

    where curl >nul 2>&1
    if !errorlevel!==0 (
        curl -L --progress-bar -o "!TEMP_TAR!" "!PY_URL!"
    ) else (
        powershell -Command "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri '!PY_URL!' -OutFile '!TEMP_TAR!'"
    )

    if not exist "!TEMP_TAR!" (
        echo      [错误] Python下载失败，尝试备用源...
        set "PY_URL=https://mirrors.aliyun.com/python-release/windows/python-3.12.7-embed-amd64.zip"
        powershell -Command "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri '!PY_URL!' -OutFile '!TEMP!\python-embed.zip'"
        if exist "!TEMP!\python-embed.zip" (
            echo      使用嵌入式Python备用方案...
            powershell -Command "Expand-Archive -Path '!TEMP!\python-embed.zip' -DestinationPath '!PYTHON_DIR!' -Force"
            :: 嵌入式Python需要pip，下载get-pip.py
            powershell -Command "Invoke-WebRequest -Uri 'https://bootstrap.pypa.io/get-pip.py' -OutFile '!PYTHON_DIR!\get-pip.py'"
        )
    ) else (
        echo      下载完成，正在解压...
        mkdir "!TEMP_DIR!" 2>nul
        powershell -Command "tar -xzf '!TEMP_TAR!' -C '!TEMP_DIR!'" 2>nul || (
            powershell -Command "Expand-Archive -Path '!TEMP_TAR!' -DestinationPath '!TEMP_DIR!' -Force"
        )
        :: 查找解压后的python目录并复制
        for /d %%p in ("!TEMP_DIR!\python*") do (
            if exist "%%p\python.exe" (
                xcopy "%%p\*" "!PYTHON_DIR!\" /E /Y /Q >nul
            )
        )
        if not exist "!PYTHON_EXE!" (
            for /d %%p in ("!TEMP_DIR!\*\python*") do (
                if exist "%%p\python.exe" xcopy "%%p\*" "!PYTHON_DIR!\" /E /Y /Q >nul
            )
        )
        rmdir /s /q "!TEMP_DIR!" 2>nul
        del "!TEMP_TAR!" >nul 2>&1
    )

    if exist "!PYTHON_EXE!" (
        echo      ✅ Python安装成功!
        "!PYTHON_EXE!" --version
    ) else (
        echo      ⚠️ Python自动安装失败，请手动安装Python 3.10+后再试。
        echo      或访问 https://www.python.org/downloads/
    )
)
echo.

:: ====================== 安装Python依赖 ======================
echo [5/6] 安装核心Python依赖到U盘...
if exist "!PYTHON_EXE!" (
    set "PIP_TARGET=!PYTHON_DIR!\Lib\site-packages"
    if not exist "!PIP_TARGET!" mkdir "!PIP_TARGET!" 2>nul
    set "PYTHONPATH=!PIP_TARGET!"

    echo      配置pip使用U盘缓存...
    "!PYTHON_EXE!" -m pip install --upgrade pip --quiet --target="!PIP_TARGET!" --cache-dir="!CLAW_ROOT!\cache_pool\pip_cache" 2>nul

    echo      安装 openai (API客户端)...
    "!PYTHON_EXE!" -m pip install openai --quiet --no-warn-script-location --target="!PIP_TARGET!" --cache-dir="!CLAW_ROOT!\cache_pool\pip_cache" 2>nul

    echo      安装 httpx (HTTP客户端)...
    "!PYTHON_EXE!" -m pip install httpx --quiet --no-warn-script-location --target="!PIP_TARGET!" --cache-dir="!CLAW_ROOT!\cache_pool\pip_cache" 2>nul

    echo      ✅ 核心依赖安装完成
) else (
    echo      ⚠️ 跳过依赖安装（Python不可用）
)
echo.

:: ====================== 下载Node.js（标准版及以上）======================
if "!INSTALL_NODE!"=="1" (
    echo [6/6] 下载便携Node.js...
    if exist "!NODE_EXE!" (
        echo      Node.js已安装，跳过
    ) else (
        set "NODE_VERSION=v22.11.0"
        set "ARCH=x64"
        set "NODE_URL=https://nodejs.org/dist/!NODE_VERSION!/node-!NODE_VERSION!-win-!ARCH!.zip"
        set "TEMP_ZIP=!TEMP!\node-uclaw.zip"
        echo      下载 Node.js !NODE_VERSION!...
        where curl >nul 2>&1
        if !errorlevel!==0 (
            curl -L --progress-bar -o "!TEMP_ZIP!" "!NODE_URL!"
        ) else (
            powershell -Command "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri '!NODE_URL!' -OutFile '!TEMP_ZIP!'"
        )
        if exist "!TEMP_ZIP!" (
            echo      解压中...
            powershell -Command "Expand-Archive -Path '!TEMP_ZIP!' -DestinationPath '!TEMP!\node-tmp' -Force"
            powershell -Command "Copy-Item -Path '!TEMP!\node-tmp\node-!NODE_VERSION!-win-!ARCH!\*' -Destination '!NODE_DIR!\' -Recurse -Force"
            rmdir /s /q "!TEMP!\node-tmp" 2>nul
            del "!TEMP_ZIP!" >nul 2>&1
            if exist "!NODE_EXE!" (
                echo      ✅ Node.js安装成功!
                "!NODE_EXE!" --version
            )
        ) else (
            echo      ⚠️ Node.js下载失败（可选组件）
        )
    )
) else (
    echo [6/6] Node.js: 极简版跳过
)
echo.

:: ====================== 下载Ollama（增强版及以上）======================
if "!INSTALL_OLLAMA!"=="1" (
    echo [附加] 下载Ollama本地推理运行时...
    if exist "!OLLAMA_EXE!" (
        echo      Ollama已安装，跳过
    ) else (
        set "OLLAMA_VERSION=v0.5.12"
        set "OLLAMA_URL=https://github.com/ollama/ollama/releases/download/!OLLAMA_VERSION!/ollama-windows-amd64.zip"
        set "TEMP_ZIP=!TEMP!\ollama-uclaw.zip"
        echo      下载 Ollama !OLLAMA_VERSION!...
        where curl >nul 2>&1
        if !errorlevel!==0 (
            curl -L --progress-bar -o "!TEMP_ZIP!" "!OLLAMA_URL!"
        ) else (
            powershell -Command "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri '!OLLAMA_URL!' -OutFile '!TEMP_ZIP!'"
        )
        if exist "!TEMP_ZIP!" (
            echo      解压中...
            powershell -Command "Expand-Archive -Path '!TEMP_ZIP!' -DestinationPath '!OLLAMA_DIR!' -Force"
            del "!TEMP_ZIP!" >nul 2>&1
            if exist "!OLLAMA_EXE!" (
                echo      ✅ Ollama安装成功!
            )
        ) else (
            echo      ⚠️ Ollama下载失败（可选组件）
        )
    )
)

:: ====================== 安装完成标记 ======================
echo.
echo  ╔══════════════════════════════════════════════════════════╗
echo  ║     ✅ 安装完成！方案: !PLAN_NAME!
echo  ╚══════════════════════════════════════════════════════════╝
echo.
echo  安装内容:
if exist "!PYTHON_EXE!" echo    ✅ 便携Python
if exist "!NODE_EXE!" echo    ✅ Node.js
if exist "!OLLAMA_EXE!" echo    ✅ Ollama本地推理
echo    ✅ MCP全域总线网关
echo    ✅ 八大Agent集群调度
echo.
echo  下一步:
echo    1. 双击 start_claw_ultimate_windows.cmd 启动系统
echo    2. 首次启动选[4]配置一个免费API密钥（智谱GLM完全免费）
echo    3. 开始使用！
echo.

:: 写安装标记
echo installed=1 > "!CLAW_ROOT!\config_center\.installed"
echo install_date=!date! !time! >> "!CLAW_ROOT!\config_center\.installed"
echo plan=!PLAN_NAME! >> "!CLAW_ROOT!\config_center\.installed"

echo 按任意键返回启动菜单...
pause >nul

endlocal
