#!/bin/bash
# ============================================================
# uClaw U盘环境配置 - Linux/macOS
# 使用: source U3/config/env.sh
# ============================================================

# 检测脚本所在位置
if [ -n "$BASH_SOURCE" ]; then
    U3_CONFIG_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
elif [ -n "$ZSH_VERSION" ]; then
    U3_CONFIG_DIR="$(cd "$(dirname "$0")" && pwd)"
else
    U3_CONFIG_DIR="$(cd "$(dirname "$0")" && pwd)"
fi

U3_ROOT="$(cd "$U3_CONFIG_DIR/.." && pwd)"
USB_ROOT="$(cd "$U3_ROOT/.." && pwd)"

echo "============================================================"
echo " uClaw Portable - 跨平台AI Agent U盘环境"
echo "============================================================"
echo " U盘根目录: $USB_ROOT"
echo " U3目录:    $U3_ROOT"
echo "============================================================"

# ---- 架构检测 ----
detect_arch() {
    local arch=$(uname -m)
    case $arch in
        x86_64|amd64)   echo "x64" ;;
        aarch64|arm64)  echo "arm64" ;;
        loongarch64)    echo "loongarch64" ;;
        riscv64)        echo "riscv64" ;;
        *)              echo "$arch" ;;
    esac
}

detect_os() {
    local os=$(uname -s)
    case $os in
        Linux*)  echo "linux" ;;
        Darwin*) echo "mac" ;;
        MINGW*|MSYS*|CYGWIN*) echo "win" ;;
        *)       echo "unknown" ;;
    esac
}

OS_TYPE=$(detect_os)
ARCH=$(detect_arch)
echo " [检测] 操作系统: $OS_TYPE  架构: $ARCH"

# ---- Python环境 ----
PYTHON_DIR="$U3_ROOT/python/$OS_TYPE-$ARCH"
if [ -x "$PYTHON_DIR/bin/python3" ] || [ -x "$PYTHON_DIR/bin/python" ]; then
    export PATH="$PYTHON_DIR/bin:$PATH"
    if [ -x "$PYTHON_DIR/bin/python3" ]; then
        PYTHON="$PYTHON_DIR/bin/python3"
    else
        PYTHON="$PYTHON_DIR/bin/python"
    fi
    echo " [OK] Python便携环境: $PYTHON_DIR"
elif [ -x "$PYTHON_DIR/python.exe" ]; then
    export PATH="$PYTHON_DIR:$PYTHON_DIR/Scripts:$PATH"
    PYTHON="$PYTHON_DIR/python.exe"
    echo " [OK] Python便携环境: $PYTHON_DIR"
else
    echo " [!!] Python便携环境未安装，运行 bash U3/bin/setup-python.sh 进行安装"
    if command -v python3 &>/dev/null; then
        PYTHON=python3
    elif command -v python &>/dev/null; then
        PYTHON=python
    else
        PYTHON=""
    fi
fi

# ---- Node.js环境 ----
NODE_DIR="$U3_ROOT/node/$OS_TYPE-$ARCH"
if [ -x "$NODE_DIR/bin/node" ]; then
    export PATH="$NODE_DIR/bin:$PATH"
    export npm_config_prefix="$NODE_DIR"
    export npm_config_cache="$U3_ROOT/node/npm-cache"
    echo " [OK] Node.js便携环境: $NODE_DIR"
elif [ -x "$NODE_DIR/node" ]; then
    export PATH="$NODE_DIR:$PATH"
    export npm_config_prefix="$NODE_DIR"
    export npm_config_cache="$U3_ROOT/node/npm-cache"
    echo " [OK] Node.js便携环境: $NODE_DIR"
else
    echo " [!!] Node.js便携环境未安装，运行 bash U3/bin/setup-node.sh 进行安装"
fi

# ---- AI模型缓存路径(统一指向U盘) ----
export HF_HOME="$U3_ROOT/ai/models/hub"
export HUGGINGFACE_HUB_CACHE="$U3_ROOT/ai/models/hub"
export OLLAMA_MODELS="$U3_ROOT/ai/models/gguf"
export TRANSFORMERS_CACHE="$U3_ROOT/ai/models/hub"
export LOCALAI_MODELS_PATH="$U3_ROOT/ai/models/gguf"

mkdir -p "$HF_HOME" "$OLLAMA_MODELS"

# ---- LiteLLM代理配置 ----
export LITELLM_CONFIG="$U3_ROOT/ai/litellm/config.yaml"
export LITELLM_CACHE_DIR="$U3_ROOT/ai/cache/litellm"
export LITELLM_MASTER_KEY="uclaw-portable-key"

# ---- 代理端口 ----
export LITELLM_PORT=40911
export LITELLM_HOST="127.0.0.1"
export OPENAI_API_BASE="http://127.0.0.1:40911"
export OPENAI_API_KEY="$LITELLM_MASTER_KEY"

# ---- 国产模型API环境变量(用户自行填入) ----
# export DASHSCOPE_API_KEY=""        # 阿里通义
# export MOONSHOT_API_KEY=""         # Kimi/月之暗面
# export DEEPSEEK_API_KEY=""         # DeepSeek
# export MINIMAX_API_KEY=""          # MiniMax
# export ZHIPUAI_API_KEY=""          # 智谱GLM
# export BAIDU_API_KEY=""            # 文心一言
# export HUNYUAN_API_KEY=""          # 腾讯混元
# export VOLCENGINE_API_KEY=""       # 火山引擎豆包

# ---- 数据目录 ----
export U3_DATA="$U3_ROOT/data"
export U3_SKILLS="$U3_ROOT/skills"
export U3_SANDBOX="$U3_ROOT/sandbox"

# ---- 临时目录(优先使用本地磁盘减少U盘磨损) ----
if [ "$OS_TYPE" = "mac" ]; then
    U3_TMP="/tmp/uclaw-tmp"
elif [ "$OS_TYPE" = "linux" ]; then
    U3_TMP="/tmp/uclaw-tmp"
else
    U3_TMP="$TEMP/uclaw-tmp"
fi
mkdir -p "$U3_TMP"
export TMPDIR="$U3_TMP"

# ---- Token节流 ----
export LITELLM_CACHE="true"
export LITELLM_SEMANTIC_CACHE="true"
export LLM_LINGUA_COMPRESS="true"

echo " [OK] 模型缓存目录: $HF_HOME"
echo " [OK] LiteLLM代理: http://$LITELLM_HOST:$LITELLM_PORT"
echo " [OK] Token缓存: $LITELLM_CACHE_DIR"
echo "============================================================"
echo ""

# 便利函数
uclaw() {
    case "$1" in
        status)
            echo "=== uClaw 环境状态 ==="
            echo "Python: $PYTHON  ($($PYTHON --version 2>&1))"
            echo "Node:   $(which node 2>/dev/null && node --version 2>/dev/null || echo '未安装')"
            echo "LiteLLM: http://$LITELLM_HOST:$LITELLM_PORT"
            if curl -s http://$LITELLM_HOST:$LITELLM_PORT/health >/dev/null 2>&1; then
                echo "代理状态: 运行中"
            else
                echo "代理状态: 未启动"
            fi
            ;;
        start-proxy)
            echo "启动LiteLLM代理..."
            $PYTHON -m litellm --config "$LITELLM_CONFIG" --port $LITELLM_PORT --host $LITELLM_HOST &
            echo "LiteLLM代理已启动: http://$LITELLM_HOST:$LITELLM_PORT"
            ;;
        stop-proxy)
            pkill -f "litellm.*$LITELLM_PORT" 2>/dev/null && echo "LiteLLM代理已停止" || echo "LiteLLM代理未运行"
            ;;
        shell)
            echo "进入uClaw隔离Shell..."
            bash --noprofile --norc
            ;;
        *)
            echo "uClaw 命令:"
            echo "  uclaw status       - 查看环境状态"
            echo "  uclaw start-proxy  - 启动LiteLLM代理"
            echo "  uclaw stop-proxy   - 停止LiteLLM代理"
            echo "  uclaw shell        - 进入隔离Shell"
            ;;
    esac
}
