# U盘龙虾全栈终极集成系统｜完整落地资产（目录结构\+全平台脚本\+调度内核\+终极配置）

## 一、终极标准化U盘目录结构（唯一规范、直接照搬、无需修改）

适配三分区（BOOT\_EFI \+ CLAW\_DATA \+ CLAW\_LINUX），全系统统一路径，100%隔离主机、全能力闭环：

```Plain Text
CLAW_DATA/
├─ ai_unified_bus/                # 五线合一全局总线（MCP/Agent/算力/工具/行业技能）
│  ├─ mcp_gateway/                # 本地MCP网关核心
│  ├─ agent_scheduler/            # 多Agent并行调度内核
│  ├─ compute_pool/               # 全局算力调度池
│  ├─ tool_bus/                   # 传统工具AI驱动总线
│  └─ industry_skill_market/       # 离线行业技能市场（全场景插件）
├─ claw_source/                   # 全系列龙虾Claw源码全集
│  ├─ openclaw_official/
│  ├─ openclaw_china/
│  ├─ qclaw_oneclaw/
│  ├─ whaleclaw_countbot/
│  ├─ copaw_maxclaw/
│  ├─ lobster_deskclaw/
│  ├─ kimi_claw_manus/
│  ├─ teamo_trade/
│  ├─ ha_smart_home/
│  ├─ openclawx_social/
│  ├─ molt_moltbook_moltworker/
│  └─ is_agent_enterprise/
├─ ai_base_framework/             # 全AI底座+框架离线包
│  ├─ torch_tensorflow_jax/
│  ├─ paddle_mindspore/
│  ├─ agent_framework/
│  ├─ multimodal_framework/
│  ├─ vector_db_offline/
│  └─ infer_light_engine/
├─ algorithm_lib/                 # 全行业离线算法库
│  ├─ text_algorithm/
│  ├─ data_stat_algorithm/
│  ├─ vision_algorithm/
│  ├─ finance_quant_algorithm/
│  ├─ security_audit_algorithm/
│  ├─ robot_control_algorithm/
│  └─ office_auto_algorithm/
├─ dev_tools/                     # 全品类开发/调试/运维工具
│  ├─ ide_portable/
│  ├─ compile_debug_tool/
│  ├─ git_ci_cd/
│  ├─ container_docker/
│  └─ monitor_ops/
├─ security_kali/                 # Kali全量离线渗透工具+AI联动脚本
├─ robot_ros2/                    # ROS2全栈离线机器人系统
│  ├─ ros2_core/
│  ├─ slam_nav/
│  ├─ vision_control/
│  └─ moltcraft_visual/
├─ runtime/                       # 全平台跨架构便携运行时
│  ├─ win_x64/
│  ├─ mac_arm_intel/
│  ├─ linux_x86_arm/
│  ├─ domestic_os/
│  └─ embed_riscv_loongarch/
├─ config_center/                 # 全局核心配置
│  ├─ global_token_ultimate.json  # 终极Token节流模板
│  ├─ agent_parallel_config.json # 多Agent并行调度配置
│  ├─ mcp_bus_config.json         # MCP总线全局配置
│  └─ firewall_airgap_rules/      # 双层隔离规则
├─ cache_pool/                    # 全局统一缓存（仅U盘存储）
├─ vector_db/                     # 离线RAG向量库
├─ memory_store/                   # 多Agent隔离记忆库
├─ logs/                          # 全平台运行日志
├─ scripts/                       # 全平台一键脚本合集
│  ├─ windows/
│  ├─ macos/
│  ├─ linux/
│  ├─ domestic_os/
│  ├─ embed/
│  └─ unified/
├─ models/                        # 全量化离线模型池（高速EXT4分区挂载）
└─ start_all_ultimate.(cmd/sh/command) # 根目录一键全系统启动入口
```

## 二、全平台通用前置初始化内核（所有脚本共用，自动适配系统）

### 2\.1 Windows 终极前置脚本 scripts/windows/\_ultimate\_init\.cmd

```Plain Text
@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion
:: 全自动识别U盘根目录，无盘符硬编码
for %%a in ("%~dp0..\..\") do set "CLAW_ROOT=%%~fa"
set "MODEL_POOL=%CLAW_ROOT:CLAW_DATA=\CLAW_LINUX\models%"

:: 强制全盘隔离，禁止写入主机任何目录
set "TEMP=%CLAW_ROOT%cache_pool\tmp_win"
set "TMP=%CLAW_ROOT%cache_pool\tmp_win"
set "NODE_OPTIONS=--cache=%CLAW_ROOT%cache_pool\node_cache"
set "PNPM_STORE=%CLAW_ROOT%cache_pool\pnpm_offline"
set "OLLAMA_MODELS=%MODEL_POOL%"
set "OLLAMA_CACHE=%CLAW_ROOT%cache_pool\ollama_cache"
set "CONDA_PKGS_DIRS=%CLAW_ROOT%cache_pool\conda_offline"
set "NPM_CONFIG_GLOBALPATH=%CLAW_ROOT%runtime\win_x64\node_global"
set "CONDA_ENVS_PATH=%CLAW_ROOT%venv_pool"

:: 自动创建全路径目录
md "%CLAW_ROOT%cache_pool\node_cache" 2>nul
md "%CLAW_ROOT%vector_db" 2>nul
md "%CLAW_ROOT%memory_store" 2>nul
md "%CLAW_ROOT%logs\windows" 2>nul

:: 加载终极全局配置与并行调度规则
copy "%CLAW_ROOT%config_center\global_token_ultimate.json" "%CLAW_ROOT%cache_pool\active_token.json" /y >nul
copy "%CLAW_ROOT%config_center\agent_parallel_config.json" "%CLAW_ROOT%cache_pool\agent_schedule.json" /y >nul

echo ==============================================
echo 【Windows终极隔离环境初始化完成】
echo U盘根目录: %CLAW_ROOT%
echo 高速模型池: %MODEL_POOL%
echo 多Agent并行调度已就绪｜全程零主机写入｜极致Token节流
echo ==============================================
echo.
```

### 2\.2 macOS 终极前置脚本 scripts/macos/\_ultimate\_init\.command

```Plain Text
#!/bin/zsh
chmod -R 755 $(dirname "$0")
# 自动识别U盘挂载路径
CLAW_ROOT=$(cd "$(dirname "$0")/../../" && pwd)
MODEL_POOL="/Volumes/CLAW_LINUX/models"
export CLAW_ROOT MODEL_POOL

# 全路径隔离，锁定U盘存储
export TMPDIR="$CLAW_ROOT/cache_pool/tmp_mac"
export NODE_OPTIONS="--cache=$CLAW_ROOT/cache_pool/node_cache"
export PNPM_STORE="$CLAW_ROOT/cache_pool/pnpm_offline"
export OLLAMA_MODELS="$MODEL_POOL"
export CONDA_PKGS_DIRS="$CLAW_ROOT/cache_pool/conda_offline"
export CONDA_ENVS_PATH="$CLAW_ROOT/venv_pool"

# 初始化目录
mkdir -p $CLAW_ROOT/cache_pool/node_cache $CLAW_ROOT/vector_db $CLAW_ROOT/memory_store $CLAW_ROOT/logs/macos

# 加载全局终极配置
cp $CLAW_ROOT/config_center/global_token_ultimate.json $CLAW_ROOT/cache_pool/active_token.json
cp $CLAW_ROOT/config_center/agent_parallel_config.json $CLAW_ROOT/cache_pool/agent_schedule.json

echo "===== macOS 终极隔离环境就绪｜多Agent并行｜零Token浪费 ====="
echo 根目录: $CLAW_ROOT
echo 高速模型池: $MODEL_POOL
```

### 2\.3 Linux/国产OS 终极前置脚本 scripts/linux/\_ultimate\_init\.sh

```Plain Text
#!/bin/bash
# 统一强制挂载规范
MOUNT_POINT="/mnt/clawdisk"
CLAW_ROOT="$MOUNT_POINT/CLAW_DATA"
MODEL_POOL="$MOUNT_POINT/CLAW_LINUX/models"

# 挂载容错检测
if [ ! -d "$CLAW_ROOT" ];then
    echo "[错误] 请先将U盘挂载至 /mnt/clawdisk"
    exit 1
fi

export CLAW_ROOT MODEL_POOL
export TMPDIR="$CLAW_ROOT/cache_pool/tmp_linux"
export NODE_OPTIONS="--cache=$CLAW_ROOT/cache_pool/node_cache"
export PNPM_STORE="$CLAW_ROOT/cache_pool/pnpm_offline"
export OLLAMA_MODELS="$MODEL_POOL"
export CONDA_PKGS_DIRS="$CLAW_ROOT/cache_pool/conda_offline"
export CONDA_ENVS_PATH="$CLAW_ROOT/venv_pool"

# 初始化目录
mkdir -p $CLAW_ROOT/cache_pool/node_cache $CLAW_ROOT/vector_db $CLAW_ROOT/memory_store $CLAW_ROOT/logs/linux

# 加载终极配置
cp $CLAW_ROOT/config_center/global_token_ultimate.json $CLAW_ROOT/cache_pool/active_token.json
cp $CLAW_ROOT/config_center/agent_parallel_config.json $CLAW_ROOT/cache_pool/agent_schedule.json

echo "===== Linux/国产OS 终极环境就绪｜算力调度｜多机器人并行 ====="
```

## 三、核心能力启动脚本（多Agent并行\+MCP总线\+算力调度）

### 3\.1 全功能一键启动（Windows start\_all\_ultimate\.cmd）

```Plain Text
@echo off
call "%~dp0scripts\windows\_ultimate_init.cmd"
echo 启动全局算力调度中心 + MCP总线 + 多Agent集群并行系统...

:: 启动离线推理
```

> （注：部分内容可能由 AI 生成）
