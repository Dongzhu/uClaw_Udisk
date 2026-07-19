@echo off
chcp 65001 >nul 2>&1
setlocal EnableDelayedExpansion
title 龙虾U盘 - AI编程工具集 (Claude Code / CodeX / Aider)

:: ============================================================
::  U盘龙虾AI编程工具集 - 启动器
::  Claude Code CLI | OpenAI CodeX CLI | Aider Pair Programming
::  所有工具安装在U盘，主机零写入
:: ============================================================

for %%a in ("%~dp0..\..\") do set "CLAW_ROOT=%%~fa"
if "!CLAW_ROOT:~-1!"=="\" set "CLAW_ROOT=!CLAW_ROOT:~0,-1!"

:: 主机隔离
set "TEMP=!CLAW_ROOT!\cache_pool\tmp_win"
set "TMP=!TEMP!"
set "NPM_CONFIG_CACHE=!CLAW_ROOT!\cache_pool\node_cache"
set "PIP_CACHE_DIR=!CLAW_ROOT!\cache_pool\pip_cache"

set "RUNTIME_DIR=!CLAW_ROOT!\runtime\win_x64"
set "NODE_DIR=!RUNTIME_DIR!\node"
set "PYTHON_DIR=!RUNTIME_DIR!\python"
set "NODE_EXE=!NODE_DIR!\node.exe"
set "NPM_CMD=!NODE_DIR!\npm.cmd"
set "PY_EXE=!PYTHON_DIR!\python.exe"

set "TOOLS_DIR=!CLAW_ROOT!\dev_tools\ai_coding"
set "CLAUDE_CODE_DIR=!TOOLS_DIR!\claude-code"
set "CODEX_DIR=!TOOLS_DIR!\codex"
set "AIDER_DIR=!TOOLS_DIR!\aider"
set "NODE_GLOBAL=!NODE_DIR!\node_global"
mkdir "!TOOLS_DIR!" 2>nul
mkdir "!NODE_GLOBAL!" 2>nul

:: 便携npm全局路径
set "PATH=!NODE_DIR!;!NODE_GLOBAL!;!PYTHON_DIR!;!PYTHON_DIR!\Scripts;%PATH%"
set "NPM_CONFIG_PREFIX=!NODE_GLOBAL!"

:: 加载API密钥
set "ANTHROPIC_API_KEY="
set "OPENAI_API_KEY="
set "DEEPSEEK_API_KEY="
set "ZHIPUAI_API_KEY="
if exist "!CLAW_ROOT!\config_center\api-keys-active.json" (
    for /f "tokens=*" %%a in ('powershell -Command "$k=Get-Content '!CLAW_ROOT!\config_center\api-keys-active.json' -Raw -Encoding UTF8 | ConvertFrom-Json; if($k.anthropic){Write-Host $k.anthropic}"') do set "ANTHROPIC_API_KEY=%%a"
    for /f "tokens=*" %%a in ('powershell -Command "$k=Get-Content '!CLAW_ROOT!\config_center\api-keys-active.json' -Raw -Encoding UTF8 | ConvertFrom-Json; if($k.openai){Write-Host $k.openai}"') do set "OPENAI_API_KEY=%%a"
    for /f "tokens=*" %%a in ('powershell -Command "$k=Get-Content '!CLAW_ROOT!\config_center\api-keys-active.json' -Raw -Encoding UTF8 | ConvertFrom-Json; if($k.deepseek){Write-Host $k.deepseek}"') do set "DEEPSEEK_API_KEY=%%a"
    for /f "tokens=*" %%a in ('powershell -Command "$k=Get-Content '!CLAW_ROOT!\config_center\api-keys-active.json' -Raw -Encoding UTF8 | ConvertFrom-Json; if($k.zhipuai){Write-Host $k.zhipuai}"') do set "ZHIPUAI_API_KEY=%%a"
)

:MENU
cls
echo.
echo  ╔══════════════════════════════════════════════════════════╗
echo  ║     🦞 龙虾U盘 - AI编程工具集 v3.3                      ║
echo  ║     Claude Code / OpenAI CodeX / Aider / Cline           ║
echo  ╠══════════════════════════════════════════════════════════╣
echo  ║  Node.js:  !NODE_EXE!
if exist "!NODE_EXE!" (echo  ║  Node.js:  ✅就绪) else (echo  ║  Node.js:  ⚠️未安装)
if exist "!PY_EXE!" (echo  ║  Python:   ✅就绪) else (echo  ║  Python:   ⚠️未安装)
echo  ╠══════════════════════════════════════════════════════════╣
echo  ║  API密钥状态:
if defined ANTHROPIC_API_KEY (echo  ║    ✅ Anthropic (Claude Code可用)) else (echo  ║    ❌ Anthropic API Key未配置)
if defined OPENAI_API_KEY (echo  ║    ✅ OpenAI (CodeX可用)) else (echo  ║    ❌ OpenAI API Key未配置)
if defined DEEPSEEK_API_KEY (echo  ║    ✅ DeepSeek (免费代码模型)) else (echo  ║    ❌ DeepSeek API Key未配置)
echo  ╠══════════════════════════════════════════════════════════╣
echo  ║  --- AI编程CLI工具 ---
echo  ║  [1] 🧠 Claude Code CLI (Anthropic官方编程助手)
echo  ║  [2] ⚡ OpenAI CodeX CLI (GPT-4.1/o3代码生成)
echo  ║  [3] 🤝 Aider AI结对编程 (支持所有模型)
echo  ║  --- 代码专用Agent ---
echo  ║  [4] 💻 研发Agent对话 (深度编程助手)
echo  ║  --- 工具安装/管理 ---
echo  ║  [5] 安装/更新 Claude Code CLI到U盘
echo  ║  [6] 安装/更新 OpenAI CodeX CLI到U盘
echo  ║  [7] 安装/更新 Aider到U盘
echo  ║  [8] 配置API密钥
echo  ║  [9] 安装全部AI编程工具
echo  ║  [0] 返回主菜单
echo  ╚══════════════════════════════════════════════════════════╝
echo.
set /p CHOICE="请选择: "

if "!CHOICE!"=="0" goto :EXIT
if "!CHOICE!"=="1" goto :LAUNCH_CLAUDE
if "!CHOICE!"=="2" goto :LAUNCH_CODEX
if "!CHOICE!"=="3" goto :LAUNCH_AIDER
if "!CHOICE!"=="4" goto :LAUNCH_DEV_AGENT
if "!CHOICE!"=="5" goto :INSTALL_CLAUDE
if "!CHOICE!"=="6" goto :INSTALL_CODEX
if "!CHOICE!"=="7" goto :INSTALL_AIDER
if "!CHOICE!"=="8" goto :CONFIG_KEYS
if "!CHOICE!"=="9" goto :INSTALL_ALL
goto :MENU

:LAUNCH_CLAUDE
if not exist "!NODE_GLOBAL!\node_modules\@anthropic-ai\claude-code" (
    echo Claude Code尚未安装，请先选[5]安装
    pause
    goto :MENU
)
if not defined ANTHROPIC_API_KEY (
    echo 请先配置Anthropic API Key（选[8]）
    echo 注册地址: https://console.anthropic.com
    pause
    goto :MENU
)
echo.
echo 启动 Claude Code CLI...
echo 当前目录将作为工作目录
echo 输入 /help 查看帮助，Ctrl+C退出
echo.
cd /d "%CD%"
"!NODE_GLOBAL!\claude.cmd"
goto :MENU

:LAUNCH_CODEX
if not exist "!NODE_GLOBAL!\node_modules\@openai\codex" (
    echo OpenAI CodeX尚未安装，请先选[6]安装
    pause
    goto :MENU
)
if not defined OPENAI_API_KEY (
    echo 请先配置OpenAI API Key（选[8]）
    pause
    goto :MENU
)
echo.
echo 启动 OpenAI CodeX CLI...
echo.
"!NODE_GLOBAL!\codex.cmd"
goto :MENU

:LAUNCH_AIDER
if not exist "!PYTHON_DIR!\Scripts\aider.exe" if not exist "!PYTHON_DIR!\Scripts\aider.cmd" (
    if not exist "!AIDER_DIR!" (
        echo Aider尚未安装，请先选[7]安装
        pause
        goto :MENU
    )
)
echo.
echo 启动 Aider AI结对编程...
echo 支持DeepSeek免费模型，无需OpenAI/Claude付费密钥
echo.
if defined DEEPSEEK_API_KEY (
    set "AIDER_MODEL=deepseek/deepseek-chat"
    set "DEEPSEEK_API_KEY_ENV=!DEEPSEEK_API_KEY!"
)
if exist "!PYTHON_DIR!\Scripts\aider.cmd" (
    "!PYTHON_DIR!\Scripts\aider.cmd" %*
) else (
    "!PY_EXE!" -m aider %*
)
goto :MENU

:LAUNCH_DEV_AGENT
echo.
echo 启动研发Agent深度编程模式...
echo.
"!PY_EXE!" "!CLAW_ROOT!\ai_unified_bus\agent_scheduler\dev_agent_console.py"
goto :MENU

:INSTALL_CLAUDE
echo.
echo [安装] Claude Code CLI 到U盘...
echo   位置: !NODE_GLOBAL!
echo.
if not exist "!NODE_EXE!" (
    echo ⚠️ Node.js未安装，请先在主菜单选[3]安装运行时
    pause
    goto :MENU
)
call "!NPM_CMD!" install -g @anthropic-ai/claude-code --prefix "!NODE_GLOBAL!"
if exist "!NODE_GLOBAL!\claude.cmd" (
    echo ✅ Claude Code安装成功!
) else (
    echo ⚠️ 安装可能未完成，请检查网络
)
pause
goto :MENU

:INSTALL_CODEX
echo.
echo [安装] OpenAI CodeX CLI 到U盘...
if not exist "!NODE_EXE!" (
    echo ⚠️ Node.js未安装，请先在主菜单选[3]安装运行时
    pause
    goto :MENU
)
call "!NPM_CMD!" install -g @openai/codex --prefix "!NODE_GLOBAL!"
if exist "!NODE_GLOBAL!\codex.cmd" (
    echo ✅ OpenAI CodeX安装成功!
) else (
    echo ⚠️ 安装可能未完成
)
pause
goto :MENU

:INSTALL_AIDER
echo.
echo [安装] Aider AI结对编程到U盘...
if not exist "!PY_EXE!" (
    echo ⚠️ Python未安装，请先在主菜单选[3]安装运行时
    pause
    goto :MENU
)
"!PY_EXE!" -m pip install aider-chat --quiet --target="!PYTHON_DIR!\Lib\site-packages" --cache-dir="!CLAW_ROOT!\cache_pool\pip_cache"
echo ✅ Aider安装完成!
echo   使用DeepSeek免费模型即可，无需付费API
pause
goto :MENU

:INSTALL_ALL
echo.
echo 安装全部AI编程工具...
echo.
call :INSTALL_CLAUDE
call :INSTALL_CODEX
call :INSTALL_AIDER
echo.
echo ✅ 全部工具安装完成!
pause
goto :MENU

:CONFIG_KEYS
cls
echo.
echo  ══════════════════════════════════════
echo   API密钥配置
echo  ══════════════════════════════════════
echo.
echo  [1] Anthropic API Key (Claude Code)
echo      注册: https://console.anthropic.com
echo.
echo  [2] OpenAI API Key (CodeX/GPT-4.1/o3)
echo      注册: https://platform.openai.com
echo.
echo  [3] DeepSeek API Key (免费代码模型)
echo      注册: https://platform.deepseek.com
echo.
echo  [0] 返回
echo.
set /p KEY_C="选择: "
set "KEY_FILE=!CLAW_ROOT!\config_center\api-keys-active.json"
if not exist "!KEY_FILE!" copy "!CLAW_ROOT!\config_center\api-keys-template.json" "!KEY_FILE!" >nul
if "!KEY_C!"=="1" (
    set /p K="请输入Anthropic API Key: "
    powershell -Command "$f='!KEY_FILE!'; $d=Get-Content $f -Raw -Encoding UTF8 | ConvertFrom-Json; if(-not $d){$d=[pscustomobject]@{}}; $d | Add-Member -NotePropertyName anthropic -NotePropertyValue '!K!' -Force; $d | ConvertTo-Json | Set-Content $f -Encoding UTF8"
    echo ✅ 已保存
)
if "!KEY_C!"=="2" (
    set /p K="请输入OpenAI API Key: "
    powershell -Command "$f='!KEY_FILE!'; $d=Get-Content $f -Raw -Encoding UTF8 | ConvertFrom-Json; if(-not $d){$d=[pscustomobject]@{}}; $d | Add-Member -NotePropertyName openai -NotePropertyValue '!K!' -Force; $d | ConvertTo-Json | Set-Content $f -Encoding UTF8"
    echo ✅ 已保存
)
if "!KEY_C!"=="3" (
    set /p K="请输入DeepSeek API Key: "
    powershell -Command "$f='!KEY_FILE!'; $d=Get-Content $f -Raw -Encoding UTF8 | ConvertFrom-Json; if(-not $d){$d=[pscustomobject]@{}}; $d | Add-Member -NotePropertyName deepseek -NotePropertyValue '!K!' -Force; $d | ConvertTo-Json | Set-Content $f -Encoding UTF8"
    echo ✅ 已保存
)
pause
goto :MENU

:EXIT
endlocal
