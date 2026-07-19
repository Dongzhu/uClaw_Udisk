@echo off
chcp 65001 >nul 2>&1
setlocal
REM ============================================================
REM uClaw - 安装便携Python环境到U盘 (Windows)
REM 使用 python-build-standalone (Astral)
REM 所有pip包也安装到U盘，不污染宿主系统
REM ============================================================

title uClaw - 安装便携Python环境

echo ============================================================
echo  uClaw - 安装便携Python环境到U盘
echo ============================================================
echo.

REM 检测架构
set "ARCH=x64"
if "%PROCESSOR_ARCHITECTURE%"=="ARM64" set "ARCH=arm64"
echo [检测] 系统架构: %ARCH%

REM 获取U3根目录
set "U3_CONFIG_DIR=%~dp0..\config\"
if exist "%U3_CONFIG_DIR%env.bat" (
    call "%U3_CONFIG_DIR%env.bat" 2>nul
)
if not defined U3_ROOT (
    for %%I in ("%~dp0..") do set "U3_ROOT=%%~fI"
)

set "PY_DIR=%U3_ROOT%\python\win-%ARCH%"
set "PY_VERSION=3.12.7"
set "PY_EXE=%PY_DIR%\python.exe"

if exist "%PY_EXE%" (
    echo [OK] Python便携环境已存在:
    "%PY_EXE%" --version
    goto :INSTALL_PACKAGES
)

echo [下载] python-build-standalone %PY_VERSION% (win-%ARCH%)...
echo   这是一个独立Python环境，约30MB，完全安装到U盘
echo.

set "PY_URL=https://github.com/astral-sh/python-build-standalone/releases/download/20241002/cpython-%PY_VERSION%+20241002-%ARCH%-pc-windows-msvc-shared-install_only.tar.gz"
set "TEMP_TGZ=%TEMP%\python-uclaw.tar.gz"

mkdir "%PY_DIR%" 2>nul

REM 下载Python
where curl >nul 2>&1
if %errorlevel%==0 (
    curl -L --progress-bar -o "%TEMP_TGZ%" "%PY_URL%"
) else (
    powershell -Command "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri '%PY_URL%' -OutFile '%TEMP_TGZ%'"
)

if not exist "%TEMP_TGZ%" (
    echo [错误] 下载失败。尝试使用系统Python...
    where python >nul 2>&1
    if %errorlevel%==0 (
        echo [OK] 使用系统Python
        for /f "delims=" %%p in ('where python') do set "SYS_PY=%%p" & goto :SYS_PYTHON
    )
    echo [错误] 系统也没有Python。请手动下载:
    echo   URL: %PY_URL%
    echo   解压到: %PY_DIR%
    echo   确保 python.exe 在 %PY_EXE%
    goto :EOF
)

:SYS_PYTHON
echo [解压] 正在解压Python...
powershell -Command "tar -xzf '%TEMP_TGZ%' -C '%PY_DIR%' --strip-components=1"
del "%TEMP_TGZ%" >nul 2>&1

if not exist "%PY_EXE%" (
    REM 可能解压到了子目录
    for /d %%d in ("%PY_DIR%\python*") do (
        if exist "%%d\python.exe" (
            copy "%%d\*" "%PY_DIR%\" /E /Y >nul 2>&1
        )
    )
)

if exist "%PY_EXE%" (
    echo [OK] Python安装成功!
    "%PY_EXE%" --version
) else (
    echo [错误] Python安装失败
    goto :EOF
)

:INSTALL_PACKAGES
echo.
echo [配置] pip包安装到U盘(不影响系统)...
"%PY_EXE%" -m pip install --upgrade pip --quiet --no-warn-script-location 2>nul

REM 设置pip安装目标到U盘
set "PYTHONPATH=%PY_DIR%\Lib\site-packages"
set "PIP_TARGET=%PY_DIR%\Lib\site-packages"

echo [安装] openai (API客户端)
"%PY_EXE%" -m pip install openai --quiet --no-warn-script-location --target="%PIP_TARGET%" 2>nul

echo [安装] litellm[proxy] (统一模型网关，含缓存)
"%PY_EXE%" -m pip install "litellm[proxy]" --quiet --no-warn-script-location --target="%PIP_TARGET%" 2>nul

echo [安装] pyyaml httpx (工具库)
"%PY_EXE%" -m pip install pyyaml httpx --quiet --no-warn-script-location --target="%PIP_TARGET%" 2>nul

echo [安装] 国产模型SDK (dashscope/zhipuai/anthropic)
"%PY_EXE%" -m pip install dashscope zhipuai anthropic --quiet --no-warn-script-location --target="%PIP_TARGET%" 2>nul

echo.
echo [OK] Python环境配置完成!
echo   Python路径: %PY_EXE%
echo   包安装路径: %PIP_TARGET%
echo.
endlocal & (
    set "PYTHON=%PY_EXE%"
    set "PATH=%PY_DIR%;%PY_DIR%\Scripts;%PATH%"
    set "PYTHONPATH=%PIP_TARGET%"
)
