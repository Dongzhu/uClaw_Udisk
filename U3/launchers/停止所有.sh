#!/bin/bash
# ============================================================
# uClaw - 一键停止所有服务 (macOS/Linux)
# ============================================================
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
source "$SCRIPT_DIR/../config/env.sh"

echo "=== 停止 uClaw 所有服务 ==="

# 停止LiteLLM
pkill -f "litellm.*$LITELLM_PORT" 2>/dev/null && echo "[OK] LiteLLM代理已停止" || echo "[--] LiteLLM未运行"

# 停止Ollama
pkill -f "ollama serve" 2>/dev/null && echo "[OK] Ollama已停止" || echo "[--] Ollama未运行"

# 停止OpenClaw
pkill -f "openclaw" 2>/dev/null && echo "[OK] OpenClaw已停止" || true
pkill -f "countbot" 2>/dev/null && echo "[OK] CountBot已停止" || true

# 清理PID文件
rm -f "$U3_ROOT/ai/litellm/litellm.pid" 2>/dev/null

echo ""
echo "所有服务已停止"
