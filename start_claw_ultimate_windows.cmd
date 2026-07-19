@echo off
chcp 65001 >nul 2>&1
setlocal EnableDelayedExpansion
title 龙虾U盘全栈AI超级系统 v3.3 WebUI版 - Windows终极一键启动

:: ============================================================
::  U盘龙虾全栈AI超级系统 - Windows终极超级一键脚本
::  功能：全自动识别U盘路径 → 主机零写入隔离 → 双模式选择 →
::        分层启动算力核心→MCP总线→多Agent集群→管控控制台
:: ============================================================

:: ====================== 全自动U盘根目录识别 ======================
for %%a in ("%~dp0") do set "CLAW_ROOT=%%~fa"
if "!CLAW_ROOT:~-1!"=="\" set "CLAW_ROOT=!CLAW_ROOT:~0,-1!"

:: ====================== 全局强制主机隔离（零主机写入）======================
:: 所有临时文件、缓存全部重定向到U盘，绝不写入C盘
set "TEMP=!CLAW_ROOT!\cache_pool\tmp_win"
set "TMP=!CLAW_ROOT!\cache_pool\tmp_win"
set "TMPDIR=!CLAW_ROOT!\cache_pool\tmp_win"
set "NODE_OPTIONS=--cache=!CLAW_ROOT!\cache_pool\node_cache"
set "NPM_CONFIG_CACHE=!CLAW_ROOT!\cache_pool\node_cache"
set "PNPM_STORE=!CLAW_ROOT!\cache_pool\pnpm_offline"
set "OLLAMA_MODELS=!CLAW_ROOT!\models"
set "OLLAMA_CACHE=!CLAW_ROOT!\cache_pool\ollama_cache"
set "PIP_CACHE_DIR=!CLAW_ROOT!\cache_pool\pip_cache"
set "CONDA_PKGS_DIRS=!CLAW_ROOT!\cache_pool\conda_offline"
set "CONDA_ENVS_PATH=!CLAW_ROOT!\venv_pool"
set "HF_HOME=!CLAW_ROOT!\cache_pool\huggingface"
set "TORCH_HOME=!CLAW_ROOT!\cache_pool\torch"
set "PYTHONPYCACHEPREFIX=!CLAW_ROOT!\cache_pool\pycache"
set "PYTHONNOUSERSITE=1"
set "CLAW_AIRGAP=0"

:: 自动创建所有缺失目录
for %%d in (
    "!CLAW_ROOT!\cache_pool\tmp_win"
    "!CLAW_ROOT!\cache_pool\node_cache"
    "!CLAW_ROOT!\cache_pool\pnpm_offline"
    "!CLAW_ROOT!\cache_pool\ollama_cache"
    "!CLAW_ROOT!\cache_pool\pip_cache"
    "!CLAW_ROOT!\cache_pool\conda_offline"
    "!CLAW_ROOT!\cache_pool\litellm_cache"
    "!CLAW_ROOT!\cache_pool\semantic_cache"
    "!CLAW_ROOT!\cache_pool\pycache"
    "!CLAW_ROOT!\cache_pool\huggingface"
    "!CLAW_ROOT!\cache_pool\torch"
    "!CLAW_ROOT!\venv_pool"
    "!CLAW_ROOT!\vector_db"
    "!CLAW_ROOT!\memory_store"
    "!CLAW_ROOT!\logs\windows"
    "!CLAW_ROOT!\models"
    "!CLAW_ROOT!\runtime\win_x64"
) do (
    if not exist %%d mkdir %%d 2>nul
)

:: 加载终极全局配置
if exist "!CLAW_ROOT!\config_center\global_token_ultimate.json" (
    copy "!CLAW_ROOT!\config_center\global_token_ultimate.json" "!CLAW_ROOT!\cache_pool\active_token.json" /y >nul 2>&1
)
if exist "!CLAW_ROOT!\config_center\agent_parallel_config.json" (
    copy "!CLAW_ROOT!\config_center\agent_parallel_config.json" "!CLAW_ROOT!\cache_pool\agent_schedule.json" /y >nul 2>&1
)

:: ====================== 便携运行时检测 ======================
set "PYTHON_DIR=!CLAW_ROOT!\runtime\win_x64\python"
set "PYTHON_EXE=!PYTHON_DIR!\python.exe"
set "NODE_DIR=!CLAW_ROOT!\runtime\win_x64\node"
set "NODE_EXE=!NODE_DIR!\node.exe"
set "OLLAMA_DIR=!CLAW_ROOT!\runtime\win_x64\ollama"
set "OLLAMA_EXE=!OLLAMA_DIR!\ollama.exe"

set "PYTHON_READY=0"
set "NODE_READY=0"
set "OLLAMA_READY=0"

if exist "!PYTHON_EXE!" set "PYTHON_READY=1"
if exist "!NODE_EXE!" set "NODE_READY=1"
if exist "!OLLAMA_EXE!" set "OLLAMA_READY=1"

:: 如果Python未就绪，尝试使用系统Python但锁定到U盘
if "!PYTHON_READY!"=="0" (
    where python >nul 2>&1
    if !errorlevel!==0 (
        for /f "delims=" %%i in ('where python') do (
            set "PYTHON_EXE=%%i"
            set "PYTHON_READY=1"
            goto :py_found
        )
    )
)
:py_found

:: 将便携运行时加入PATH
if "!PYTHON_READY!"=="1" set "PATH=!PYTHON_DIR!;!PYTHON_DIR!\Scripts;%PATH%"
if "!NODE_READY!"=="1" set "PATH=!NODE_DIR!;!NODE_DIR!\node_global;%PATH%"
if "!OLLAMA_READY!"=="1" set "PATH=!OLLAMA_DIR!;%PATH%"

:: 加载API密钥
set "ANTHROPIC_API_KEY="
set "OPENAI_API_KEY="
set "DEEPSEEK_API_KEY="
set "ZHIPUAI_API_KEY="
set "DASHSCOPE_API_KEY="
if exist "!CLAW_ROOT!\config_center\api-keys-active.json" (
    for /f "tokens=* delims=" %%a in ('powershell -NoProfile -Command "$k=Get-Content '!CLAW_ROOT!\config_center\api-keys-active.json' -Raw -Encoding UTF8 | ConvertFrom-Json; if($k.anthropic){Write-Host $k.anthropic}"') do set "ANTHROPIC_API_KEY=%%a"
    for /f "tokens=* delims=" %%a in ('powershell -NoProfile -Command "$k=Get-Content '!CLAW_ROOT!\config_center\api-keys-active.json' -Raw -Encoding UTF8 | ConvertFrom-Json; if($k.openai){Write-Host $k.openai}"') do set "OPENAI_API_KEY=%%a"
    for /f "tokens=* delims=" %%a in ('powershell -NoProfile -Command "$k=Get-Content '!CLAW_ROOT!\config_center\api-keys-active.json' -Raw -Encoding UTF8 | ConvertFrom-Json; if($k.deepseek){Write-Host $k.deepseek}"') do set "DEEPSEEK_API_KEY=%%a"
    for /f "tokens=* delims=" %%a in ('powershell -NoProfile -Command "$k=Get-Content '!CLAW_ROOT!\config_center\api-keys-active.json' -Raw -Encoding UTF8 | ConvertFrom-Json; if($k.zhipuai){Write-Host $k.zhipuai}"') do set "ZHIPUAI_API_KEY=%%a"
    for /f "tokens=* delims=" %%a in ('powershell -NoProfile -Command "$k=Get-Content '!CLAW_ROOT!\config_center\api-keys-active.json' -Raw -Encoding UTF8 | ConvertFrom-Json; if($k.dashscope){Write-Host $k.dashscope}"') do set "DASHSCOPE_API_KEY=%%a"
)

:: ====================== 首次启动/安装检测 ======================
set "INSTALL_MARKER=!CLAW_ROOT!\config_center\.installed"
if not exist "!INSTALL_MARKER!" (
    cls
    echo.
    echo  ╔══════════════════════════════════════════════════════════╗
    echo  ║     🦞 龙虾U盘全栈AI超级系统 v3.2  终极版              ║
    echo  ║                                                          ║
    echo  ║   检测到首次使用，需要初始化运行环境。                   ║
    echo  ║   安装程序将自动下载便携运行时到U盘:                    ║
    echo  ║   - 便携Python（不写系统，约30MB）                      ║
    echo  ║   - LiteLLM/OpenAI等核心依赖                            ║
    echo  ║   - 根据U盘大小可选安装Node.js/Ollama/本地模型          ║
    echo  ║   - 全程不写入主机C盘，拔盘无残留                       ║
    echo  ╚══════════════════════════════════════════════════════════╝
    echo.
    set /p FIRST_RUN="是否现在开始一键全量安装? [Y/n]: "
    if /i "!FIRST_RUN!"=="n" goto :MODE_SELECT
    if /i "!FIRST_RUN!"=="no" goto :MODE_SELECT
    call "!CLAW_ROOT!\scripts\windows\install_all.cmd"
    echo.
    echo 安装完成！继续启动系统...
    timeout /t 2 /nobreak >nul
)

:MODE_SELECT
:: ====================== 模式选择 ======================
cls
echo.
echo  ╔══════════════════════════════════════════════════════════╗
echo  ║           🦞 龙虾U盘全栈AI超级系统 v3.2                 ║
echo  ║              单U盘隔离 · 全离线优先 · 零主机残留         ║
echo  ╠══════════════════════════════════════════════════════════╣
echo  ║  U盘位置: !CLAW_ROOT!
echo  ║  Python: !PYTHON_EXE!
if "!PYTHON_READY!"=="1" (echo  ║  运行时: Python就绪) else (echo  ║  运行时: ⚠️ Python未就绪)
if "!OLLAMA_READY!"=="1" (echo  ║  本地模型: Ollama就绪) else (echo  ║  本地模型: 未安装)
for /f "tokens=3" %%a in ('dir "!CLAW_ROOT!" 2^>nul ^| findstr "个可用字节" ^| findstr /o ".*"') do set "FREE=%%a"
echo  ╠══════════════════════════════════════════════════════════╣
echo  ║  [1] 常规离线模式  (内网可用、外网熔断、默认零扣费)      ║
echo  ║  [2] 涉密断网模式  (全局断网防火墙、纯本地闭环)          ║
echo  ║  [3] 重新安装/修复运行时                                ║
echo  ║  [4] 配置API密钥                                        ║
echo  ║  [5] AI编程工具集 (Claude Code/CodeX/Aider)            ║
echo  ║  [6] 退出                                               ║
echo  ╚══════════════════════════════════════════════════════════╝
echo.
set /p MODE="请选择启动模式 [1-6]: "

if "!MODE!"=="6" goto :EXIT
if "!MODE!"=="5" (
    call "!CLAW_ROOT!\scripts\windows\ai_coding_tools.cmd"
    goto :MODE_SELECT
)
if "!MODE!"=="4" goto :CONFIG_KEYS
if "!MODE!"=="3" (
    call "!CLAW_ROOT!\scripts\windows\install_all.cmd"
    goto :MODE_SELECT
)
if "!MODE!"=="2" (
    set "CLAW_AIRGAP=1"
    echo.
    echo 🔴 正在启用Windows防火墙全局外网阻断...
    netsh advfirewall firewall add rule name="CLAW_USB_BLOCK_OUT" dir=out action=block remoteip=any enable=yes profile=any >nul 2>&1
    netsh advfirewall firewall add rule name="CLAW_USB_ALLOW_LOOP" dir=out action=allow remoteip=127.0.0.1 enable=yes profile=any >nul 2>&1
    echo    外网已完全阻断，仅保留本地回环通信
    echo.
)

:: ====================== 分层全自动启动 ======================
echo ============================================================
echo  🚀 启动全栈AI超级系统...
echo ============================================================
echo.

:: 1/4 启动Ollama本地推理（如果已安装）
if "!OLLAMA_READY!"=="1" (
    echo [1/4] 启动本地离线推理核心(Ollama)...
    start "🦞 Ollama本地模型" /min cmd /c set OLLAMA_MODELS=!CLAW_ROOT!\models ^&^& "!OLLAMA_EXE!" serve
    timeout /t 3 /nobreak >nul
    echo      Ollama已启动 (http://127.0.0.1:11434)
) else (
    echo [1/4] 本地推理核心: 未安装Ollama，使用云端/跳过
)

:: 2/4 启动MCP全域通信总线
echo [2/4] 启动MCP全域通信总线网关...
if "!PYTHON_READY!"=="1" (
    start "🦞 MCP总线网关" /min cmd /c "!PYTHON_EXE!" "!CLAW_ROOT!\ai_unified_bus\mcp_gateway\mcp_server.py"
    timeout /t 3 /nobreak >nul
    echo      MCP网关已启动 (http://127.0.0.1:18789)
) else (
    echo      ⚠️ Python未就绪，MCP网关跳过
)

:: 3/4 启动LiteLLM统一模型网关（如果可用）
echo [3/4] 检测模型网关状态...
timeout /t 1 /nobreak >nul

:: 4/4 启动Hub控制台
echo [4/4] 服务启动完成，加载龙虾统一管控Hub...
echo.
echo ============================================================
echo  ✅ 龙虾全栈超级系统启动就绪！
if "!CLAW_AIRGAP!"=="1" (
    echo  🔴 当前模式: 涉密断网隔离（外网已完全阻断）
) else (
    echo  🟢 当前模式: 常规离线（云端API熔断，仅本地+免费模型）
)
echo  MCP总线: http://127.0.0.1:18789
echo ============================================================
echo.
timeout /t 2 /nobreak >nul

:HUB_MENU
cls
echo.
echo  ╔══════════════════════════════════════════════════════════╗
echo  ║     🦞 龙虾U盘 - 统一管控Hub v3.3 (Web UI增强)         ║
echo  ╠══════════════════════════════════════════════════════════╣
echo  ║  --- 推荐：Web图形界面 ---
echo  ║  [0] 🌐 启动Web UI管理界面（浏览器操作·最推荐）
echo  ║  --- 核心AI对话 ---
echo  ║  [1] 🤖 八大Agent集群控制台（智能路由/多Agent并行）
echo  ║  [2] 💻 研发深度编程控制台（Claude/GPT/CodeX/DeepSeek）
echo  ║  [3] ⚡ 快速对话（直接聊，无Agent路由）
echo  ║  --- AI编程工具 ---
echo  ║  [4] 🧠 Claude Code CLI (Anthropic官方编程助手)
echo  ║  [5] ⚡ OpenAI CodeX CLI (GPT-4.1/o3代码生成)
echo  ║  [6] 🤝 Aider AI结对编程（支持所有模型含免费）
echo  ║  [7] 🔧 AI编程工具集（安装/管理/启动）
echo  ║  --- 模型与配置 ---
echo  ║  [8] 🦙 Ollama本地模型管理（下载/运行本地模型）
echo  ║  [9] 🔑 配置API密钥
echo  ║  [S] 系统状态检查
echo  ║  [Q] 退出系统
echo  ╚══════════════════════════════════════════════════════════╝
echo.
set /p HUB="请选择: "

if /i "!HUB!"=="q" goto :SHUTDOWN
if /i "!HUB!"=="s" goto :SYS_STATUS
if /i "!HUB!"=="0" goto :START_WEBUI
if "!HUB!"=="1" (
    if "!PYTHON_READY!"=="1" (
        "!PYTHON_EXE!" "!CLAW_ROOT!\ai_unified_bus\agent_scheduler\cluster_schedule.py"
    ) else (echo ⚠️ Python未就绪 & pause)
    goto :HUB_MENU
)
if "!HUB!"=="2" (
    if "!PYTHON_READY!"=="1" (
        "!PYTHON_EXE!" "!CLAW_ROOT!\ai_unified_bus\agent_scheduler\dev_agent_console.py"
    ) else (echo ⚠️ Python未就绪 & pause)
    goto :HUB_MENU
)
if "!HUB!"=="3" (
    if "!PYTHON_READY!"=="1" (
        "!PYTHON_EXE!" "!CLAW_ROOT!\U3\bin\quick_chat.py"
    ) else (echo ⚠️ Python未就绪 & pause)
    goto :HUB_MENU
)
if "!HUB!"=="4" (
    if defined ANTHROPIC_API_KEY (
        if exist "!NODE_DIR!\node_global\claude.cmd" (
            cd /d "!CLAW_ROOT!"
            call "!NODE_DIR!\node_global\claude.cmd"
        ) else (
            echo Claude Code尚未安装，正在启动安装...
            call "!CLAW_ROOT!\scripts\windows\ai_coding_tools.cmd"
        )
    ) else (
        echo 请先配置Anthropic API密钥（选[9]）
        pause
    )
    goto :HUB_MENU
)
if "!HUB!"=="5" (
    if defined OPENAI_API_KEY (
        if exist "!NODE_DIR!\node_global\codex.cmd" (
            call "!NODE_DIR!\node_global\codex.cmd"
        ) else (
            echo CodeX尚未安装，正在启动安装...
            call "!CLAW_ROOT!\scripts\windows\ai_coding_tools.cmd"
        )
    ) else (
        echo 请先配置OpenAI API密钥（选[9]）
        pause
    )
    goto :HUB_MENU
)
if "!HUB!"=="6" (
    if exist "!PYTHON_DIR!\Scripts\aider.cmd" (
        "!PYTHON_DIR!\Scripts\aider.cmd"
    ) else if exist "!PYTHON_DIR!\Scripts\aider.exe" (
        "!PYTHON_DIR!\Scripts\aider.exe"
    ) else (
        echo Aider尚未安装，正在启动安装...
        call "!CLAW_ROOT!\scripts\windows\ai_coding_tools.cmd"
    )
    goto :HUB_MENU
)
if "!HUB!"=="7" (
    call "!CLAW_ROOT!\scripts\windows\ai_coding_tools.cmd"
    goto :HUB_MENU
)
if "!HUB!"=="8" (
    if "!OLLAMA_READY!"=="1" (
        echo Ollama已运行在 http://127.0.0.1:11434
        echo 可用命令: ollama list / ollama pull qwen3:8b / ollama run qwen3:8b
        start "🦞 Ollama" cmd /k "!OLLAMA_EXE!"
    ) else (
        echo Ollama未安装。标准版(32GB+)安装包会自动下载Ollama。
        echo 手动下载: https://ollama.com/download/windows
    )
    pause
    goto :HUB_MENU
)
if "!HUB!"=="9" (
    set "KEYS_RETURN=HUB"
    goto :CONFIG_KEYS
)
goto :HUB_MENU

:START_WEBUI
cls
echo.
echo  ╔══════════════════════════════════════════════════════════╗
echo  ║  🌐 启动龙虾U盘 Web UI 管理界面                         ║
echo  ╚══════════════════════════════════════════════════════════╝
echo.
if "!PYTHON_READY!"=="0" (
    echo ⚠️ Python未就绪，请先选[I]安装运行时
    pause
    goto :HUB_MENU
)
echo  正在启动Web UI服务器...
echo  启动后会自动打开浏览器，若未自动打开请手动访问提示的地址
echo.
echo  提示: Web UI运行期间此窗口不要关闭
echo  按 Ctrl+C 可停止Web UI返回Hub
echo.
set "CLAW_ROOT=!CLAW_ROOT!"
start "🦞 Web UI" cmd /k ""!PYTHON_EXE!" "!CLAW_ROOT!\ai_unified_bus\webui\web_server.py""
timeout /t 3 /nobreak >nul
echo.
echo  Web UI已在后台启动，请查看弹出的浏览器窗口
echo  如浏览器未打开，请查看上方新窗口显示的地址
echo.
pause
goto :HUB_MENU

:SYS_STATUS
cls
echo.
echo  ====== 系统状态 ======
echo  U盘: !CLAW_ROOT!
echo  Python: !PYTHON_READY! (!PYTHON_EXE!)
echo  Node.js: !NODE_READY!
echo  Ollama: !OLLAMA_READY!
echo  模式: !CLAW_AIRGAP! (1=断网隔离)
echo  MCP网关: http://127.0.0.1:18789
if "!PYTHON_READY!"=="1" (
    "!PYTHON_EXE!" -c "import urllib.request,json; r=urllib.request.urlopen('http://127.0.0.1:18789/system/info',timeout=3); print(json.dumps(json.loads(r.read()),ensure_ascii=False,indent=2))" 2>nul
)
echo.
pause
goto :HUB_MENU

:SHUTDOWN

:: ====================== 退出恢复 ======================
echo.
echo 正在关闭服务、复原系统...
:: 关闭防火墙规则
if "!CLAW_AIRGAP!"=="1" (
    netsh advfirewall firewall delete rule name="CLAW_USB_BLOCK_OUT" >nul 2>&1
    netsh advfirewall firewall delete rule name="CLAW_USB_ALLOW_LOOP" >nul 2>&1
    echo 网络防火墙规则已复原
)
:: 清理临时文件
del "!CLAW_ROOT!\cache_pool\mcp_gateway.pid" >nul 2>&1
del "!CLAW_ROOT!\cache_pool\agent_scheduler.pid" >nul 2>&1
echo 拔盘无残留，再见！
timeout /t 2 /nobreak >nul
goto :EOF

:CONFIG_KEYS
cls
echo.
echo  ══════════════════════════════════════════
echo   API密钥配置
echo  ══════════════════════════════════════════
echo.
echo  --- 免费模型（推荐配置）---
echo  [1] 智谱AI GLM-4-Flash  (完全免费！)
echo      注册: https://open.bigmodel.cn
echo.
echo  [2] 阿里通义千问        (有免费额度)
echo      注册: https://dashscope.aliyuncs.com
echo.
echo  [3] DeepSeek            (低价代码模型，$0.14/百万token)
echo      注册: https://platform.deepseek.com
echo.
echo  --- AI编程工具（Claude Code/CodeX）---
echo  [4] Anthropic Claude    (Claude Code CLI)
echo      注册: https://console.anthropic.com
echo.
echo  [5] OpenAI              (CodeX/GPT-4.1/o3)
echo      注册: https://platform.openai.com
echo.
echo  [0] 返回
echo.
set /p KEY_CHOICE="选择提供商: "

set "KEY_FILE=!CLAW_ROOT!\config_center\api-keys-active.json"
if not exist "!KEY_FILE!" copy "!CLAW_ROOT!\config_center\api-keys-template.json" "!KEY_FILE!" >nul 2>&1
if not exist "!KEY_FILE!" powershell -Command "'{}' | Set-Content '!KEY_FILE!' -Encoding UTF8"

if "!KEY_CHOICE!"=="1" (
    set /p ZHIPU_KEY="请输入智谱API Key: "
    powershell -Command "$f='!KEY_FILE!'; $d=Get-Content $f -Raw -Encoding UTF8 | ConvertFrom-Json; if(-not $d){$d=[pscustomobject]@{}}; $d | Add-Member -NotePropertyName zhipuai -NotePropertyValue '!ZHIPU_KEY!' -Force; $d | ConvertTo-Json | Set-Content $f -Encoding UTF8"
    echo ✅ 智谱API Key已保存
)
if "!KEY_CHOICE!"=="2" (
    set /p DASHSCOPE_KEY="请输入通义API Key: "
    powershell -Command "$f='!KEY_FILE!'; $d=Get-Content $f -Raw -Encoding UTF8 | ConvertFrom-Json; if(-not $d){$d=[pscustomobject]@{}}; $d | Add-Member -NotePropertyName dashscope -NotePropertyValue '!DASHSCOPE_KEY!' -Force; $d | ConvertTo-Json | Set-Content $f -Encoding UTF8"
    echo ✅ 通义API Key已保存
)
if "!KEY_CHOICE!"=="3" (
    set /p DEEPSEEK_KEY="请输入DeepSeek API Key: "
    powershell -Command "$f='!KEY_FILE!'; $d=Get-Content $f -Raw -Encoding UTF8 | ConvertFrom-Json; if(-not $d){$d=[pscustomobject]@{}}; $d | Add-Member -NotePropertyName deepseek -NotePropertyValue '!DEEPSEEK_KEY!' -Force; $d | ConvertTo-Json | Set-Content $f -Encoding UTF8"
    echo ✅ DeepSeek API Key已保存
)
if "!KEY_CHOICE!"=="4" (
    set /p ANTHROPIC_KEY="请输入Anthropic API Key: "
    powershell -Command "$f='!KEY_FILE!'; $d=Get-Content $f -Raw -Encoding UTF8 | ConvertFrom-Json; if(-not $d){$d=[pscustomobject]@{}}; $d | Add-Member -NotePropertyName anthropic -NotePropertyValue '!ANTHROPIC_KEY!' -Force; $d | ConvertTo-Json | Set-Content $f -Encoding UTF8"
    echo ✅ Anthropic API Key已保存（Claude Code可用）
)
if "!KEY_CHOICE!"=="5" (
    set /p OPENAI_KEY="请输入OpenAI API Key: "
    powershell -Command "$f='!KEY_FILE!'; $d=Get-Content $f -Raw -Encoding UTF8 | ConvertFrom-Json; if(-not $d){$d=[pscustomobject]@{}}; $d | Add-Member -NotePropertyName openai -NotePropertyValue '!OPENAI_KEY!' -Force; $d | ConvertTo-Json | Set-Content $f -Encoding UTF8"
    echo ✅ OpenAI API Key已保存（CodeX/GPT可用）
)
echo.
timeout /t 2 /nobreak >nul
if "!KEYS_RETURN!"=="HUB" (
    set "KEYS_RETURN="
    goto :HUB_MENU
)
goto :MODE_SELECT

:EXIT
echo.
echo 再见！
endlocal
