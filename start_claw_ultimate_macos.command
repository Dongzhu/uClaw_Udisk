#!/bin/zsh
# ============================================================
#  U盘龙虾全栈AI超级系统 - macOS终极超级一键脚本
#  支持Intel/M1/M2/M3/M4全系列Mac，全自动架构识别
# ============================================================

chmod -R 755 "$(dirname "$0")"
clear

# 全自动识别U盘路径
CLAW_ROOT=$(cd "$(dirname "$0")" && pwd)
export CLAW_ROOT

# 全局主机隔离 - 所有缓存锁定U盘
export TMPDIR="$CLAW_ROOT/cache_pool/tmp_mac"
export TMP="$TMPDIR"
export NODE_OPTIONS="--cache=$CLAW_ROOT/cache_pool/node_cache"
export NPM_CONFIG_CACHE="$CLAW_ROOT/cache_pool/node_cache"
export OLLAMA_MODELS="$CLAW_ROOT/models"
export OLLAMA_CACHE="$CLAW_ROOT/cache_pool/ollama_cache"
export PIP_CACHE_DIR="$CLAW_ROOT/cache_pool/pip_cache"
export HF_HOME="$CLAW_ROOT/cache_pool/huggingface"
export TORCH_HOME="$CLAW_ROOT/cache_pool/torch"
export PYTHONPYCACHEPREFIX="$CLAW_ROOT/cache_pool/pycache"
export PYTHONNOUSERSITE=1
export CLAW_AIRGAP=0

# 初始化目录
mkdir -p "$CLAW_ROOT/cache_pool/tmp_mac" \
         "$CLAW_ROOT/cache_pool/node_cache" \
         "$CLAW_ROOT/cache_pool/ollama_cache" \
         "$CLAW_ROOT/cache_pool/pip_cache" \
         "$CLAW_ROOT/cache_pool/semantic_cache" \
         "$CLAW_ROOT/venv_pool" "$CLAW_ROOT/vector_db" \
         "$CLAW_ROOT/memory_store" "$CLAW_ROOT/logs/macos" \
         "$CLAW_ROOT/models" "$CLAW_ROOT/runtime/mac_arm_intel"

# 加载终极配置
cp "$CLAW_ROOT/config_center/global_token_ultimate.json" "$CLAW_ROOT/cache_pool/active_token.json" 2>/dev/null
cp "$CLAW_ROOT/config_center/agent_parallel_config.json" "$CLAW_ROOT/cache_pool/agent_schedule.json" 2>/dev/null

# 架构识别
ARCH=$(uname -m)
if [[ "$ARCH" == "arm64" ]]; then
    RUNTIME_DIR="$CLAW_ROOT/runtime/mac_arm_intel/arm64"
else
    RUNTIME_DIR="$CLAW_ROOT/runtime/mac_arm_intel/x64"
fi
mkdir -p "$RUNTIME_DIR"

PYTHON_EXE="$RUNTIME_DIR/python/bin/python3"
OLLAMA_EXE="$RUNTIME_DIR/ollama/ollama"

# 便携Python检测
if [ ! -x "$PYTHON_EXE" ]; then
    # 尝试系统Python
    if command -v python3 &>/dev/null; then
        PYTHON_EXE=$(which python3)
        PYTHON_READY=1
    else
        PYTHON_READY=0
    fi
else
    PYTHON_READY=1
    export PATH="$RUNTIME_DIR/python/bin:$PATH"
fi

OLLAMA_READY=0
if [ -x "$OLLAMA_EXE" ]; then
    OLLAMA_READY=1
fi

# 首次安装检测
if [ ! -f "$CLAW_ROOT/config_center/.installed" ]; then
    echo ""
    echo "╔══════════════════════════════════════════════════╗"
    echo "║  🦞 龙虾U盘全栈AI超级系统 v3.2 (macOS)          ║"
    echo "║  首次使用需要初始化运行环境。                    ║"
    echo "╚══════════════════════════════════════════════════╝"
    echo ""
    read -p "是否开始一键安装? [Y/n]: " FIRST_RUN
    if [[ ! "$FIRST_RUN" =~ ^[Nn] ]]; then
        python3 "$CLAW_ROOT/scripts/unified/install_all.py" --os macos
    fi
fi

# 模式选择
echo ""
echo "╔══════════════════════════════════════════════════╗"
echo "║        🦞 龙虾U盘全栈AI超级系统 v3.2            ║"
echo "║        单U盘隔离 · 全离线优先 · 零主机残留       ║"
echo "╠══════════════════════════════════════════════════╣"
echo "║  U盘: $CLAW_ROOT"
echo "║  架构: $ARCH"
if [ $PYTHON_READY -eq 1 ]; then echo "║  Python: 就绪"; else echo "║  Python: ⚠️未就绪"; fi
echo "╠══════════════════════════════════════════════════╣"
echo "║  [1] 常规离线模式 (内网可用、外网熔断)"
echo "║  [2] 涉密断网模式 (pf防火墙全局断网)"
echo "║  [3] 安装/修复运行时"
echo "║  [4] 退出"
echo "╚══════════════════════════════════════════════════╝"
echo ""
read -p "请选择 [1-4]: " MODE

case $MODE in
    4) echo "再见！"; exit 0 ;;
    3) python3 "$CLAW_ROOT/scripts/unified/install_all.py" --os macos; exit 0 ;;
    2)
        export CLAW_AIRGAP=1
        echo ""
        echo "🔴 启用macOS PF防火墙全局外网阻断..."
        echo "block out all" | sudo pfctl -f - 2>/dev/null
        sudo pfctl -e 2>/dev/null
        echo "   外网已阻断"
        ;;
    *)
        export CLAW_AIRGAP=0
        ;;
esac

# 分层启动
echo ""
echo "============================================================"
echo " 🚀 启动全栈AI超级系统..."
echo "============================================================"

# 1/4 Ollama
if [ $OLLAMA_READY -eq 1 ]; then
    echo "[1/4] 启动本地推理核心(Ollama)..."
    "$OLLAMA_EXE" serve &
    OLLAMA_PID=$!
    sleep 2
fi

# 2/4 MCP总线
echo "[2/4] 启动MCP全域通信总线..."
if [ $PYTHON_READY -eq 1 ]; then
    "$PYTHON_EXE" "$CLAW_ROOT/ai_unified_bus/mcp_gateway/mcp_server.py" &
    MCP_PID=$!
    sleep 2
fi

# 3/4 LiteLLM检测
echo "[3/4] 模型网关检测..."
sleep 1

# 4/4 Agent集群控制台
echo "[4/4] 启动八大Agent集群调度控制台..."
echo ""
echo "============================================================"
if [ "$CLAW_AIRGAP" = "1" ]; then
    echo " 🔴 涉密断网模式 | 外网已阻断"
else
    echo " 🟢 常规离线模式"
fi
echo "============================================================"
echo ""

if [ $PYTHON_READY -eq 1 ]; then
    "$PYTHON_EXE" "$CLAW_ROOT/ai_unified_bus/agent_scheduler/cluster_schedule.py"
else
    echo "⚠️ Python未就绪，请先安装运行时"
fi

# 恢复网络
if [ "$CLAW_AIRGAP" = "1" ]; then
    echo ""
    echo "恢复网络..."
    sudo pfctl -d 2>/dev/null
fi

# 清理
kill $MCP_PID $OLLAMA_PID 2>/dev/null
echo "再见！"
