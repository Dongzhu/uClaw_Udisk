#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
uClaw v4.0 LLM连接器
=====================
支持：
- 智谱AI (GLM-4-Flash免费)
- DeepSeek
- 通义千问
- OpenAI
- Anthropic Claude
- 语义缓存节省Token
"""

import os
import sys
import json
import time
import hashlib
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime


class LLMConnector:
    """LLM统一连接器"""

    def __init__(self, claw_root: Path = None):
        if claw_root is None:
            claw_root = Path(__file__).resolve().parent.parent.parent
        self.claw_root = claw_root
        self.cache_dir = claw_root / "cache_pool" / "llm_cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        self.api_keys = self._load_keys()
        self.default_provider = "zhipuai"
        self.stats = {"total_calls": 0, "cache_hits": 0, "total_tokens": 0}
        self._cache = {}

        # 同步密钥到环境变量
        self._sync_env()

    def _load_keys(self) -> Dict[str, str]:
        """加载API密钥"""
        keys_file = self.claw_root / "config_center" / "api-keys-active.json"
        if keys_file.exists():
            try:
                data = json.loads(keys_file.read_text(encoding="utf-8"))
                if isinstance(data, dict) and not data.get("_uclaw_encrypted"):
                    return {k: v for k, v in data.items() if v}
            except:
                pass
        # 从环境变量加载
        keys = {}
        for provider, env_key in [
            ("zhipuai", "ZHIPUAI_API_KEY"),
            ("deepseek", "DEEPSEEK_API_KEY"),
            ("dashscope", "DASHSCOPE_API_KEY"),
            ("anthropic", "ANTHROPIC_API_KEY"),
            ("openai", "OPENAI_API_KEY"),
        ]:
            if os.environ.get(env_key):
                keys[provider] = os.environ[env_key]
        return keys

    def _sync_env(self):
        """同步密钥到环境变量"""
        provider_env = {
            "zhipuai": "ZHIPUAI_API_KEY",
            "deepseek": "DEEPSEEK_API_KEY",
            "dashscope": "DASHSCOPE_API_KEY",
            "anthropic": "ANTHROPIC_API_KEY",
            "openai": "OPENAI_API_KEY",
        }
        for k, v in self.api_keys.items():
            env_key = provider_env.get(k, f"{k.upper()}_API_KEY")
            os.environ[env_key] = v

    def get_stats(self) -> Dict[str, Any]:
        return {**self.stats, "cache_size": len(self._cache)}

    def _cache_key(self, messages: List[Dict], **kwargs) -> str:
        """生成缓存键"""
        content = json.dumps({"m": messages, "k": kwargs}, sort_keys=True, ensure_ascii=False)
        return hashlib.md5(content.encode("utf-8")).hexdigest()

    def _get_cached(self, key: str) -> Optional[str]:
        if key in self._cache:
            self.stats["cache_hits"] += 1
            return self._cache[key]
        return None

    def _set_cache(self, key: str, value: str):
        self._cache[key] = value
        if len(self._cache) > 1000:
            self._cache = dict(list(self._cache.items())[-500:])

    def chat(self, messages: List[Dict], temperature: float = 0.7, max_tokens: int = 4000, **kwargs) -> str:
        """调用LLM"""
        self.stats["total_calls"] += 1

        # 检查缓存
        cache_key = self._cache_key(messages, temperature=temperature, max_tokens=max_tokens)
        cached = self._get_cached(cache_key)
        if cached:
            return cached

        provider = kwargs.get("provider", self._select_provider())

        try:
            if provider == "zhipuai" and self.api_keys.get("zhipuai"):
                result = self._call_zhipuai(messages, temperature, max_tokens)
            elif provider == "deepseek" and self.api_keys.get("deepseek"):
                result = self._call_openai_compatible(
                    messages, temperature, max_tokens,
                    "https://api.deepseek.com/v1", self.api_keys["deepseek"], "deepseek-chat"
                )
            elif provider == "dashscope" and self.api_keys.get("dashscope"):
                result = self._call_openai_compatible(
                    messages, temperature, max_tokens,
                    "https://dashscope.aliyuncs.com/compatible-mode/v1", self.api_keys["dashscope"], "qwen-plus"
                )
            elif provider == "openai" and self.api_keys.get("openai"):
                result = self._call_openai_compatible(
                    messages, temperature, max_tokens,
                    "https://api.openai.com/v1", self.api_keys["openai"], "gpt-4o-mini"
                )
            else:
                result = self._no_key_response(messages)

            self._set_cache(cache_key, result)
            return result
        except Exception as e:
            return f"[API调用错误: {provider}] {str(e)}"

    def _select_provider(self) -> str:
        """选择可用的提供商"""
        if self.api_keys.get("zhipuai"):
            return "zhipuai"
        for p in ["deepseek", "dashscope", "openai", "anthropic"]:
            if self.api_keys.get(p):
                return p
        return "zhipuai"

    def _call_zhipuai(self, messages: List[Dict], temperature: float, max_tokens: int) -> str:
        """调用智谱AI API"""
        import urllib.request
        api_key = self.api_keys["zhipuai"]
        url = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
        payload = json.dumps({
            "model": "glm-4-flash",
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }).encode("utf-8")
        req = urllib.request.Request(url, data=payload, headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        })
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"]

    def _call_openai_compatible(self, messages: List[Dict], temperature: float, max_tokens: int,
                                 base_url: str, api_key: str, model: str) -> str:
        """调用OpenAI兼容API"""
        import urllib.request
        url = f"{base_url}/chat/completions"
        payload = json.dumps({
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }).encode("utf-8")
        req = urllib.request.Request(url, data=payload, headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        })
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"]

    def _no_key_response(self, messages: List[Dict]) -> str:
        """无API密钥时的响应 - 演示模式：返回模板内容或引导信息"""
        import re
        # 获取用户最后一条消息
        user_msg = ""
        for m in reversed(messages):
            if m.get("role") == "user":
                user_msg = m.get("content", "")
                break
        sys_msg = ""
        for m in messages:
            if m.get("role") == "system":
                sys_msg = m.get("content", "")
                break

        # 检测是否是工具参数生成请求（优先检测，因为system message更明确）
        is_tool_args = "tool argument" in sys_msg.lower() or "tool_args" in sys_msg.lower() or "flat JSON" in sys_msg.lower() or "Return ONLY the JSON object with tool arguments" in sys_msg

        # 检测是否是JSON规划请求
        is_plan_request = ("Return JSON" in sys_msg or "Return ONLY valid JSON" in sys_msg or "plan" in sys_msg.lower()) and not is_tool_args

        if is_plan_request:
            task = user_msg[:200]
            return json.dumps({
                "analysis": f"[Demo Mode] Analyzing task: {task[:100]}",
                "steps": [
                    {"description": "Analyze requirements", "type": "think"},
                    {"description": "Create output file", "type": "action", "tool_name": "write_file",
                     "tool_args": {"path": "output/demo_result.md"}, "llm_generate_args": True},
                    {"description": "Verify output", "type": "verify"},
                    {"description": "Deliver", "type": "deliver"}
                ]
            }, ensure_ascii=False)

        # 如果是工具参数生成请求
        if is_tool_args:
            # 从user_msg中提取path和tool_name
            path_match = re.search(r'"path"\s*:\s*"([^"]+)"', user_msg)
            tool_match = re.search(r'TOOL:\s*(\w+)', user_msg)
            # Extract just the user intent from TASK: line
            task_intent = "demo task"
            tm = re.search(r'TASK:\s*(.+?)(?:\nSTEP:|$)', user_msg, re.DOTALL)
            if tm:
                task_intent = tm.group(1).strip().split('\n')[0][:100]
            path = path_match.group(1) if path_match else "output/result.md"
            tool_name = tool_match.group(1) if tool_match else "write_file"

            if tool_name == "write_file" or path.endswith(('.py','.js','.ts','.sh','.bat')):
                if path.endswith('.py'):
                    # Sanitize task_intent for safe embedding in Python strings
                    safe_task = task_intent.replace('\\','\\\\').replace('"','\\"').replace("'","\\'").replace('\n',' ')
                    return json.dumps({
                        "path": path,
                        "content": '''#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
[Demo Mode] Generated by uClaw v4.0 ACE
Note: Configure API keys (Settings) for full AI-generated code
"""
import sys
from pathlib import Path


def main():
    """Main entry point"""
    print("=" * 50)
    print("  uClaw v4.0 ACE - Demo Mode")
    print("=" * 50)
    print()
    print("Task: ''' + safe_task + '''")
    print()
    print("To enable full AI capabilities:")
    print("  1. Click Settings (gear icon)")
    print("  2. Add a free ZhipuAI API key (open.bigmodel.cn)")
    print("  3. Save and re-run your task")
    print()
    output_dir = Path("output")
    output_dir.mkdir(exist_ok=True)
    print(f"Output directory: {output_dir.resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''
                    }, ensure_ascii=False)
                elif path.endswith('.md'):
                    safe_task_md = task_intent.replace('\\','\\\\').replace('\n',' ')
                    return json.dumps({
                        "path": path,
                        "content": '''# uClaw v4.0 ACE - 输出报告

> **演示模式** - 请在设置中配置API密钥以获得完整AI生成内容。
> 推荐：智谱AI GLM-4-Flash（注册即送免费Token，地址：https://open.bigmodel.cn）

---

## 任务

''' + safe_task_md + '''

## 系统状态

- **版本**: uClaw v4.0 ACE
- **工具**: 14个内置工具已就绪
- **Agent**: 6大王牌Agent（开发/研究/自动化/短剧/设计/量化）
- **模式**: 演示模式（需配置API密钥激活AI生成）

## 快速开始

1. 点击右上角 **设置** 按钮
2. 注册智谱AI并获取免费API Key
3. 填入密钥保存
4. 重新发送任务即可获得完整AI输出

---

*Generated by uClaw ACE v4.0 - 即插即用AI优盘系统*
'''
                    }, ensure_ascii=False)
                elif path.endswith('.html'):
                    return json.dumps({
                        "path": path,
                        "content": '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>uClaw v4.0 ACE</title>
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;min-height:100vh;background:linear-gradient(135deg,#0f0c29,#302b63,#24243e);display:flex;align-items:center;justify-content:center;color:#fff}
.card{text-align:center;padding:48px;background:rgba(255,255,255,0.05);border-radius:20px;border:1px solid rgba(255,215,0,0.3);backdrop-filter:blur(10px);max-width:480px}
.logo{font-size:64px;margin-bottom:16px}
h1{font-size:28px;background:linear-gradient(135deg,#ffd700,#ff8c00);-webkit-background-clip:text;-webkit-text-fill-color:transparent;margin-bottom:8px}
.subtitle{color:rgba(255,255,255,0.7);margin-bottom:24px;line-height:1.6}
.btn{display:inline-block;padding:14px 32px;background:linear-gradient(135deg,#ffd700,#ff8c00);border:none;border-radius:12px;color:#000;font-weight:700;font-size:16px;cursor:pointer;text-decoration:none;transition:transform .2s}
.btn:hover{transform:translateY(-2px);box-shadow:0 8px 24px rgba(255,215,0,0.3)}
.features{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:24px;text-align:left}
.feature{padding:12px;background:rgba(255,255,255,0.05);border-radius:8px;font-size:13px;color:rgba(255,255,255,0.8)}
.feature span{color:#ffd700;font-weight:700}
</style>
</head>
<body>
<div class="card">
<div class="logo">🦞</div>
<h1>uClaw v4.0 ACE</h1>
<p class="subtitle">即插即用AI优盘系统<br>6大王牌Agent · 14个内置工具 · 跨平台运行</p>
<a href="http://127.0.0.1:7860" class="btn">打开控制台</a>
<div class="features">
<div class="feature"><span>👑</span> 开发王 DevKing</div>
<div class="feature"><span>🔬</span> 研究王 ResearchKing</div>
<div class="feature"><span>⚡</span> 自动化王 AutoKing</div>
<div class="feature"><span>🎬</span> 短剧王 DramaKing</div>
<div class="feature"><span>🎨</span> 设计王 DesignKing</div>
<div class="feature"><span>📈</span> 量化王 QuantKing</div>
</div>
</div>
</body>
</html>'''
                    }, ensure_ascii=False)
                else:
                    safe_task_other = task_intent.replace('\\','\\\\').replace('\n',' ')
                    return json.dumps({
                        "path": path,
                        "content": "[Demo Mode] uClaw v4.0 output\n================\n\nFile: " + path + "\nTask: " + safe_task_other + "\n\nConfigure API keys in Settings for full AI-generated content.\n"
                    }, ensure_ascii=False)
            elif tool_name == "run_python":
                safe_task_py = task_intent.replace('\\','\\\\').replace('"','\\"').replace("'","\\'").replace('\n',' ')
                return json.dumps({
                    "code": "#!/usr/bin/env python3\n# -*- coding: utf-8 -*-\n# [Demo Mode] uClaw v4.0 ACE\nprint('uClaw v4.0 ACE - Demo Mode')\nprint('Task: " + safe_task_py + "')\nprint('Configure API keys for full AI capabilities')\n"
                }, ensure_ascii=False)
            else:
                return json.dumps({"note": "demo_mode", "message": "Configure API keys for full output"}, ensure_ascii=False)

        # 默认返回引导信息
        return """[uClaw v4.0 演示模式] 请先配置API密钥以启用完整AI能力。

快速配置：
1. 点击右上角 ⚙️ 设置
2. 添加智谱AI免费API Key（open.bigmodel.cn 注册即送Token）
3. 保存后重新发送任务

当前系统功能正常（14个工具、6大王牌Agent已就绪），仅需API密钥即可激活AI生成能力。"""


if __name__ == "__main__":
    llm = LLMConnector()
    print(f"LLM连接器加载完成")
    print(f"已配置密钥: {list(llm.api_keys.keys())}")
