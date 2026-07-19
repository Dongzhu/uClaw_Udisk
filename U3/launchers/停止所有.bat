@echo off
REM ============================================================
REM uClaw - 一键停止所有服务 (Windows)
REM ============================================================
call "%~dp0..\config\env.bat"

echo === 停止 uClaw 所有服务 ===
echo.

taskkill /F /IM litellm* /T 2>nul && echo [OK] LiteLLM代理已停止
taskkill /F /IM ollama* /T 2>nul && echo [OK] Ollama已停止
taskkill /F /FI "WINDOWTITLE eq OpenClaw*" /T 2>nul && echo [OK] OpenClaw已停止
taskkill /F /FI "WINDOWTITLE eq LiteLLM*" /T 2>nul

echo.
echo 所有服务已停止
pause
