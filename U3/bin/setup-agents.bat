@echo off
chcp 65001 >nul 2>&1
setlocal EnableDelayedExpansion
REM ============================================================
REM uClaw - 初始化Agent框架和MCP工具
REM 安装必要依赖到U盘，不依赖宿主系统
REM ============================================================

title uClaw - 初始化Agent框架

echo ============================================================
echo  uClaw v3.1 - 初始化Agent框架和MCP工具
echo ============================================================
echo.

REM 获取路径
set "U3_CONFIG_DIR=%~dp0..\config\"
if exist "%U3_CONFIG_DIR%env.bat" call "%U3_CONFIG_DIR%env.bat" 2>nul
if not defined U3_ROOT for %%I in ("%~dp0..") do set "U3_ROOT=%%~fI"

set "ARCH=x64"
if "%PROCESSOR_ARCHITECTURE%"=="ARM64" set "ARCH=arm64"
set "PY_DIR=%U3_ROOT%\python\win-%ARCH%"
set "NODE_DIR=%U3_ROOT%\node\win-%ARCH%"

set "PYTHON=%PY_DIR%\python.exe"
if not exist "%PYTHON%" where python >nul 2>&1 && set "PYTHON=python"

echo --- 检查环境 ---
if defined PYTHON (
    echo [OK] Python: %PYTHON%
) else (
    echo [错误] 未找到Python，请先运行 setup-python.bat
    goto :EOF
)
echo.

REM 创建必要目录
echo [初始化] 创建数据目录...
mkdir "%U3_ROOT%\data" 2>nul
mkdir "%U3_ROOT%\data\memory" 2>nul
mkdir "%U3_ROOT%\data\databases" 2>nul
mkdir "%U3_ROOT%\data\images" 2>nul
mkdir "%U3_ROOT%\data\temp" 2>nul
mkdir "%U3_ROOT%\data\browser" 2>nul
mkdir "%U3_ROOT%\data\repos" 2>nul
mkdir "%U3_ROOT%\workspace" 2>nul
mkdir "%U3_ROOT%\ai\cache\litellm" 2>nul
mkdir "%U3_ROOT%\ai\models\gguf" 2>nul
echo [OK] 数据目录创建完成
echo.

REM 安装Python Agent依赖
echo [安装] Python Agent依赖...
set "SITE_PACKAGES=%PY_DIR%\Lib\site-packages"
if exist "%PYTHON%" (
    if not defined PYTHONPATH set "PYTHONPATH=%SITE_PACKAGES%"
    
    REM 核心依赖
    "%PYTHON%" -m pip install openai pyyaml httpx litellm[proxy] --quiet --no-warn-script-location --target="%SITE_PACKAGES%" 2>nul
    echo [OK] 核心依赖(litellm/openai/...)
    
    REM 国产模型SDK
    "%PYTHON%" -m pip install dashscope zhipuai anthropic --quiet --no-warn-script-location --target="%SITE_PACKAGES%" 2>nul
    echo [OK] 国产模型SDK(dashscope/zhipuai/anthropic)
)
echo.

REM Node.js MCP工具预安装（如果Node已安装）
if exist "%NODE_DIR%\npm.cmd" (
    set "NPM=%NODE_DIR%\npm.cmd"
    set "NPM_CONFIG_PREFIX=%NODE_DIR%"
    set "NPM_CONFIG_CACHE=%U3_ROOT%\node\npm-cache"
    mkdir "%U3_ROOT%\node\npm-cache" 2>nul
    
    echo [安装] 核心MCP工具到U盘...
    echo   (这可能需要几分钟，首次使用时也会自动安装)
    echo.
    
    echo   - @modelcontextprotocol/server-filesystem
    call "!NPM!" install -g @modelcontextprotocol/server-filesystem --no-audit --no-fund 2>nul
    
    echo   - @modelcontextprotocol/server-memory
    call "!NPM!" install -g @modelcontextprotocol/server-memory --no-audit --no-fund 2>nul
    
    echo   - @modelcontextprotocol/server-fetch
    call "!NPM!" install -g @modelcontextprotocol/server-fetch --no-audit --no-fund 2>nul
    
    echo [OK] MCP核心工具预安装完成
) else (
    echo [提示] Node.js未安装，MCP工具将在首次使用时按需自动下载
)
echo.

REM 生成默认.env配置
echo [配置] 生成默认环境配置...
if not exist "%U3_ROOT%\config\.env" (
    echo # uClaw v3.1 环境变量 > "%U3_ROOT%\config\.env"
    echo OPENAI_API_BASE=http://127.0.0.1:40911 >> "%U3_ROOT%\config\.env"
    echo OPENAI_API_KEY=uclaw-portable-key >> "%U3_ROOT%\config\.env"
    echo LITELLM_MASTER_KEY=uclaw-portable-key >> "%U3_ROOT%\config\.env"
    echo HF_HOME=%U3_ROOT:\=/%/ai/models/hub >> "%U3_ROOT%\config\.env"
    echo OLLAMA_MODELS=%U3_ROOT:\=/%/ai/models/gguf >> "%U3_ROOT%\config\.env"
    echo LITELLM_CACHE_DIR=%U3_ROOT:\=/%/ai/cache/litellm >> "%U3_ROOT%\config\.env"
    echo [OK] .env配置已生成
) else (
    echo [OK] .env已存在，保留
)
echo.

REM 生成默认api-keys.bat（如果不存在）
if not exist "%U3_ROOT%\config\api-keys.bat" (
    echo @echo off > "%U3_ROOT%\config\api-keys.bat"
    echo REM uClaw API密钥配置 - 填入密钥即可使用 >> "%U3_ROOT%\config\api-keys.bat"
    echo. >> "%U3_ROOT%\config\api-keys.bat"
    echo REM ==== 免费模型(推荐先配置其中一个即可) ==== >> "%U3_ROOT%\config\api-keys.bat"
    echo REM 智谱GLM-4-Flash完全免费: https://open.bigmodel.cn >> "%U3_ROOT%\config\api-keys.bat"
    echo set "ZHIPUAI_API_KEY=" >> "%U3_ROOT%\config\api-keys.bat"
    echo REM 阿里通义qwen-flash免费100万/月: https://dashscope.console.aliyun.com >> "%U3_ROOT%\config\api-keys.bat"
    echo set "DASHSCOPE_API_KEY=" >> "%U3_ROOT%\config\api-keys.bat"
    echo. >> "%U3_ROOT%\config\api-keys.bat"
    echo REM ==== 旗舰模型(可选) ==== >> "%U3_ROOT%\config\api-keys.bat"
    echo set "ANTHROPIC_API_KEY=" >> "%U3_ROOT%\config\api-keys.bat"
    echo set "OPENAI_API_KEY=" >> "%U3_ROOT%\config\api-keys.bat"
    echo set "GOOGLE_API_KEY=" >> "%U3_ROOT%\config\api-keys.bat"
    echo set "DEEPSEEK_API_KEY=" >> "%U3_ROOT%\config\api-keys.bat"
    echo set "XAI_API_KEY=" >> "%U3_ROOT%\config\api-keys.bat"
    echo set "MOONSHOT_API_KEY=" >> "%U3_ROOT%\config\api-keys.bat"
    echo. >> "%U3_ROOT%\config\api-keys.bat"
    echo REM ==== MCP工具(可选) ==== >> "%U3_ROOT%\config\api-keys.bat"
    echo set "GITHUB_TOKEN=" >> "%U3_ROOT%\config\api-keys.bat"
    echo set "BRAVE_API_KEY=" >> "%U3_ROOT%\config\api-keys.bat"
    echo set "TAVILY_API_KEY=" >> "%U3_ROOT%\config\api-keys.bat"
    echo set "TUSHARE_TOKEN=" >> "%U3_ROOT%\config\api-keys.bat"
    echo [OK] api-keys.bat模板已生成
) else (
    echo [OK] api-keys.bat已存在，保留
)
echo.

REM 生成安装标记
echo %date% %time% > "%U3_ROOT%\config\.installed"
echo v3.1 >> "%U3_ROOT%\config\.installed"

echo ============================================================
echo  Agent框架初始化完成!
echo ============================================================
echo.
echo  接下来:
echo   1. 编辑 U3\config\api-keys.bat 填入API密钥(免费的即可)
echo   2. 从主菜单选择[2]启动LiteLLM网关
echo   3. 选择[5]进入多Agent控制台开始使用
echo.
pause
endlocal
