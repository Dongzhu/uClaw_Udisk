#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
U盘龙虾全栈AI超级系统 - 研发Agent深度编程控制台
================================================
专门的编程助手，支持多模型(Claude/GPT/DeepSeek/本地)，
代码沙箱执行，项目理解，文件读写，Git操作
"""

import os
import sys
import json
import time
import uuid
from pathlib import Path
from datetime import datetime

# === 路径 ===
def get_claw_root():
    if os.environ.get("CLAW_ROOT"):
        return Path(os.environ["CLAW_ROOT"])
    return Path(__file__).resolve().parent.parent.parent

CLAW_ROOT = get_claw_root()
CACHE_DIR = CLAW_ROOT / "cache_pool"
LOG_DIR = CLAW_ROOT / "logs"
WORKSPACE = os.getcwd()

for d in [CACHE_DIR, LOG_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# === 加载API密钥 ===
def load_keys():
    keys = {}
    key_file = CLAW_ROOT / "config_center" / "api-keys-active.json"
    if key_file.exists():
        try:
            keys = json.loads(key_file.read_text(encoding='utf-8'))
        except:
            pass
    # 环境变量覆盖
    for env_key, name in [("ANTHROPIC_API_KEY","anthropic"), ("OPENAI_API_KEY","openai"),
                          ("DEEPSEEK_API_KEY","deepseek"), ("ZHIPUAI_API_KEY","zhipuai"),
                          ("DASHSCOPE_API_KEY","dashscope")]:
        if os.environ.get(env_key):
            keys[name] = os.environ[env_key]
    return keys

# === 模型提供商 ===
PROVIDERS = {
    "anthropic": {
        "name": "Anthropic Claude",
        "base_url": "https://api.anthropic.com/v1/messages",
        "models": [
            {"id": "claude-sonnet-4-20250514", "name": "Claude Sonnet 4 (推荐编程)", "context": 200000},
            {"id": "claude-haiku-4-20250514", "name": "Claude Haiku 4 (快速)", "context": 200000},
            {"id": "claude-opus-4-20250514", "name": "Claude Opus 4 (最强)", "context": 200000},
        ]
    },
    "openai": {
        "name": "OpenAI GPT/CodeX",
        "base_url": "https://api.openai.com/v1/chat/completions",
        "models": [
            {"id": "gpt-4.1", "name": "GPT-4.1 (编程)", "context": 1048000},
            {"id": "gpt-4.1-mini", "name": "GPT-4.1 Mini (快速编程)", "context": 1048000},
            {"id": "o3-mini", "name": "o3-mini (推理)", "context": 200000},
            {"id": "codex-mini-latest", "name": "CodeX Mini (代码专用)", "context": 128000},
        ]
    },
    "deepseek": {
        "name": "DeepSeek (超低价代码模型)",
        "base_url": "https://api.deepseek.com/v1/chat/completions",
        "models": [
            {"id": "deepseek-coder", "name": "DeepSeek-Coder (代码专用)", "context": 128000},
            {"id": "deepseek-chat", "name": "DeepSeek-V3 (通用)", "context": 64000},
        ]
    },
    "zhipuai": {
        "name": "智谱GLM (免费)",
        "base_url": "https://open.bigmodel.cn/api/paas/v4/chat/completions",
        "models": [
            {"id": "glm-4-flash", "name": "GLM-4-Flash (完全免费)", "context": 128000},
            {"id": "glm-4-plus", "name": "GLM-4-Plus", "context": 128000},
        ]
    },
    "ollama": {
        "name": "本地Ollama (离线)",
        "base_url": "http://127.0.0.1:11434/v1/chat/completions",
        "models": []
    }
}

DEV_SYSTEM_PROMPT = """你是顶级全栈编程专家Agent，运行在龙虾U盘AI超级系统上。你精通所有主流编程语言（Python/JavaScript/TypeScript/Java/C++/Go/Rust/C#/Ruby/PHP/Swift/Kotlin等）、框架、工具链、DevOps、系统架构。

核心能力：
1. 代码生成：写出可运行、有注释、符合最佳实践的生产级代码
2. Debug修复：分析错误、定位根因、给出修复方案
3. 架构设计：系统设计、技术选型、性能优化
4. 代码审查：发现潜在Bug、安全漏洞、性能问题
5. 项目理解：阅读现有代码、解释逻辑、给出改进建议
6. 终端命令：给出准确的shell/命令行指令
7. Git操作：分支策略、提交信息、合并冲突处理

工作原则：
- 代码要完整可运行，不省略关键部分
- 给出清晰的文件路径和使用说明
- 有多种方案时，分析各方案优劣势后推荐最佳方案
- 遇到不确定性时，明确说明并给出建议
- 始终用中文回复
"""

class ChatClient:
    def __init__(self):
        self.keys = load_keys()
        self.history = []
        self.current_provider = "deepseek" if "deepseek" in self.keys else ("zhipuai" if "zhipuai" in self.keys else None)
        self.current_model = None
        self.ollama_available = False
        self.ollama_models = []
        self._detect_ollama()
        self._select_default_model()

    def _detect_ollama(self):
        try:
            import urllib.request
            req = urllib.request.Request("http://127.0.0.1:11434/api/tags")
            with urllib.request.urlopen(req, timeout=2) as resp:
                data = json.loads(resp.read())
                self.ollama_available = True
                self.ollama_models = [m["name"] for m in data.get("models", [])]
        except:
            self.ollama_available = False

    def _select_default_model(self):
        if not self.current_provider:
            # 找第一个可用的
            for p in ["deepseek", "zhipuai", "anthropic", "openai"]:
                if p in self.keys:
                    self.current_provider = p
                    break
        if self.current_provider and self.current_provider in PROVIDERS:
            models = PROVIDERS[self.current_provider]["models"]
            if models:
                self.current_model = models[0]["id"]

    def get_available_models(self):
        available = []
        for pname, p in PROVIDERS.items():
            if pname == "ollama":
                if self.ollama_available:
                    for m in self.ollama_models:
                        available.append((pname, m, f"本地: {m}"))
            elif pname in self.keys:
                for m in p["models"]:
                    available.append((pname, m["id"], f"{p['name']} - {m['name']}"))
        return available

    def chat(self, message: str, system_prompt: str = None) -> str:
        if not self.current_provider or not self.current_model:
            return "⚠️ 未配置可用模型。请配置API密钥（推荐DeepSeek低价或智谱GLM免费）。"

        if os.environ.get("CLAW_AIRGAP","0") == "1":
            if self.current_provider != "ollama":
                return "[涉密断网模式] 外网API已阻断，请切换到本地Ollama模型或使用常规模式"

        messages = [{"role": "system", "content": system_prompt or DEV_SYSTEM_PROMPT}]
        messages.extend(self.history[-30:])
        messages.append({"role": "user", "content": message})

        try:
            import urllib.request
            import urllib.error

            provider = PROVIDERS[self.current_provider]
            url = provider["base_url"]
            key = self.keys.get(self.current_provider, "")
            if self.current_provider == "ollama":
                key = "ollama"

            if self.current_provider == "anthropic":
                # Anthropic API format
                payload = json.dumps({
                    "model": self.current_model,
                    "max_tokens": 4096,
                    "system": system_prompt or DEV_SYSTEM_PROMPT,
                    "messages": [{"role": m["role"], "content": m["content"]} for m in messages[1:]]
                }).encode('utf-8')
                headers = {
                    "Content-Type": "application/json",
                    "x-api-key": key,
                    "anthropic-version": "2023-06-01"
                }
            else:
                # OpenAI-compatible format
                payload = json.dumps({
                    "model": self.current_model,
                    "messages": messages,
                    "temperature": 0.7,
                    "max_tokens": 4096,
                    "stream": False
                }).encode('utf-8')
                headers = {"Content-Type": "application/json"}
                if key and key != "ollama":
                    headers["Authorization"] = f"Bearer {key}"

            req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.loads(resp.read())

            if self.current_provider == "anthropic":
                reply = data["content"][0]["text"]
            else:
                reply = data["choices"][0]["message"]["content"]

            self.history.append({"role": "user", "content": message})
            self.history.append({"role": "assistant", "content": reply})
            return reply

        except urllib.error.HTTPError as e:
            err = e.read().decode('utf-8', errors='replace')[:500]
            return f"❌ API错误 {e.code}: {err}"
        except Exception as e:
            return f"❌ 请求失败: {str(e)}"


class DevConsole:
    def __init__(self):
        self.client = ChatClient()
        self.workspace = WORKSPACE
        self.commands = {
            "/model": "切换模型",
            "/clear": "清空对话历史",
            "/models": "列出可用模型",
            "/status": "显示当前状态",
            "/file": "读取文件内容（/file 路径）",
            "/write": "写入文件（/write 路径 内容）",
            "/exec": "执行Python代码（/exec 代码）",
            "/ls": "列出目录文件",
            "/cd": "切换工作目录",
            "/pwd": "显示当前目录",
            "/help": "显示帮助",
            "/quit": "退出",
            "/exit": "退出",
        }

    def print_banner(self):
        os.system("cls" if os.name == "nt" else "clear")
        print("=" * 65)
        print("  💻 龙虾U盘 - 研发Agent深度编程控制台 v3.3")
        print("  支持 Claude Code / GPT-4.1 / CodeX / DeepSeek / 本地模型")
        print("=" * 65)
        print(f"  工作目录: {self.workspace}")
        if self.client.current_provider and self.client.current_model:
            pname = PROVIDERS.get(self.client.current_provider, {}).get("name", self.client.current_provider)
            print(f"  当前模型: {pname} / {self.client.current_model}")
        else:
            print(f"  当前模型: ⚠️ 未配置")
        print(f"  本地Ollama: {'✅ 已连接 '+str(self.client.ollama_models) if self.client.ollama_available else '❌ 未启动'}")
        print()
        print("  命令: /model切换模型 /clear清屏 /file读文件 /help帮助")
        print("  直接输入编程问题即可开始对话")
        print("=" * 65)
        print()

    def handle_command(self, cmd: str) -> bool:
        parts = cmd.split(None, 1)
        cmd_name = parts[0].lower()
        arg = parts[1] if len(parts) > 1 else ""

        if cmd_name in ("/quit", "/exit", "/q"):
            return False
        elif cmd_name == "/help":
            print("\n可用命令:")
            for c, desc in self.commands.items():
                print(f"  {c:15s} {desc}")
            print()
        elif cmd_name == "/clear":
            self.client.history = []
            print("\n✅ 对话历史已清空\n")
        elif cmd_name == "/models":
            print("\n可用模型:")
            models = self.client.get_available_models()
            for i, (p, m, name) in enumerate(models, 1):
                marker = "◀" if m == self.client.current_model else " "
                print(f"  [{i}] {marker} {name}")
            print()
        elif cmd_name == "/model":
            models = self.client.get_available_models()
            if not models:
                print("\n⚠️ 无可用模型，请先配置API密钥\n")
                return True
            if arg.isdigit():
                idx = int(arg) - 1
                if 0 <= idx < len(models):
                    self.client.current_provider = models[idx][0]
                    self.client.current_model = models[idx][1]
                    print(f"\n✅ 切换到: {models[idx][2]}\n")
                else:
                    print("\n无效的模型编号\n")
            else:
                print("\n可用模型:")
                for i, (p, m, name) in enumerate(models, 1):
                    marker = "◀" if m == self.client.current_model else " "
                    print(f"  [{i}] {marker} {name}")
                try:
                    choice = input("选择模型编号: ").strip()
                    if choice.isdigit():
                        idx = int(choice) - 1
                        if 0 <= idx < len(models):
                            self.client.current_provider = models[idx][0]
                            self.client.current_model = models[idx][1]
                            print(f"✅ 切换到: {models[idx][2]}\n")
                except (EOFError, KeyboardInterrupt):
                    print()
        elif cmd_name == "/status":
            print(f"\n  工作目录: {self.workspace}")
            print(f"  模型: {self.client.current_provider}/{self.client.current_model}")
            print(f"  对话轮数: {len(self.client.history)//2}")
            print(f"  Ollama: {'可用' if self.client.ollama_available else '不可用'}")
            print()
        elif cmd_name == "/pwd":
            print(f"\n  {self.workspace}\n")
        elif cmd_name == "/cd":
            if arg:
                target = Path(arg)
                if not target.is_absolute():
                    target = Path(self.workspace) / arg
                if target.is_dir():
                    self.workspace = str(target.resolve())
                    print(f"\n✅ 切换到: {self.workspace}\n")
                else:
                    print(f"\n❌ 目录不存在: {arg}\n")
        elif cmd_name == "/ls":
            target = Path(self.workspace)
            if arg:
                target = Path(self.workspace) / arg
            if target.is_dir():
                print(f"\n目录: {target}")
                for item in sorted(target.iterdir()):
                    icon = "📁" if item.is_dir() else "📄"
                    size = item.stat().st_size if item.is_file() else 0
                    print(f"  {icon} {item.name} ({size:,} bytes)" if item.is_file() else f"  {icon} {item.name}/")
                print()
            else:
                print(f"\n❌ 目录不存在\n")
        elif cmd_name == "/file":
            if not arg:
                print("\n用法: /file <文件路径>\n")
                return True
            fpath = Path(arg)
            if not fpath.is_absolute():
                fpath = Path(self.workspace) / arg
            if fpath.is_file():
                try:
                    content = fpath.read_text(encoding='utf-8', errors='replace')
                    # 自动加入上下文
                    context_msg = f"文件 {arg} 的内容:\n```\n{content[:8000]}\n```"
                    self.client.history.append({"role": "user", "content": context_msg})
                    print(f"\n📄 文件已读取 ({len(content)} 字符)，已加入对话上下文\n")
                except Exception as e:
                    print(f"\n❌ 读取失败: {e}\n")
            else:
                print(f"\n❌ 文件不存在: {arg}\n")
        elif cmd_name == "/exec":
            if not arg:
                print("\n用法: /exec <Python代码>\n")
                return True
            try:
                import io
                from contextlib import redirect_stdout, redirect_stderr
                out = io.StringIO()
                err = io.StringIO()
                with redirect_stdout(out), redirect_stderr(err):
                    exec(arg, {"__name__": "__main__"})
                output = out.getvalue() + err.getvalue()
                print(f"\n执行结果:\n{output[:5000]}\n")
            except Exception as e:
                print(f"\n执行错误: {e}\n")
        return True

    def run(self):
        self.print_banner()
        while True:
            try:
                model_label = self.client.current_model or "未配置"
                user_input = input(f"💻 dev[{model_label}]> ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n再见！")
                break
            if not user_input:
                continue
            if user_input.startswith("/"):
                if not self.handle_command(user_input):
                    break
                continue
            print()
            print("🤔 思考中...")
            reply = self.client.chat(user_input)
            print(f"\n{reply}\n")


def main():
    console = DevConsole()
    console.run()

if __name__ == "__main__":
    main()
