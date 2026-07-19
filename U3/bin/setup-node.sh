#!/bin/bash
# ============================================================
# uClaw - 安装便携Node.js环境 (Linux/macOS)
# ============================================================
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
source "$SCRIPT_DIR/../config/env.sh"

echo "=== 安装便携Node.js环境 ==="
echo ""

OS=$(uname -s | tr '[:upper:]' '[:lower:]')
case "$OS" in
    linux*)  OS="linux" ;;
    darwin*) OS="darwin" ;;
    *)       echo "不支持的OS"; exit 1 ;;
esac

ARCH=$(uname -m)
case "$ARCH" in
    x86_64|amd64) ARCH="x64" ;;
    aarch64|arm64) ARCH="arm64" ;;
    loongarch64) ARCH="loong64" ;;
    *) ARCH="x64" ;;
esac

NODE_DIR="$U3_ROOT/node/$(echo $OS | sed 's/darwin/mac/;s/linux/linux/')-$ARCH"
NODE_VERSION="v22.11.0"

if [ -x "$NODE_DIR/bin/node" ] || [ -x "$NODE_DIR/node" ]; then
    echo "[OK] Node.js便携环境已存在: $NODE_DIR"
    [ -x "$NODE_DIR/bin/node" ] && "$NODE_DIR/bin/node" --version || "$NODE_DIR/node" --version
    exit 0
fi

echo "[下载] Node.js $NODE_VERSION ($OS-$ARCH)..."

if [ "$OS" = "darwin" ]; then
    if [ "$ARCH" = "arm64" ]; then
        URL="https://nodejs.org/dist/$NODE_VERSION/node-$NODE_VERSION-darwin-arm64.tar.gz"
    else
        URL="https://nodejs.org/dist/$NODE_VERSION/node-$NODE_VERSION-darwin-x64.tar.gz"
    fi
else
    URL="https://nodejs.org/dist/$NODE_VERSION/node-$NODE_VERSION-linux-$ARCH.tar.gz"
fi

mkdir -p "$NODE_DIR"
curl -L -o /tmp/node.tar.gz "$URL"
echo "[解压] 正在解压..."
tar -xzf /tmp/node.tar.gz -C /tmp/
TMP_DIR=$(ls -d /tmp/node-$NODE_VERSION-*/ 2>/dev/null | head -1)
if [ -n "$TMP_DIR" ]; then
    cp -a "$TMP_DIR"* "$NODE_DIR/"
    rm -rf "$TMP_DIR"
fi
rm -f /tmp/node.tar.gz

if [ -x "$NODE_DIR/bin/node" ]; then
    echo "[OK] Node.js安装成功"
    "$NODE_DIR/bin/node" --version
    "$NODE_DIR/bin/npm" --version
else
    echo "[错误] Node.js安装失败，请手动下载:"
    echo "  https://nodejs.org/dist/$NODE_VERSION/"
    exit 1
fi

echo ""
echo "[OK] Node.js环境配置完成!"
