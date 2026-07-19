@echo off
chcp 65001 >nul 2>&1
setlocal EnableDelayedExpansion
REM ============================================================
REM uClaw - 安装便携Node.js环境到U盘 (Windows)
REM ============================================================

title uClaw - 安装便携Node.js

echo ============================================================
echo  uClaw - 安装便携Node.js到U盘
echo ============================================================
echo.

REM 获取路径
set "U3_CONFIG_DIR=%~dp0..\config\"
if exist "%U3_CONFIG_DIR%env.bat" call "%U3_CONFIG_DIR%env.bat" 2>nul
if not defined U3_ROOT for %%I in ("%~dp0..") do set "U3_ROOT=%%~fI"

set "ARCH=x64"
if "%PROCESSOR_ARCHITECTURE%"=="ARM64" set "ARCH=arm64"

set "NODE_DIR=%U3_ROOT%\node\win-%ARCH%"
set "NODE_VERSION=v22.11.0"
set "NODE_EXE=%NODE_DIR%\node.exe"

if exist "%NODE_EXE%" (
    echo [OK] Node.js已安装:
    "%NODE_EXE%" --version
    goto :EOF
)

echo [下载] Node.js %NODE_VERSION% (win-%ARCH%)...
echo   约30MB，下载到U盘
echo.

set "NODE_URL=https://nodejs.org/dist/%NODE_VERSION%/node-%NODE_VERSION%-win-%ARCH%.zip"
set "TEMP_ZIP=%TEMP%\node-uclaw.zip"

mkdir "%NODE_DIR%" 2>nul
mkdir "%U3_ROOT%\node\npm-cache" 2>nul

REM 下载
where curl >nul 2>&1
if %errorlevel%==0 (
    curl -L --progress-bar -o "%TEMP_ZIP%" "%NODE_URL%"
) else (
    powershell -Command "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri '%NODE_URL%' -OutFile '%TEMP_ZIP%'"
)

if not exist "%TEMP_ZIP%" (
    echo [错误] 下载失败。
    echo 手动安装: 访问 https://nodejs.org 下载LTS版本，解压到 %NODE_DIR%
    goto :EOF
)

echo [解压] 正在解压...
powershell -Command "Expand-Archive -Path '%TEMP_ZIP%' -DestinationPath '%TEMP%\node-tmp-uclaw' -Force"
powershell -Command "Copy-Item -Path '%TEMP%\node-tmp-uclaw\node-%NODE_VERSION%-win-%ARCH%\*' -Destination '%NODE_DIR%\' -Recurse -Force"
rmdir /s /q "%TEMP%\node-tmp-uclaw" 2>nul
del "%TEMP_ZIP%" >nul 2>&1

if exist "%NODE_EXE%" (
    echo [OK] Node.js安装成功!
    "%NODE_EXE%" --version
    "%NODE_DIR%\npm.cmd" --version
) else (
    echo [错误] 解压失败，手动下载: https://nodejs.org/dist/%NODE_VERSION%/node-%NODE_VERSION%-win-%ARCH%.zip
)

echo.
endlocal & (
    set "NODE_EXE=%NODE_EXE%"
    set "PATH=%NODE_DIR%;%PATH%"
)
