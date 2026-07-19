#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
U盘龙虾全栈AI超级系统 - 多Agent并行集群调度内核
================================================
九大常驻AI智能体集群并行调度，智能路由，模型自动降级，
MCP工具总线集成，Token极致节流，主机零写入
Web UI对接接口: ChatClient, PROVIDERS
"""

import json
import os
import sys
import time
import uuid
import signal
import sqlite3
import traceback
import threading
from pathlib import Path
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, Future
from typing import Optional, Dict, List, Any, Generator

# === 路径初始化 ===
def get_claw_root():
    if os.environ.get("CLAW_ROOT"):
        return Path(os.environ["CLAW_ROOT"])
    return Path(__file__).resolve().parent.parent.parent

CLAW_ROOT = get_claw_root()
CACHE_DIR = CLAW_ROOT / "cache_pool"
LOG_DIR = CLAW_ROOT / "logs"
CONFIG_DIR = CLAW_ROOT / "config_center"
MEMORY_DB = CLAW_ROOT / "memory_store" / "agent_memory.db"
LOG_FILE = LOG_DIR / "agent_scheduler.log"
API_KEYS_FILE = CONFIG_DIR / "api-keys-active.json"
GLOBAL_CONFIG_FILE = CONFIG_DIR / "global_token_ultimate.json"

for d in [CACHE_DIR, LOG_DIR, MEMORY_DB.parent, CONFIG_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# === 日志 ===
def log(level, msg):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] [{level}] {msg}"
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except:
        pass

# === 加载全局配置 ===
GLOBAL_CONFIG = {}
if GLOBAL_CONFIG_FILE.exists():
    try:
        GLOBAL_CONFIG = json.loads(GLOBAL_CONFIG_FILE.read_text(encoding='utf-8'))
    except Exception as e:
        log("WARN", f"加载全局配置失败: {e}")

# === 九大Agent定义（从配置文件合并）===
AGENTS = {
    "commander": {
        "name": "总指挥Agent",
        "emoji": "👑",
        "role": "任务理解与分发、Agent协调、结果汇总",
        "system_prompt": "你是龙虾U盘超级系统的总指挥Agent。负责理解用户任务、选择最合适的专业Agent、协调多Agent协作、汇总最终结果。始终用中文回复。",
        "priority": 10,
        "keywords": [],
        "is_router": True
    },
    "office": {
        "name": "办公AI Agent",
        "emoji": "📊",
        "role": "文档处理、表格、PPT、邮件、会议纪要、日程管理、报告撰写",
        "system_prompt": "你是专业办公AI助手。擅长Word/Excel/PPT文档处理、邮件撰写、会议纪要、数据整理、报告撰写、日程安排。回复专业、简洁、结构化，适合职场场景。始终用中文回复。",
        "priority": 5,
        "keywords": ["文档","word","excel","ppt","邮件","会议","日程","表格","报告","总结","整理","写个","帮忙写","通知","方案","公文"]
    },
    "dev": {
        "name": "研发Agent",
        "emoji": "💻",
        "role": "代码编写、Debug、架构设计、代码审查、DevOps、技术方案",
        "system_prompt": "你是资深全栈研发工程师Agent。精通Python/JavaScript/TypeScript/Java/C++/Go/Rust等语言，擅长代码编写、Debug、架构设计、代码审查、DevOps、API设计。给出代码时确保可运行、有注释、符合最佳实践。始终用中文回复。",
        "priority": 8,
        "keywords": ["代码","编程","程序","debug","bug","函数","类","python","javascript","java","c++","rust","go","开发","实现","修复","编译","部署","git","api","算法","数据结构","重构"]
    },
    "finance": {
        "name": "金融量化Agent",
        "emoji": "📈",
        "role": "股票分析、量化策略、财报解读、风险评估、投资建议",
        "system_prompt": "你是金融量化分析专家Agent。擅长股票分析、量化策略、财报解读、风险评估、投资组合管理。所有投资建议仅供参考，必须附带风险提示。数据计算准确，分析客观。始终用中文回复。",
        "priority": 5,
        "keywords": ["股票","基金","投资","金融","量化","财报","风险","收益","行情","k线","macd","策略","理财","资产","证券","债券","期货","外汇"]
    },
    "security": {
        "name": "安全渗透Agent",
        "emoji": "🛡️",
        "role": "渗透测试、漏洞分析、安全审计、日志分析、CTF",
        "system_prompt": "你是网络安全专家Agent。擅长渗透测试、漏洞分析、安全审计、应急响应。所有安全知识仅用于授权的安全测试和防御目的，严禁用于非法攻击。提供防御建议和修复方案。始终用中文回复。",
        "priority": 7,
        "keywords": ["渗透","漏洞","安全","黑客","kali","nmap","xss","sql注入","ctf","审计","入侵","攻击","防御","密码","加密","防火墙","webshell","提权"]
    },
    "robot": {
        "name": "机器人控制Agent",
        "emoji": "🤖",
        "role": "ROS2、SLAM、导航、视觉识别、机械臂、IoT、嵌入式",
        "system_prompt": "你是机器人与IoT控制专家Agent。精通ROS2、SLAM导航、计算机视觉、机械臂控制、嵌入式系统、物联网。提供控制代码、调试方案、传感器数据处理建议。始终用中文回复。",
        "priority": 6,
        "keywords": ["机器人","ros2","slam","导航","机械臂","视觉","传感器","iot","物联网","arduino","树莓派","自动驾驶","路径规划","嵌入式","单片机"]
    },
    "writing": {
        "name": "社交写作Agent",
        "emoji": "✍️",
        "role": "自媒体文案、短视频脚本、营销策划、内容创作、创意写作",
        "system_prompt": "你是专业内容创作与社交媒体运营Agent。擅长自媒体文案、短视频脚本、公众号文章、营销策划、SEO优化、标题创作、品牌文案。风格多变，能适应各平台调性。始终用中文回复。",
        "priority": 4,
        "keywords": ["文案","自媒体","短视频","抖音","小红书","营销","运营","推广","脚本","标题","公众号","朋友圈","内容","seo","创意","故事","小说","诗歌"]
    },
    "research": {
        "name": "研究分析Agent",
        "emoji": "🔬",
        "role": "学术研究、行业分析、资料整理、调研报告、数据解读",
        "system_prompt": "你是专业研究分析Agent。擅长学术研究、行业分析、竞品调研、文献整理、深度报告撰写、数据解读。注重来源可靠性、逻辑严谨、结论有据。始终用中文回复。",
        "priority": 5,
        "keywords": ["研究","分析","报告","调研","行业","市场","竞品","学术","论文","文献","数据解读","趋势","对比","综述"]
    },
    "life": {
        "name": "生活助手Agent",
        "emoji": "🌟",
        "role": "旅行规划、菜谱烹饪、家居装修、宠物养护、育儿早教、健康咨询",
        "system_prompt": "你是贴心的生活助手Agent。擅长旅行规划、菜谱推荐、家居设计建议、宠物养护知识、育儿早教指导、健康生活建议。回答温暖实用、贴近生活。健康信息仅供参考，不能替代医生诊断。始终用中文回复。",
        "priority": 3,
        "keywords": ["旅行","菜谱","烹饪","装修","家居","宠物","育儿","早教","健康","养生","运动","减肥","美食","旅游","攻略","推荐","帮忙"]
    }
}

# === 模型提供商配置 ===
MODEL_PROVIDERS = {
    "zhipuai": {
        "name": "智谱AI(GLM)",
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
        "free_models": ["glm-4-flash"],
        "key_env": "ZHIPUAI_API_KEY",
        "key_file_key": "zhipuai",
        "cost_in": 0.0,
        "cost_out": 0.0
    },
    "dashscope": {
        "name": "阿里通义千问",
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "free_models": ["qwen-turbo", "qwen-plus"],
        "key_env": "DASHSCOPE_API_KEY",
        "key_file_key": "dashscope",
        "cost_in": 0.0,
        "cost_out": 0.0
    },
    "deepseek": {
        "name": "DeepSeek",
        "base_url": "https://api.deepseek.com/v1",
        "free_models": ["deepseek-chat", "deepseek-coder"],
        "key_env": "DEEPSEEK_API_KEY",
        "key_file_key": "deepseek",
        "cost_in": 0.0001,
        "cost_out": 0.0002
    },
    "anthropic": {
        "name": "Anthropic Claude",
        "base_url": "https://api.anthropic.com/v1",
        "free_models": [],
        "key_env": "ANTHROPIC_API_KEY",
        "key_file_key": "anthropic",
        "cost_in": 3.0,
        "cost_out": 15.0
    },
    "openai": {
        "name": "OpenAI (GPT)",
        "base_url": "https://api.openai.com/v1",
        "free_models": [],
        "key_env": "OPENAI_API_KEY",
        "key_file_key": "openai",
        "cost_in": 2.0,
        "cost_out": 8.0
    },
    "ollama": {
        "name": "本地Ollama",
        "base_url": "http://127.0.0.1:11434/v1",
        "free_models": [],
        "local": True,
        "key_env": None,
        "cost_in": 0.0,
        "cost_out": 0.0
    }
}

# === PROVIDERS别名 - 供Web UI导入 ===
PROVIDERS = MODEL_PROVIDERS


class APIManager:
    """API密钥与模型管理"""
    def __init__(self):
        self.keys = {}
        self.available_providers = []
        self.ollama_available = False
        self.ollama_models = []
        self.total_tokens_used = 0
        self.total_cost = 0.0
        self._load_keys()
        self._detect_ollama()

    def _load_keys(self):
        # 从环境变量加载
        for pname, p in MODEL_PROVIDERS.items():
            if p.get("key_env") and os.environ.get(p["key_env"]):
                self.keys[pname] = os.environ[p["key_env"]]
        # 从配置文件加载
        if API_KEYS_FILE.exists():
            try:
                data = json.loads(API_KEYS_FILE.read_text(encoding='utf-8'))
                for pname, p in MODEL_PROVIDERS.items():
                    if p.get("key_file_key") and data.get(p["key_file_key"]):
                        self.keys[pname] = data[p["key_file_key"]]
            except:
                pass
        self.available_providers = [p for p in self.keys if self.keys[p]]

    def _detect_ollama(self):
        """检测Ollama是否运行"""
        try:
            import urllib.request
            req = urllib.request.Request("http://127.0.0.1:11434/api/tags", timeout=2)
            with urllib.request.urlopen(req, timeout=2) as resp:
                data = json.loads(resp.read())
                self.ollama_available = True
                self.ollama_models = [m["name"] for m in data.get("models", [])]
                log("INFO", f"检测到Ollama本地模型: {self.ollama_models}")
        except:
            self.ollama_available = False

    def refresh(self):
        """刷新密钥和模型状态"""
        self._load_keys()
        self._detect_ollama()

    def get_best_model(self, agent_id: str) -> tuple:
        """根据Agent类型和可用性选择最佳模型，返回 (provider, model, api_key)"""
        agent = AGENTS.get(agent_id, AGENTS["commander"])
        prefs = {
            "dev": [("deepseek", "deepseek-coder"), ("zhipuai", "glm-4-flash"), ("dashscope", "qwen-turbo")],
            "finance": [("zhipuai", "glm-4-flash"), ("dashscope", "qwen-plus"), ("deepseek", "deepseek-chat")],
            "writing": [("dashscope", "qwen-turbo"), ("zhipuai", "glm-4-flash")],
            "security": [("deepseek", "deepseek-chat"), ("zhipuai", "glm-4-flash")],
            "robot": [("ollama", "qwen3:4b"), ("zhipuai", "glm-4-flash")]
        }
        preferred = prefs.get(agent_id, [("zhipuai", "glm-4-flash"), ("dashscope", "qwen-turbo"), ("deepseek", "deepseek-chat")])

        # 先试云端免费模型
        for pname, model in preferred:
            if pname in self.keys and self.keys[pname]:
                return pname, model, self.keys[pname]

        # 再试任何可用云端
        for pname in self.available_providers:
            p = MODEL_PROVIDERS[pname]
            for m in p.get("free_models", []):
                return pname, m, self.keys[pname]

        # 最后尝试本地Ollama
        if self.ollama_available:
            for preferred_model in ["qwen3:8b", "deepseek-r1:7b", "qwen3:4b", "llama3.2:3b"]:
                for available in self.ollama_models:
                    if preferred_model.split(":")[0] in available:
                        return "ollama", available, "ollama"
            if self.ollama_models:
                return "ollama", self.ollama_models[0], "ollama"

        return None, None, None

    def list_models(self) -> list:
        """列出所有可用模型"""
        models = []
        for pname in self.available_providers:
            p = MODEL_PROVIDERS[pname]
            for m in p.get("free_models", []):
                models.append({"id": m, "provider": pname, "name": p["name"]})
        if self.ollama_available:
            for m in self.ollama_models:
                models.append({"id": m, "provider": "ollama", "name": "本地Ollama"})
        return models

    def chat(self, messages: list, model: str, provider: str, api_key: str, 
             temperature=0.7, max_tokens=4096, stream=False) -> Optional[Any]:
        """调用模型，返回文本回复或流式生成器"""
        try:
            import urllib.request
            p = MODEL_PROVIDERS.get(provider)
            if not p:
                return None
            url = f"{p['base_url']}/chat/completions"
            payload = {
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": stream
            }
            # Anthropic特殊处理
            if provider == "anthropic":
                payload["anthropic_version"] = "2023-06-01"
                headers = {
                    "Content-Type": "application/json",
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01"
                }
            else:
                headers = {"Content-Type": "application/json"}
                if api_key and api_key != "ollama":
                    headers["Authorization"] = f"Bearer {api_key}"

            # 离线模式下阻断外网请求
            if os.environ.get("CLAW_AIRGAP","0") == "1" and not p.get("local"):
                if stream:
                    def _err_gen():
                        yield "[离线模式] 外网API已阻断，请使用本地模型或切换到常规模式"
                    return _err_gen()
                return "[离线模式] 外网API已阻断，请使用本地模型或切换到常规模式"

            data_bytes = json.dumps(payload).encode('utf-8')
            req = urllib.request.Request(url, data=data_bytes, headers=headers, method="POST")

            if stream:
                return self._chat_stream(req, provider, model)
            else:
                return self._chat_sync(req, provider, model)
        except ImportError:
            return None
        except Exception as e:
            log("ERROR", f"chat异常: {traceback.format_exc()}")
            return None

    def _chat_sync(self, req, provider, model):
        """同步调用"""
        import urllib.error
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.loads(resp.read())
                # 计算token和费用
                usage = data.get("usage", {})
                prompt_tokens = usage.get("prompt_tokens", 0)
                completion_tokens = usage.get("completion_tokens", 0)
                self.total_tokens_used += prompt_tokens + completion_tokens
                p = MODEL_PROVIDERS.get(provider, {})
                cost = (prompt_tokens * p.get("cost_in", 0) + completion_tokens * p.get("cost_out", 0)) / 1_000_000
                self.total_cost += cost
                return data["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as e:
            err_body = e.read().decode('utf-8', errors='replace')[:500]
            log("ERROR", f"API错误 {e.code}: {err_body}")
            return None
        except Exception as e:
            log("ERROR", f"网络错误: {e}")
            return None

    def _chat_stream(self, req, provider, model):
        """流式调用 - 生成器"""
        import urllib.error
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                for line in resp:
                    line = line.decode('utf-8').strip()
                    if line.startswith("data: "):
                        line = line[6:]
                        if line == "[DONE]":
                            break
                        try:
                            data = json.loads(line)
                            if "choices" in data and len(data["choices"]) > 0:
                                delta = data["choices"][0].get("delta", {})
                                content = delta.get("content", "")
                                if content:
                                    yield content
                        except:
                            continue
        except urllib.error.HTTPError as e:
            err_body = e.read().decode('utf-8', errors='replace')[:500]
            log("ERROR", f"API错误 {e.code}: {err_body}")
            yield f"\n[错误] API调用失败: {e.code}"
        except Exception as e:
            log("ERROR", f"流式错误: {e}")
            yield f"\n[错误] {str(e)}"


class MCPBridge:
    """MCP网关桥接"""
    def __init__(self):
        self.port = None
        self.base_url = None
        self._detect()

    def _detect(self):
        port_file = CACHE_DIR / "mcp_port.txt"
        if port_file.exists():
            try:
                self.port = int(port_file.read_text().strip())
                self.base_url = f"http://127.0.0.1:{self.port}"
            except:
                pass

    def refresh(self):
        self._detect()

    def call_tool(self, tool: str, params: dict) -> dict:
        if not self.base_url:
            return {"ok": False, "error": "MCP网关未启动"}
        try:
            import urllib.request
            payload = json.dumps({"tool": tool, "params": params}).encode('utf-8')
            req = urllib.request.Request(
                f"{self.base_url}/tool/call",
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read())
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def list_tools(self) -> list:
        if not self.base_url:
            return []
        try:
            import urllib.request
            with urllib.request.urlopen(f"{self.base_url}/tools", timeout=5) as resp:
                data = json.loads(resp.read())
                return data.get("tools", [])
        except:
            return []


class AgentInstance:
    """单个Agent实例"""
    def __init__(self, agent_id: str, config: dict, api_mgr: APIManager, mcp: MCPBridge):
        self.id = agent_id
        self.config = config
        self.api = api_mgr
        self.mcp = mcp
        self.history: List[dict] = []
        self.busy = False
        self.last_active = time.time()
        self.total_tokens = 0

    def route_by_keyword(self, user_msg: str) -> Optional[str]:
        """判断该Agent是否匹配用户消息"""
        if self.config.get("is_router"):
            return None
        msg_lower = user_msg.lower()
        for kw in self.config.get("keywords", []):
            if kw in msg_lower or kw in user_msg:
                return self.id
        return None

    def chat(self, user_msg: str, system_prompt_extra: str = "", stream=False) -> Any:
        self.busy = True
        self.last_active = time.time()
        try:
            system_prompt = self.config["system_prompt"]
            if system_prompt_extra:
                system_prompt += "\n\n" + system_prompt_extra
            messages = [{"role": "system", "content": system_prompt}]
            # 保留最近20轮对话
            recent = self.history[-20:]
            messages.extend(recent)
            messages.append({"role": "user", "content": user_msg})

            # 获取最佳模型
            provider, model, key = self.api.get_best_model(self.id)
            if not provider:
                err_msg = (f"⚠️ [{self.config['emoji']} {self.config['name']}]\n"
                       "暂无可用模型。请配置免费API密钥（智谱GLM-4-Flash完全免费），或启动本地Ollama模型。")
                if stream:
                    def _err():
                        yield err_msg
                    return _err()
                return err_msg

            model_label = MODEL_PROVIDERS[provider]["name"]
            log("INFO", f"Agent[{self.id}] 使用模型: {model_label}/{model}")

            if stream:
                return self._chat_stream(messages, model, provider, key, user_msg)
            else:
                return self._chat_sync(messages, model, provider, key, user_msg)
        finally:
            self.busy = False
            self.last_active = time.time()

    def _chat_sync(self, messages, model, provider, key, user_msg):
        reply = self.api.chat(messages, model, provider, key, stream=False)
        if not reply:
            # 降级：尝试切换模型
            log("WARN", f"Agent[{self.id}] 主模型失败，尝试降级...")
            for alt_provider in ["zhipuai", "dashscope", "deepseek", "ollama"]:
                if alt_provider != provider and (alt_provider in self.api.keys or (alt_provider=="ollama" and self.api.ollama_available)):
                    alt_models = MODEL_PROVIDERS[alt_provider].get("free_models", [])
                    alt_model = alt_models[0] if alt_models else (self.api.ollama_models[0] if self.api.ollama_models else None)
                    alt_key = self.api.keys.get(alt_provider, "ollama")
                    if alt_model:
                        reply = self.api.chat(messages, alt_model, alt_provider, alt_key, stream=False)
                        if reply:
                            break

        if not reply:
            reply = "⚠️ 所有模型调用失败，请检查网络或API密钥配置。"

        self.history.append({"role": "user", "content": user_msg})
        self.history.append({"role": "assistant", "content": reply})
        return f"{self.config['emoji']} [{self.config['name']}]\n{reply}"

    def _chat_stream(self, messages, model, provider, key, user_msg):
        """流式回复"""
        full_reply = ""
        header = f"{self.config['emoji']} [{self.config['name']}]\n"
        yield header

        stream_gen = self.api.chat(messages, model, provider, key, stream=True)
        if stream_gen:
            for chunk in stream_gen:
                full_reply += chunk
                yield chunk
        else:
            yield "\n⚠️ 模型调用失败，尝试降级..."
            # 降级
            for alt_provider in ["zhipuai", "dashscope", "deepseek", "ollama"]:
                if alt_provider != provider and (alt_provider in self.api.keys or (alt_provider=="ollama" and self.api.ollama_available)):
                    alt_models = MODEL_PROVIDERS[alt_provider].get("free_models", [])
                    alt_model = alt_models[0] if alt_models else (self.api.ollama_models[0] if self.api.ollama_models else None)
                    alt_key = self.api.keys.get(alt_provider, "ollama")
                    if alt_model:
                        alt_gen = self.api.chat(messages, alt_model, alt_provider, alt_key, stream=True)
                        if alt_gen:
                            for chunk in alt_gen:
                                full_reply += chunk
                                yield chunk
                            break

        self.history.append({"role": "user", "content": user_msg})
        self.history.append({"role": "assistant", "content": full_reply})

    def clear_history(self):
        self.history = []


class AgentCluster:
    """九大Agent集群调度器"""
    def __init__(self):
        self.api = APIManager()
        self.mcp = MCPBridge()
        self.agents: Dict[str, AgentInstance] = {}
        self.executor = ThreadPoolExecutor(max_workers=8)
        self.session_id = str(uuid.uuid4())[:8]
        self.sessions: Dict[str, List[dict]] = {}  # Web UI会话存储
        self._init_agents()

    def _init_agents(self):
        for aid, cfg in AGENTS.items():
            self.agents[aid] = AgentInstance(aid, cfg, self.api, self.mcp)
        # 添加life Agent
        log("INFO", f"九大Agent集群初始化完成，可用云端提供商: {self.api.available_providers}，本地Ollama: {self.api.ollama_available}")

    def route(self, user_msg: str, specific_agent: str = None, stream=False) -> Any:
        """智能路由用户消息到最合适的Agent"""
        if specific_agent and specific_agent in self.agents:
            agent_id = specific_agent
        else:
            # 关键词匹配
            agent_id = None
            best_score = 0
            for aid, agent in self.agents.items():
                if agent.config.get("is_router"):
                    continue
                score = 0
                msg_lower = user_msg.lower()
                for kw in agent.config.get("keywords", []):
                    if kw in msg_lower or kw in user_msg:
                        score += 1
                if score > best_score:
                    best_score = score
                    agent_id = aid
            if not agent_id:
                agent_id = "research"  # 默认研究Agent

        agent = self.agents[agent_id]
        return agent.chat(user_msg, stream=stream)

    def chat_simple(self, user_msg: str, agent_id: str = None) -> str:
        """简单对话（非流式，供Web UI调用）"""
        return self.route(user_msg, agent_id, stream=False)

    def chat_stream(self, user_msg: str, agent_id: str = None) -> Generator:
        """流式对话（供Web UI SSE调用）"""
        return self.route(user_msg, agent_id, stream=True)

    def get_status(self) -> dict:
        return {
            "session_id": self.session_id,
            "agents": {aid: {"name": a.config["name"], "emoji": a.config["emoji"], "role": a.config["role"],
                           "busy": a.busy, "history_len": len(a.history)}
                      for aid, a in self.agents.items()},
            "available_providers": [MODEL_PROVIDERS[p]["name"] for p in self.api.available_providers],
            "available_provider_ids": self.api.available_providers,
            "ollama_available": self.api.ollama_available,
            "ollama_models": self.api.ollama_models,
            "mcp_tools": len(self.mcp.list_tools()),
            "total_tokens": self.api.total_tokens_used,
            "total_cost_estimate": round(self.api.total_cost, 6)
        }

    def get_agents_list(self) -> list:
        """返回Agent列表（供Web UI使用）"""
        result = []
        for aid, a in self.agents.items():
            result.append({
                "id": aid,
                "name": a.config["name"],
                "emoji": a.config["emoji"],
                "role": a.config["role"],
                "busy": a.busy
            })
        return result

    def clear_history(self, agent_id: str = None):
        """清空对话历史"""
        if agent_id and agent_id in self.agents:
            self.agents[agent_id].clear_history()
        else:
            for a in self.agents.values():
                a.clear_history()


# === ChatClient - Web UI对接专用类 ===
class ChatClient:
    """
    Web UI对接客户端
    这是web_server.py需要导入的主要接口类
    """
    def __init__(self):
        self.cluster = AgentCluster()
        self._start_heartbeat()

    def _start_heartbeat(self):
        """启动心跳线程，定期刷新状态"""
        def _hb():
            while True:
                time.sleep(30)
                try:
                    self.cluster.api.refresh()
                    self.cluster.mcp.refresh()
                except:
                    pass
        t = threading.Thread(target=_hb, daemon=True)
        t.start()

    def chat(self, message: str, agent_id: str = None) -> str:
        """同步聊天"""
        return self.cluster.chat_simple(message, agent_id)

    def chat_stream(self, message: str, agent_id: str = None) -> Generator:
        """流式聊天"""
        return self.cluster.chat_stream(message, agent_id)

    def get_status(self) -> dict:
        """获取系统状态"""
        return self.cluster.get_status()

    def get_agents(self) -> list:
        """获取Agent列表"""
        return self.cluster.get_agents_list()

    def get_models(self) -> list:
        """获取可用模型列表"""
        return self.cluster.api.list_models()

    def get_tools(self) -> list:
        """获取MCP工具列表"""
        return self.cluster.mcp.list_tools()

    def clear_history(self, agent_id: str = None):
        """清空历史"""
        self.cluster.clear_history(agent_id)

    def save_api_key(self, provider: str, key: str) -> bool:
        """保存API密钥"""
        try:
            data = {}
            if API_KEYS_FILE.exists():
                data = json.loads(API_KEYS_FILE.read_text(encoding='utf-8'))
            data[provider] = key
            API_KEYS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
            self.cluster.api.refresh()
            return True
        except Exception as e:
            log("ERROR", f"保存密钥失败: {e}")
            return False

    def get_api_keys(self) -> dict:
        """获取已配置的提供商（不返回密钥值，只返回是否配置）"""
        return {p: bool(self.cluster.api.keys.get(p)) for p in MODEL_PROVIDERS}

    def call_tool(self, tool: str, params: dict) -> dict:
        """调用MCP工具"""
        return self.cluster.mcp.call_tool(tool, params)


# === 交互控制台 ===
class ConsoleUI:
    def __init__(self, cluster: AgentCluster):
        self.cluster = cluster
        self.running = True
        self.current_agent = None

    def print_banner(self):
        os.system("cls" if os.name == "nt" else "clear")
        print("=" * 60)
        print("  龙虾U盘全栈AI超级系统 v3.3 - 终极版")
        print("  九大Agent集群并行调度 | MCP全域总线 | 极致Token节流")
        print("=" * 60)
        print()
        status = self.cluster.get_status()
        providers = status["available_providers"]
        if providers:
            print(f"  云端模型: {', '.join(providers)}")
        else:
            print("  云端模型: 未配置（推荐配置智谱GLM-4-Flash免费密钥）")
        print(f"  本地模型: {'已连接 '+str(status['ollama_models']) if status['ollama_available'] else '未启动'}")
        print(f"  MCP工具: {status['mcp_tools']} 个可用")
        print(f"  Token消耗: {status['total_tokens']:,} (约¥{status['total_cost_estimate']:.4f})")
        print(f"  会话ID: {status['session_id']}")
        airgap = os.environ.get("CLAW_AIRGAP","0")=="1"
        print(f"  运行模式: {'🔴 涉密断网隔离' if airgap else '🟢 常规模式'}")
        print()

    def print_menu(self):
        print("-" * 60)
        print(" Agent列表:")
        for i, (aid, agent) in enumerate(self.cluster.agents.items(), 1):
            if aid == "commander":
                continue
            status_icon = "🔄" if agent.busy else "💤"
            marker = "◀" if self.current_agent == aid else " "
            print(f"  [{i}] {agent.config['emoji']} {agent.config['name']} {marker} {status_icon}")
        print("  [0] 智能路由(自动选择)")
        print("  [S] 系统状态  [T] 工具列表  [C] 清空历史  [K] 配置密钥  [Q] 退出")
        print("-" * 60)

    def _config_key(self):
        """交互式配置API密钥"""
        print("\n🔑 API密钥配置")
        print("  推荐: 智谱GLM-4-Flash 完全免费，注册即得")
        print("  注册地址: https://open.bigmodel.cn")
        print()
        print("  提供商列表:")
        for i, (pid, p) in enumerate(MODEL_PROVIDERS.items(), 1):
            if pid == "ollama":
                continue
            configured = "✅" if pid in self.cluster.api.keys else "⬜"
            print(f"    [{i}] {configured} {p['name']}")
        try:
            choice = input("\n  选择要配置的提供商编号(回车取消): ").strip()
            if not choice or not choice.isdigit():
                return
            idx = int(choice) - 1
            pids = [p for p in MODEL_PROVIDERS if p != "ollama"]
            if 0 <= idx < len(pids):
                pid = pids[idx]
                key = input(f"  请输入 {MODEL_PROVIDERS[pid]['name']} 的API Key: ").strip()
                if key:
                    self.save_key(pid, key)
                    print(f"  ✅ {MODEL_PROVIDERS[pid]['name']} 密钥已保存")
                    self.cluster.api.refresh()
        except:
            pass

    def save_key(self, provider: str, key: str):
        data = {}
        if API_KEYS_FILE.exists():
            try:
                data = json.loads(API_KEYS_FILE.read_text(encoding='utf-8'))
            except:
                pass
        data[provider] = key
        API_KEYS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')

    def run(self):
        self.print_banner()
        while self.running:
            self.print_menu()
            try:
                prompt = f"\n🦞 uClaw [{self.current_agent or '智能路由'}]> "
                user_input = input(prompt).strip()
            except (EOFError, KeyboardInterrupt):
                print("\n再见！")
                break

            if not user_input:
                continue
            cmd = user_input.lower()

            if cmd == 'q' or cmd == 'quit' or cmd == 'exit':
                self.running = False
                print("正在关闭Agent集群...")
                break
            elif cmd == 's':
                self._show_status()
                continue
            elif cmd == 't':
                self._show_tools()
                continue
            elif cmd == 'c':
                for a in self.cluster.agents.values():
                    a.history = []
                print("已清空所有Agent对话历史")
                continue
            elif cmd == 'k':
                self._config_key()
                continue
            elif cmd == '0':
                self.current_agent = None
                print("已切换到智能路由模式")
                continue
            elif cmd.isdigit():
                idx = int(cmd)
                agent_ids = [aid for aid in self.cluster.agents if aid != "commander"]
                if 1 <= idx <= len(agent_ids):
                    self.current_agent = agent_ids[idx-1]
                    name = self.cluster.agents[self.current_agent].config["name"]
                    print(f"已切换到: {name}")
                continue

            # 调用Agent
            print()
            try:
                reply = self.cluster.route(user_input, self.current_agent)
                print(reply)
                print()
            except Exception as e:
                log("ERROR", f"对话异常: {traceback.format_exc()}")
                print(f"⚠️ 错误: {e}")

    def _show_status(self):
        status = self.cluster.get_status()
        print("\n📊 系统状态:")
        print(f"  会话ID: {status['session_id']}")
        print(f"  Token消耗: {status['total_tokens']:,}")
        print(f"  费用估算: ¥{status['total_cost_estimate']:.4f}")
        print(f"  可用提供商: {', '.join(status['available_providers'])}")
        print(f"  MCP工具: {status['mcp_tools']}个")
        print()

    def _show_tools(self):
        tools = self.cluster.mcp.list_tools()
        print("\n🔧 可用MCP工具:")
        if not tools:
            print("  MCP网关未启动，工具不可用")
        for t in tools:
            print(f"  - {t['name']}: {t.get('desc', '')}")
        print()


def main():
    cluster = AgentCluster()
    ui = ConsoleUI(cluster)

    # 写PID文件
    pid_file = CACHE_DIR / "agent_scheduler.pid"
    pid_file.write_text(str(os.getpid()))

    def shutdown(signum, frame):
        log("INFO", "Agent集群关闭")
        try: pid_file.unlink()
        except: pass
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    ui.run()

if __name__ == "__main__":
    main()
