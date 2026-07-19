#!/bin/zsh
# 兼容性入口 - 自动跳转到macOS终极启动脚本
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
exec "$SCRIPT_DIR/start_claw_ultimate_macos.command" "$@"
