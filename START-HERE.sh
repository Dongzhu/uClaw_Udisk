#!/bin/bash
# 兼容性入口 - 自动跳转到Linux终极启动脚本
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
exec bash "$SCRIPT_DIR/start_claw_ultimate_linux.sh" "$@"
