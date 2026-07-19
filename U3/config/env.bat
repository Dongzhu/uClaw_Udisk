@echo off
REM ============================================================
REM uClaw U盘环境配置 - Windows
REM 自动检测U盘路径并设置环境变量
REM ============================================================

setlocal EnableDelayedExpansion

REM 获取当前脚本所在目录(U3根目录的config文件夹)
set "U3_CONFIG_DIR=%~dp0"
for %%I in ("%U3_CONFIG_DIR%..") do set "U3_ROOT=%%~fI"

REM U盘盘符(根目录)
for %%I in ("%U3_ROOT%\..") do set "USB_ROOT=%%~fI"

echo ============================================================
echo  uClaw Portable - 跨平台AI Agent U盘环境
echo ============================================================
echo  U盘根目录: %USB_ROOT%
echo  U3目录:    %U3_ROOT%
echo ============================================================

REM ---- 架构检测 ----
set "ARCH=x64"
if "%PROCESSOR_ARCHITECTURE%"=="ARM64" set "ARCH=arm64"
if "%PROCESSOR_ARCHITEW6432%"=="ARM64" set "ARCH=arm64"
echo  [检测] 系统架构: %ARCH%

REM ---- Python环境 ----
set "PYTHON_DIR=%U3_ROOT%\python\win-%ARCH%"
if exist "%PYTHON_DIR%\python.exe" (
    set "PATH=%PYTHON_DIR%;%PYTHON_DIR%\Scripts;%PATH%"
    set "PYTHON=%PYTHON_DIR%\python.exe"
    echo  [OK] Python便携环境: %PYTHON_DIR%
) else (
    echo  [!!] Python便携环境未安装，运行 U3\bin\setup-python.bat 进行安装
    where python >nul 2>&1 && set "PYTHON=python" || set "PYTHON="
)

REM ---- Node.js环境 ----
set "NODE_DIR=%U3_ROOT%\node\win-%ARCH%"
if exist "%NODE_DIR%\node.exe" (
    set "PATH=%NODE_DIR%;%PATH%"
    set "npm_config_prefix=%NODE_DIR%"
    set "npm_config_cache=%U3_ROOT%\node\npm-cache"
    echo  [OK] Node.js便携环境: %NODE_DIR%
) else (
    echo  [!!] Node.js便携环境未安装，运行 U3\bin\setup-node.bat 进行安装
    where node >nul 2>&1 || echo  [!!] 系统也未检测到Node.js
)

REM ---- AI模型缓存路径(统一指向U盘) ----
set "HF_HOME=%U3_ROOT%\ai\models\hub"
set "HUGGINGFACE_HUB_CACHE=%U3_ROOT%\ai\models\hub"
set "OLLAMA_MODELS=%U3_ROOT%\ai\models\gguf"
set "TRANSFORMERS_CACHE=%U3_ROOT%\ai\models\hub"
set "LOCALAI_MODELS_PATH=%U3_ROOT%\ai\models\gguf"

REM ---- LiteLLM代理配置 ----
set "LITELLM_CONFIG=%U3_ROOT%\ai\litellm\config.yaml"
set "LITELLM_CACHE_DIR=%U3_ROOT%\ai\cache\litellm"
set "LITELLM_MASTER_KEY=uclaw-portable-key"

REM ---- 代理端口 ----
set "LITELLM_PORT=40911"
set "LITELLM_HOST=127.0.0.1"
set "OPENAI_API_BASE=http://127.0.0.1:40911"
set "OPENAI_API_KEY=%LITELLM_MASTER_KEY%"

REM ---- 数据目录 ----
set "U3_DATA=%U3_ROOT%\data"
set "U3_SKILLS=%U3_ROOT%\skills"
set "U3_SANDBOX=%U3_ROOT%\sandbox"

REM ---- 临时目录(优先使用本地磁盘减少U盘磨损) ----
if not exist "%TEMP%\uclaw-tmp" mkdir "%TEMP%\uclaw-tmp"
set "TMPDIR=%TEMP%\uclaw-tmp"
set "TMP=%TEMP%\uclaw-tmp"

REM ---- Token节流 ----
set "LITELLM_CACHE=true"
set "LITELLM_SEMANTIC_CACHE=true"
set "LLM_LINGUA_COMPRESS=true"

echo  [OK] 模型缓存目录: %HF_HOME%
echo  [OK] LiteLLM代理: http://%LITELLM_HOST%:%LITELLM_PORT%
echo  [OK] Token缓存: %LITELLM_CACHE_DIR%
echo ============================================================
echo.

endlocal & (
    set "U3_ROOT=%U3_ROOT%"
    set "USB_ROOT=%USB_ROOT%"
    set "PATH=%PATH%"
    set "PYTHON=%PYTHON%"
    set "HF_HOME=%HF_HOME%"
    set "HUGGINGFACE_HUB_CACHE=%HUGGINGFACE_HUB_CACHE%"
    set "OLLAMA_MODELS=%OLLAMA_MODELS%"
    set "TRANSFORMERS_CACHE=%TRANSFORMERS_CACHE%"
    set "LOCALAI_MODELS_PATH=%LOCALAI_MODELS_PATH%"
    set "LITELLM_CONFIG=%LITELLM_CONFIG%"
    set "LITELLM_CACHE_DIR=%LITELLM_CACHE_DIR%"
    set "LITELLM_MASTER_KEY=%LITELLM_MASTER_KEY%"
    set "LITELLM_PORT=%LITELLM_PORT%"
    set "LITELLM_HOST=%LITELLM_HOST%"
    set "OPENAI_API_BASE=%OPENAI_API_BASE%"
    set "OPENAI_API_KEY=%OPENAI_API_KEY%"
    set "U3_DATA=%U3_DATA%"
    set "U3_SKILLS=%U3_SKILLS%"
    set "U3_SANDBOX=%U3_SANDBOX%"
    set "TMPDIR=%TMPDIR%"
    set "npm_config_prefix=%npm_config_prefix%"
    set "npm_config_cache=%npm_config_cache%"
    set "LITELLM_CACHE=%LITELLM_CACHE%"
)
