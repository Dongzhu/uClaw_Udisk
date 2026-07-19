#!/bin/sh
# ============================================================
# uClaw - Alpine Linux 嵌入式/应急环境启动脚本
# 适用于: Alpine Linux从USB启动后的自动配置
# 放置位置: U盘根目录/alpine-init.sh (Ventoy启动后执行)
# ============================================================

set -e

echo "=========================================="
echo " uClaw Portable - Alpine Linux 初始化"
echo "=========================================="

# 检测U盘挂载点
USB_MOUNT=$(mount | grep -i "U3DATA\|uclaw\|exfat" | head -1 | awk '{print $3}')
if [ -z "$USB_MOUNT" ]; then
    # 尝试自动挂载
    mkdir -p /mnt/usb
    mount /dev/sda1 /mnt/usb 2>/dev/null || mount /dev/sdb1 /mnt/usb 2>/dev/null
    USB_MOUNT=/mnt/usb
fi

echo "U盘挂载点: $USB_MOUNT"
U3_ROOT="$USB_MOUNT/U3"

# 安装必要包
setup-alpine -q 2>/dev/null || true
apk update
apk add python3 py3-pip nodejs npm git curl firejail podman

# 设置Python环境
if [ -x "$U3_ROOT/python/linux-x64/bin/python3" ]; then
    export PATH="$U3_ROOT/python/linux-x64/bin:$PATH"
    echo "使用U盘便携Python"
else
    echo "使用系统Python3"
fi

# 创建工作目录
mkdir -p /opt/uclaw
ln -sf "$U3_ROOT" /opt/uclaw/u3 2>/dev/null || true

# 安装LiteLLM
pip3 install litellm[proxy] --break-system-packages -q

# 设置环境变量
cat > /etc/profile.d/uclaw.sh << EOF
export U3_ROOT="$U3_ROOT"
export PATH="$U3_ROOT/python/linux-x64/bin:$U3_ROOT/node/linux-x64/bin:\$PATH"
export HF_HOME="$U3_ROOT/ai/models/hub"
export OLLAMA_MODELS="$U3_ROOT/ai/models/gguf"
export OPENAI_API_BASE="http://127.0.0.1:40911"
export OPENAI_API_KEY="uclaw-portable-key"
EOF

echo ""
echo "=========================================="
echo " Alpine环境初始化完成!"
echo ""
echo " 执行以下命令加载环境:"
echo "   source /etc/profile.d/uclaw.sh"
echo ""
echo " 启动LiteLLM代理:"
echo "   litellm --config $U3_ROOT/ai/litellm/config.yaml --port 40911"
echo ""
echo " 启动OpenClaw:"
echo "   cd $U3_ROOT/ai/agents/openclaw && npm start"
echo "=========================================="
