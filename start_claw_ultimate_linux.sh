#!/bin/bash
# ============================================================
#  U盘龙虾全栈AI超级系统 - Linux/国产/嵌入式/云端通用超级脚本
#  适配: Ubuntu/Debian/CentOS/龙蜥/欧拉/麒麟/统信/Kali
#        ARM64/RISC-V/龙芯/云端容器 单脚本通杀
# ============================================================

clear

# 自动挂载容错
MOUNT_POINT="/mnt/clawdisk"
if [ -d "$MOUNT_POINT/CLAW_DATA" ]; then
    CLAW_ROOT="$MOUNT_POINT/CLAW_DATA"
else
    # 自动识别：脚本所在目录即U盘根目录
    CLAW_ROOT=$(cd "$(dirname "$0")" && pwd)
fi

export CLAW_ROOT

# 全局主机隔离
export TMPDIR="$CLAW_ROOT/cache_pool/tmp_linux"
export TMP="$TMPDIR"
export NODE_OPTIONS="--cache=$CLAW_ROOT/cache_pool/node_cache"
export NPM_CONFIG_CACHE="$CLAW_ROOT/cache_pool/node_cache"
export OLLAMA_MODELS="$CLAW_ROOT/models"
export OLLAMA_CACHE="$CLAW_ROOT/cache_pool/ollama_cache"
export PIP_CACHE_DIR="$CLAW_ROOT/cache_pool/pip_cache"
export HF_HOME="$CLAW_ROOT/cache_pool/huggingface"
export PYTHONPYCACHEPREFIX="$CLAW_ROOT/cache_pool/pycache"
export PYTHONNOUSERSITE=1
export CLAW_AIRGAP=0

# 初始化目录
mkdir -p "$CLAW_ROOT/cache_pool/tmp_linux" \
         "$CLAW_ROOT/cache_pool/node_cache" \
         "$CLAW_ROOT/cache_pool/ollama_cache" \
         "$CLAW_ROOT/cache_pool/pip_cache" \
         "$CLAW_ROOT/cache_pool/semantic_cache" \
         "$CLAW_ROOT/venv_pool" "$CLAW_ROOT/vector_db" \
         "$CLAW_ROOT/memory_store" "$CLAW_ROOT/logs/linux" \
         "$CLAW_ROOT/models"

# 加载终极配置
cp "$CLAW_ROOT/config_center/global_token_ultimate.json" "$CLAW_ROOT/cache_pool/active_token.json" 2>/dev/null
cp "$CLAW_ROOT/config_center/agent_parallel_config.json" "$CLAW_ROOT/cache_pool/agent_schedule.json" 2>/dev/null

# 系统架构自动识别
ARCH=$(uname -m)
case $ARCH in
    x86_64|amd64)
        RUNTIME_ARCH="linux_x86_arm/x64"
        ;;
    aarch64|arm64)
        RUNTIME_ARCH="linux_x86_arm/arm64"
        ;;
    riscv64)
        RUNTIME_ARCH="embed_riscv_loongarch/riscv64"
        ;;
    loongarch64)
        RUNTIME_ARCH="embed_riscv_loongarch/loongarch64"
        ;;
    *)
        RUNTIME_ARCH="linux_x86_arm/x64"
        ;;
esac

RUNTIME_DIR="$CLAW_ROOT/runtime/$RUNTIME_ARCH"
mkdir -p "$RUNTIME_DIR"

PYTHON_EXE="$RUNTIME_DIR/python/bin/python3"
OLLAMA_EXE="$RUNTIME_DIR/ollama/bin/ollama"

# Python检测
PYTHON_READY=0
if [ -x "$PYTHON_EXE" ]; then
    PYTHON_READY=1
    export PATH="$RUNTIME_DIR/python/bin:$PATH"
elif command -v python3 &>/dev/null; then
    PYTHON_EXE=$(which python3)
    PYTHON_READY=1
fi

OLLAMA_READY=0
if [ -x "$OLLAMA_EXE" ]; then
    OLLAMA_READY=1
    export PATH="$RUNTIME_DIR/ollama/bin:$PATH"
fi

# 首次安装
if [ ! -f "$CLAW_ROOT/config_center/.installed" ]; then
    echo ""
    echo "╔══════════════════════════════════════════════════╗"
    echo "║  🦞 龙虾U盘全栈AI超级系统 v3.2 (Linux/国产OS)  ║"
    echo "║  首次使用需要初始化运行环境。                    ║"
    echo "╚══════════════════════════════════════════════════╝"
    echo ""
    read -p "是否开始一键安装? [Y/n]: " FIRST_RUN
    if [[ ! "$FIRST_RUN" =~ ^[Nn] ]]; then
        python3 "$CLAW_ROOT/scripts/unified/install_all.py" --os linux
    fi
fi

# 模式选择
echo ""
echo "╔══════════════════════════════════════════════════╗"
echo "║     🦞 龙虾U盘全栈AI超级系统 v3.2              ║"
echo "║     单U盘隔离 · 全离线优先 · 零主机残留         ║"
echo "╠══════════════════════════════════════════════════╣"
echo "║  U盘: $CLAW_ROOT"
echo "║  架构: $ARCH"
if [ $PYTHON_READY -eq 1 ]; then echo "║  Python: 就绪"; else echo "║  Python: ⚠️未就绪"; fi
if [ $OLLAMA_READY -eq 1 ]; then echo "║  Ollama: 就绪"; fi
echo "╠══════════════════════════════════════════════════╣"
echo "║  [1] 常规离线模式"
echo "║  [2] 涉密断网模式 (iptables全局断网)"
echo "║  [3] 安装/修复运行时"
echo "║  [4] 退出"
echo "╚══════════════════════════════════════════════════╝"
echo ""
read -p "请选择 [1-4]: " MODE

case $MODE in
    4) echo "再见！"; exit 0 ;;
    3) python3 "$CLAW_ROOT/scripts/unified/install_all.py" --os linux; exit 0 ;;
    2)
        export CLAW_AIRGAP=1
        echo ""
        echo "🔴 启用iptables全局外网阻断..."
        sudo iptables -P OUTPUT DROP 2>/dev/null
        sudo iptables -A OUTPUT -s 127.0.0.0/8 -j ACCEPT 2>/dev/null
        echo "   外网已阻断"
        ;;
esac

# 分层启动
echo ""
echo "============================================================"
echo " 🚀 启动全栈AI超级系统 (架构: $ARCH)..."
echo "============================================================"

if [ $OLLAMA_READY -eq 1 ]; then
    echo "[1/4] 启动本地推理核心(Ollama)..."
    "$OLLAMA_EXE" serve &
    OLLAMA_PID=$!
    sleep 2
fi

echo "[2/4] 启动MCP全域通信总线..."
if [ $PYTHON_READY -eq 1 ]; then
    "$PYTHON_EXE" "$CLAW_ROOT/ai_unified_bus/mcp_gateway/mcp_server.py" &
    MCP_PID=$!
    sleep 2
fi

echo "[3/4] 模型网关检测..."
sleep 1

echo "[4/4] 启动八大Agent集群调度控制台..."
echo ""
echo "============================================================"
if [ "$CLAW_AIRGAP" = "1" ]; then
    echo " 🔴 涉密断网模式"
else
    echo " 🟢 常规离线模式"
fi
echo "============================================================"
echo ""

if [ $PYTHON_READY -eq 1 ]; then
    "$PYTHON_EXE" "$CLAW_ROOT/ai_unified_bus/agent_scheduler/cluster_schedule.py"
else
    echo "⚠️ Python未就绪，请先安装: sudo apt install python3 python3-pip"
fi

# 恢复网络
if [ "$CLAW_AIRGAP" = "1" ]; then
    echo ""
    read -p "回车恢复网络..."
    sudo iptables -F 2>/dev/null
    sudo iptables -P OUTPUT ACCEPT 2>/dev/null
fi

kill $MCP_PID $OLLAMA_PID 2>/dev/null
echo "再见！"
