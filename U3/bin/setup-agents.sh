#!/bin/bash
# ============================================================
# uClaw - 安装/初始化AI Agent框架 (Linux/macOS)
# ============================================================

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
source "$SCRIPT_DIR/../config/env.sh"

echo "=== 初始化AI Agent框架 ==="
echo ""

# 加载API keys(如果存在)
[ -f "$U3_ROOT/config/api-keys.sh" ] && source "$U3_ROOT/config/api-keys.sh"

# ---- OpenClaw ----
OPENCLAW_DIR="$U3_ROOT/ai/agents/openclaw"
if [ ! -f "$OPENCLAW_DIR/package.json" ]; then
    echo "[安装] OpenClaw (原版)..."
    mkdir -p "$OPENCLAW_DIR"
    cd "$OPENCLAW_DIR"
    echo '{"name":"uclaw-openclaw","version":"1.0.0","private":true}' > package.json
    npm install openclaw --no-audit --no-fund 2>/dev/null || {
        echo "[提示] npm安装失败，尝试从git安装..."
        npm install git+https://github.com/openclaw/openclaw.git --no-audit --no-fund 2>/dev/null || true
    }
    [ -d "node_modules/openclaw" ] && echo "[OK] OpenClaw安装成功" || echo "[提示] OpenClaw需要手动安装"
else
    echo "[OK] OpenClaw已存在"
fi

# ---- OpenClaw中文社区版 ----
OPENCLAW_CN_DIR="$U3_ROOT/ai/agents/openclaw-cn"
if [ ! -f "$OPENCLAW_CN_DIR/package.json" ]; then
    echo ""
    echo "[安装] OpenClaw中文社区版 (moltbot-china)..."
    mkdir -p "$OPENCLAW_CN_DIR"
    cd "$OPENCLAW_CN_DIR"
    echo '{"name":"uclaw-openclaw-cn","version":"1.0.0","private":true}' > package.json
    echo "[提示] 请访问 https://clawd.org.cn 获取中文社区版最新安装方式"
    echo '{"name":"uclaw-openclaw-cn","version":"1.0.0","private":true,"scripts":{"start":"echo 请先从 https://clawd.org.cn 下载中文社区版并解压到此处"}}' > package.json
else
    echo "[OK] OpenClaw中文社区版已存在"
fi

# ---- CountBot ----
COUNTBOT_DIR="$U3_ROOT/ai/agents/countbot"
if [ ! -d "$COUNTBOT_DIR/countbot" ]; then
    echo ""
    echo "[安装] CountBot (Python轻量框架)..."
    mkdir -p "$COUNTBOT_DIR"
    $PYTHON -m pip install countbot 2>/dev/null || {
        echo "[提示] pip安装失败，请访问 https://github.com/countbot-ai/CountBot"
    }
else
    echo "[OK] CountBot已存在"
fi

# ---- Skills目录 ----
mkdir -p "$U3_SKILLS"
echo ""
echo "[初始化] Skills共享目录..."

# ---- Ollama便携版安装 ----
OLLAMA_DIR="$U3_ROOT/bin/ollama"
if [ ! -x "$OLLAMA_DIR/ollama" ]; then
    echo ""
    echo "[提示] Ollama本地模型未安装"
    echo "  安装命令: bash $U3_ROOT/bin/setup-ollama.sh"
    echo "  或从 https://ollama.com/download 下载"
fi

echo ""
echo "============================================================"
echo " Agent框架初始化完成!"
echo ""
echo " 注意: 以下大厂发行版需要单独下载安装(桌面应用):"
echo "    - QClaw(腾讯): pc.qq.com 搜索小龙虾AI"
echo "    - CoPaw(阿里): 通义实验室官网"
echo "    - LobsterAI(网易有道): 有道官网 (开源)"
echo "    - OneClaw: github.com/oneclaw/oneclaw"
echo "    - KimiClaw/MaxClaw: 云端服务网页端"
echo "    - DeskClaw/MonsterClaw/Molili: 官网下载桌面应用"
echo "    - 实在Agent(IS-Agent): 企业级商业产品"
echo "    - Manus Agent: 海外云端服务"
echo "============================================================"
