#!/bin/bash
# ============================================================
# uClaw - 安装便携Python环境 (Linux/macOS)
# 使用 python-build-standalone (Astral)
# ============================================================
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
source "$SCRIPT_DIR/../config/env.sh"

echo "=== 安装便携Python环境 ==="
echo ""

OS_TYPE=$(uname -s | tr '[:upper:]' '[:lower:]')
case "$OS_TYPE" in
    linux*)  OS="linux" ;;
    darwin*) OS="mac" ;;
    *)       echo "不支持的OS: $OS_TYPE"; exit 1 ;;
esac

ARCH=$(uname -m)
case "$ARCH" in
    x86_64|amd64) ARCH="x86_64" ;;
    aarch64|arm64) ARCH="aarch64" ;;
    loongarch64) ARCH="loongarch64" ;;
    *) echo "注意: 架构 $ARCH 可能不受python-build-standalone支持"; ARCH="x86_64" ;;
esac

TRIPLE="${OS/osx/apple-darwin}"
if [ "$OS" = "linux" ]; then
    TRIPLE="unknown-linux-gnu"
elif [ "$OS" = "mac" ]; then
    TRIPLE="apple-darwin"
fi

PY_DIR="$U3_ROOT/python/$OS-$(echo $ARCH | sed 's/x86_64/x64/;s/aarch64/arm64/')"
PY_VERSION="3.12.7"
PB_REL="https://github.com/astral-sh/python-build-standalone/releases/download/20241002"

if [ -x "$PY_DIR/bin/python3" ]; then
    echo "[OK] Python便携环境已存在: $PY_DIR"
    "$PY_DIR/bin/python3" --version
else
    echo "[下载] python-build-standalone $PY_VERSION ($OS-$ARCH)..."
    
    if [ "$OS" = "mac" ] && [ "$ARCH" = "aarch64" ]; then
        URL="$PB_REL/cpython-$PY_VERSION+20241002-aarch64-apple-darwin-install_only.tar.gz"
    elif [ "$OS" = "mac" ] && [ "$ARCH" = "x86_64" ]; then
        URL="$PB_REL/cpython-$PY_VERSION+20241002-x86_64-apple-darwin-install_only.tar.gz"
    elif [ "$OS" = "linux" ] && [ "$ARCH" = "x86_64" ]; then
        URL="$PB_REL/cpython-$PY_VERSION+20241002-x86_64-unknown-linux-gnu-install_only.tar.gz"
    elif [ "$OS" = "linux" ] && [ "$ARCH" = "aarch64" ]; then
        URL="$PB_REL/cpython-$PY_VERSION+20241002-aarch64-unknown-linux-gnu-install_only.tar.gz"
    elif [ "$OS" = "linux" ] && [ "$ARCH" = "loongarch64" ]; then
        # LoongArch为实验性支持，尝试使用系统python
        echo "[提示] LoongArch架构python-build-standalone为实验性支持"
        echo "将尝试使用系统python3..."
        if command -v python3 &>/dev/null; then
            mkdir -p "$PY_DIR/bin"
            ln -sf $(which python3) "$PY_DIR/bin/python3" 2>/dev/null || true
            echo "[OK] 链接系统python3"
        fi
    fi
    
    if [ -n "$URL" ]; then
        mkdir -p "$PY_DIR"
        curl -L -o /tmp/python-standalone.tar.gz "$URL"
        echo "[解压] 正在解压..."
        tar -xzf /tmp/python-standalone.tar.gz -C "$PY_DIR" --strip-components=1
        rm -f /tmp/python-standalone.tar.gz
    fi
    
    if [ -x "$PY_DIR/bin/python3" ]; then
        echo "[OK] Python安装成功"
        "$PY_DIR/bin/python3" --version
    else
        echo "[错误] Python安装失败，请手动访问:"
        echo "  https://github.com/astral-sh/python-build-standalone/releases"
        exit 1
    fi
fi

echo ""
echo "=== 安装必要的Python包 ==="
PIP="$PY_DIR/bin/pip3"
[ ! -x "$PIP" ] && PIP="$PY_DIR/bin/pip"

"$PY_DIR/bin/python3" -m pip install --upgrade pip --quiet 2>/dev/null || true
echo "[安装] litellm[proxy]..."
"$PY_DIR/bin/python3" -m pip install litellm[proxy] --quiet
echo "[安装] uv (快速包管理器)..."
"$PY_DIR/bin/python3" -m pip install uv --quiet
echo "[安装] 国产模型SDK..."
"$PY_DIR/bin/python3" -m pip install dashscope openai zhipuai anthropic --quiet

echo ""
echo "[OK] Python环境配置完成!"
