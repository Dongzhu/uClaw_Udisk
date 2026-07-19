@echo off
REM ============================================================
REM uClaw - 一键启动所有服务 (Windows)
REM 启动顺序: Ollama(可选) → LiteLLM代理 → Dashboard
REM ============================================================
call "%~dp0..\config\env.bat"

echo === uClaw 一键启动 ===
echo.

REM 加载API密钥(如果存在)
if exist "%U3_ROOT%\config\api-keys.bat" call "%U3_ROOT%\config\api-keys.bat"

REM 检查Python
if not defined PYTHON (
    echo [错误] Python未就绪，请先运行 START-HERE.bat 选择[1]初始化
    pause
    exit /b 1
)

REM 启动LiteLLM代理
echo [1/3] 启动LiteLLM统一代理...
start "LiteLLM Proxy" /min cmd /c "%PYTHON% -m litellm --config \"%LITELLM_CONFIG%\" --port %LITELLM_PORT% --host %LITELLM_HOST%"
echo   代理地址: http://%LITELLM_HOST%:%LITELLM_PORT%
timeout /t 3 /nobreak >nul

REM 检查代理是否启动
powershell -Command "try { Invoke-WebRequest -Uri 'http://%LITELLM_HOST%:%LITELLM_PORT%/health' -UseBasicParsing -TimeoutSec 5 | Out-Null; Write-Host '  [OK] LiteLLM代理运行中' -ForegroundColor Green } catch { Write-Host '  [!!] LiteLLM代理可能未启动' -ForegroundColor Yellow }"

echo.
echo [2/3] 环境信息:
echo   Python: 
%PYTHON% --version 2>&1
echo   Node:
where node >nul 2>&1 && node --version || echo   未安装(OpenClaw需要)
echo.

echo [3/3] 服务状态面板:
echo   LiteLLM Dashboard: http://%LITELLM_HOST%:%LITELLM_PORT%
echo   Open WebUI:        http://127.0.0.1:8080  (需Docker启动)
echo.

REM 打开Dashboard
start http://%LITELLM_HOST%:%LITELLM_PORT%

echo === 启动完成 ===
echo 提示: 关闭此窗口不会停止后台服务
echo 停止服务: 关闭LiteLLM Proxy窗口即可
echo.
pause
