#!/bin/bash
# ============================================================
# uClaw - 安装Ollama本地模型服务 (Linux/macOS)
# ============================================================
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
source "$SCRIPT_DIR/../config/env.sh"

echo "=== 安装 Ollama 本地模型服务 ==="
echo ""

OLLAMA_DIR="$U3_ROOT/bin/ollama"

if [ -x "$OLLAMA_DIR/ollama" ]; then
    echo "[OK] Ollama已安装: $OLLAMA_DIR"
    "$OLLAMA_DIR/ollama" --version
else
    echo "[安装] Ollama..."
    mkdir -p "$OLLAMA_DIR"
    
    OS=$(uname -s)
    ARCH=$(uname -m)
    
    if [ "$OS" = "Darwin" ]; then
        if [ "$ARCH" = "arm64" ]; then
            URL="https://ollama.com/download/ollama-darwin-arm64.tgz"
        else
            URL="https://ollama.com/download/ollama-darwin-amd64.tgz"
        fi
    else
        URL="https://ollama.com/download/ollama-linux-amd64.tgz"
        [ "$ARCH" = "aarch64" ] && URL="https://ollama.com/download/ollama-linux-arm64.tgz"
    fi
    
    curl -L -o /tmp/ollama.tgz "$URL"
    tar -xzf /tmp/ollama.tgz -C "$OLLAMA_DIR"
    chmod +x "$OLLAMA_DIR/ollama" 2>/dev/null || true
    # Ollama官方安装包可能解压到bin/ollama
    if [ -f "$OLLAMA_DIR/bin/ollama" ]; then
        cp "$OLLAMA_DIR/bin/ollama" "$OLLAMA_DIR/ollama"
    fi
    rm -f /tmp/ollama.tgz
    
    if [ -x "$OLLAMA_DIR/ollama" ]; then
        echo "[OK] Ollama安装成功"
        "$OLLAMA_DIR/ollama" --version
    else
        echo "[提示] 自动安装失败，请访问 https://ollama.com/download 手动下载"
        exit 1
    fi
fi

echo ""
echo "=== 拉取推荐本地模型 ==="
echo ""
echo "推荐模型:"
echo "  1) qwen2.5:7b  - 通义千问7B，中文优秀 (~4.7GB)"
echo "  2) qwen2.5:3b  - 通义千问3B，轻量 (~2.0GB)"
echo "  3) deepseek-r1:7b - DeepSeek推理 (~4.7GB)"
echo "  4) llama3.1:8b - Llama 3.1 (~4.7GB)"
echo "  0) 跳过"
echo ""
read -p "选择 [0-4]: " MC

export OLLAMA_MODELS="$U3_ROOT/ai/models/gguf"

case $MC in
    1)
        "$OLLAMA_DIR/ollama" serve &
        sleep 3
        "$OLLAMA_DIR/ollama" pull qwen2.5:7b
        ;;
    2)
        "$OLLAMA_DIR/ollama" serve &
        sleep 3
        "$OLLAMA_DIR/ollama" pull qwen2.5:3b
        ;;
    3)
        "$OLLAMA_DIR/ollama" serve &
        sleep 3
        "$OLLAMA_DIR/ollama" pull deepseek-r1:7b
        ;;
    4)
        "$OLLAMA_DIR/ollama" serve &
        sleep 3
        "$OLLAMA_DIR/ollama" pull llama3.1:8b
        ;;
esac

echo ""
echo "[OK] Ollama配置完成!"
