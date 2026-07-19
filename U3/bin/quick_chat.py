#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
uClaw v3.1 快速对话 - 使用免费极速模型流式输出
零配置，只需openai库
"""

import asyncio
import os
import sys
from pathlib import Path

try:
    from openai import AsyncOpenAI
except ImportError:
    print("[错误] 缺少openai库。请先运行 FULL-INSTALL.bat 一键安装，或执行:")
    print("  python -m pip install openai")
    sys.exit(1)


async def quick_chat():
    proxy_url = os.environ.get("OPENAI_API_BASE", "http://127.0.0.1:40911/v1")
    api_key = os.environ.get("OPENAI_API_KEY", "uclaw-portable-key")
    client = AsyncOpenAI(base_url=proxy_url, api_key=api_key, timeout=30)

    print("="*60)
    print("uClaw v3.1 快速对话 (免费极速模型)")
    print("="*60)
    print("输入 /exit 返回主菜单，/clear 清屏")
    print()

    # 尝试连接免费模型
    free_models = ["qwen-flash", "glm-4-flash", "gpt-4o-mini", "deepseek-v3"]
    model = None
    for m in free_models:
        try:
            await client.chat.completions.create(
                model=m,
                messages=[{"role": "user", "content": "hi"}],
                max_tokens=5,
                timeout=10
            )
            model = m
            print(f"[已连接] 模型: {model}")
            break
        except Exception:
            continue

    if not model:
        print("[提示] 未连接到LiteLLM网关，请先从主菜单启动选项[2]")
        print("       启动后回到此窗口即可对话")
        model = "qwen-flash"  # 仍然尝试

    print()
    history = [{"role": "system", "content": "你是uClaw快速AI助手，回答简洁、友好、有帮助，用中文。"}]

    while True:
        try:
            user_input = input("You> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见！")
            break

        if not user_input:
            continue

        if user_input.startswith("/"):
            cmd = user_input[1:].lower()
            if cmd in ["exit", "quit", "q", "back"]:
                break
            elif cmd in ["clear", "cls"]:
                os.system('cls' if os.name == 'nt' else 'clear')
            continue

        history.append({"role": "user", "content": user_input})

        try:
            print("Assistant> ", end="", flush=True)
            stream = await client.chat.completions.create(
                model=model,
                messages=history[-20:],
                temperature=0.7,
                max_tokens=4096,
                stream=True
            )

            full_reply = ""
            async for chunk in stream:
                if chunk.choices[0].delta.content:
                    content = chunk.choices[0].delta.content
                    print(content, end="", flush=True)
                    full_reply += content
            print("\n")
            history.append({"role": "assistant", "content": full_reply})
        except Exception as e:
            err = str(e)
            if "connect" in err.lower() or "refused" in err.lower():
                print("[错误] 无法连接到LiteLLM网关")
                print("请先从主菜单选择[2]启动LiteLLM网关，并配置API密钥(选项16)")
            else:
                print(f"[错误] {err}")
            print()


if __name__ == "__main__":
    asyncio.run(quick_chat())
