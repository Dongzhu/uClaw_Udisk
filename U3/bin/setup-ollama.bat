@echo off
chcp 65001 >nul 2>&1
setlocal
REM ============================================================
REM uClaw - 下载并安装便携版Ollama到U盘
REM 完全离线运行本地大模型，零Token消耗
REM ============================================================

set "SILENT=0"
if "%1"=="--silent" set "SILENT=1"

title uClaw - 安装Ollama本地模型运行时

if "%SILENT%"=="0" (
    echo ============================================================
    echo  uClaw - 安装Ollama本地模型运行时
    echo ============================================================
    echo.
)

REM 获取路径
set "U3_CONFIG_DIR=%~dp0..\config\"
call "%U3_CONFIG_DIR%env.bat" 2>nul

if not defined U3_ROOT (
    for %%I in ("%~dp0..") do set "U3_ROOT=%%~fI"
)

set "ARCH=x64"
if "%PROCESSOR_ARCHITECTURE%"=="ARM64" set "ARCH=arm64"

set "OLLAMA_DIR=%U3_ROOT%\bin\ollama"
set "OLLAMA_EXE=%OLLAMA_DIR%\ollama.exe"
set "OLLAMA_VERSION=v0.6.5"

if exist "%OLLAMA_EXE%" (
    if "%SILENT%"=="0" (
        echo [OK] Ollama已安装:
        "%OLLAMA_EXE%" --version
    )
    goto :EOF
)

if "%SILENT%"=="0" (
    echo [下载] Ollama %OLLAMA_VERSION% Windows (%ARCH%)...
    echo   下载到: %OLLAMA_DIR%
    echo.
)

mkdir "%OLLAMA_DIR%" 2>nul

set "OLLAMA_URL=https://github.com/ollama/ollama/releases/download/%OLLAMA_VERSION%/ollama-windows-%ARCH%.zip"
set "TEMP_ZIP=%TEMP%\ollama-uclaw.zip"

REM 下载
where curl >nul 2>&1
if %errorlevel%==0 (
    curl -L --progress-bar -o "%TEMP_ZIP%" "%OLLAMA_URL%"
) else (
    powershell -Command "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri '%OLLAMA_URL%' -OutFile '%TEMP_ZIP%'"
)

if not exist "%TEMP_ZIP%" (
    if "%SILENT%"=="0" (
        echo [错误] 下载失败。请手动下载:
        echo   URL: %OLLAMA_URL%
        echo   解压到: %OLLAMA_DIR%
        echo   确保 ollama.exe 在 %OLLAMA_EXE%
    )
    goto :EOF
)

if "%SILENT%"=="0" echo [解压] 正在解压...
powershell -Command "Expand-Archive -Path '%TEMP_ZIP%' -DestinationPath '%OLLAMA_DIR%' -Force"

REM 解压后可能在子目录，检查并移动
if not exist "%OLLAMA_EXE%" (
    for /d %%d in ("%OLLAMA_DIR%\*") do (
        if exist "%%d\ollama.exe" (
            copy "%%d\*.exe" "%OLLAMA_DIR%\" >nul 2>&1
            copy "%%d\*.dll" "%OLLAMA_DIR%\" >nul 2>&1
        )
    )
)

del "%TEMP_ZIP%" >nul 2>&1

if exist "%OLLAMA_EXE%" (
    if "%SILENT%"=="0" (
        echo [OK] Ollama安装成功!
        "%OLLAMA_EXE%" --version
        echo.
        echo 模型存储位置: %U3_ROOT%\ai\models\gguf
        echo 使用方法: 从主菜单选择[3]启动Ollama，或选择[10]下载模型
    )
) else (
    if "%SILENT%"=="0" (
        echo [错误] 安装失败。手动安装:
        echo   1. 访问 https://ollama.com/download/windows
        echo   2. 下载Ollama Windows版
        echo   3. 安装后复制安装目录内容到 %OLLAMA_DIR%
    )
)

if "%SILENT%"=="0" echo.
endlocal
