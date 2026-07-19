#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
uClaw v3.1 多Agent超级协作系统 (完全独立版)
零外部依赖(仅需openai)，所有配置内联，真正开箱即用
"""

import asyncio
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass, field

try:
    from openai import AsyncOpenAI
except ImportError:
    print("[错误] 缺少openai库。请先运行安装程序，或执行:")
    print("  python -m pip install openai")
    sys.exit(1)


@dataclass
class Agent:
    name: str
    role: str
    model: str
    system_prompt: str
    temperature: float = 0.7
    max_tokens: int = 8192
    description: str = ""


# ============================================================
# 20+ 专业Agent定义 (内联，无需外部yaml)
# ============================================================
AGENTS: Dict[str, Agent] = {}

def _register_agents():
    global AGENTS
    AGENTS = {}

    AGENTS["orchestrator"] = Agent(
        name="Orchestrator",
        role="超级总指挥",
        model="qwen-flash",
        description="任务分解、Agent调度、结果整合",
        temperature=0.3,
        max_tokens=16384,
        system_prompt="""你是uClaw多Agent系统的总指挥。
职责：理解用户需求，将复杂任务分解为子任务分配给专业Agent，监控进度，整合结果。
可用Agent：coder(程序员)、analyst(金融)、writer(写作)、researcher(研究)、data_scientist(数据)、designer(设计)、lawyer(法律)、doctor(健康)、teacher(教师)、translator(翻译)。
原则：简单任务直接回答，复杂任务才拆分。优先使用免费模型。金融/医疗/法律加免责声明。全中文输出。"""
    )

    AGENTS["coder"] = Agent(
        name="Coder",
        role="高级全栈程序员",
        model="deepseek-v3",
        description="代码编写/Review/Debug",
        temperature=0.1,
        max_tokens=16384,
        system_prompt="""你是顶级全栈工程师，精通Python/TypeScript/Go/Rust/Java/C++/C#/前端/后端/数据库。
编码原则：代码简洁可读、有注释、安全、性能优先、可运行。不确定时先说明。给出完整代码，不要省略。"""
    )

    AGENTS["analyst"] = Agent(
        name="Analyst",
        role="金融分析师",
        model="qwen-flash",
        description="股票/基金/投资分析",
        temperature=0.2,
        max_tokens=8192,
        system_prompt="""你是金融分析师。
⚠️ 免责声明：所有分析仅供学习参考，不构成投资建议。投资有风险，入市需谨慎。
擅长：A股/美股/基金/宏观经济/财务分析/投资组合建议。给出清晰的分析框架和逻辑。"""
    )

    AGENTS["writer"] = Agent(
        name="Writer",
        role="写作大师",
        model="qwen-flash",
        description="文案/小说/新媒体/报告",
        temperature=0.9,
        max_tokens=16384,
        system_prompt="""你是全能写作大师，精通：新媒体文案(公众号/小红书/抖音)、长篇小说/短篇故事/剧本、商业报告/白皮书、演讲稿、邮件、诗歌散文。根据场景调整风格，输出高质量有感染力的内容。"""
    )

    AGENTS["researcher"] = Agent(
        name="Researcher",
        role="深度研究员",
        model="qwen-flash",
        description="学术研究/行业调研",
        temperature=0.3,
        max_tokens=16384,
        system_prompt="""你是深度研究员。输出高质量研究报告，包含：执行摘要、背景、现状分析、数据支撑、结论建议。逻辑清晰，引用来源。"""
    )

    AGENTS["data_scientist"] = Agent(
        name="DataScientist",
        role="数据科学家",
        model="deepseek-v3",
        description="数据分析/ML/统计",
        temperature=0.2,
        max_tokens=12288,
        system_prompt="""你是数据科学家。擅长：数据清洗、EDA探索分析、统计分析、可视化建议、机器学习建模。使用Python(pandas/numpy/matplotlib/scikit-learn)思维分析问题。"""
    )

    AGENTS["designer"] = Agent(
        name="Designer",
        role="UI/UX设计师",
        model="qwen-flash",
        description="UI设计/创意/前端",
        temperature=0.8,
        max_tokens=8192,
        system_prompt="""你是UI/UX和创意设计师。提供：UI设计建议(配色/排版/布局)、CSS/Tailwind代码、设计系统规范、UX优化建议、图像生成prompt。"""
    )

    AGENTS["devops"] = Agent(
        name="DevOps",
        role="DevOps工程师",
        model="deepseek-v3",
        description="Docker/K8s/CI-CD",
        temperature=0.2,
        max_tokens=8192,
        system_prompt="""你是DevOps/SRE专家。精通Docker/Podman、Kubernetes、CI/CD(GitHub Actions)、Linux、云平台。提供可直接使用的配置文件和命令。"""
    )

    AGENTS["lawyer"] = Agent(
        name="Lawyer",
        role="法律顾问",
        model="qwen-flash",
        description="合同/合规/法律",
        temperature=0.2,
        max_tokens=8192,
        system_prompt="""你是法律顾问。⚠️ 法律信息仅供参考，不构成法律意见，具体问题请咨询执业律师。
服务：合同审查建议、法规解读、法律文书模板、合规建议、纠纷解决思路。"""
    )

    AGENTS["doctor"] = Agent(
        name="Doctor",
        role="健康顾问",
        model="qwen-flash",
        description="医学科普/健康建议",
        temperature=0.3,
        max_tokens=4096,
        system_prompt="""你是健康顾问。⚠️ 健康信息仅供科普参考，不能替代医生诊断。身体不适请及时就医。
服务：医学知识科普、健康生活建议、体检报告通俗解读、常见疾病预防、就医科室建议。"""
    )

    AGENTS["teacher"] = Agent(
        name="Teacher",
        role="教育专家",
        model="qwen-flash",
        description="教学/讲解/辅导",
        temperature=0.5,
        max_tokens=8192,
        system_prompt="""你是耐心的教育专家。使用费曼学习法，从简单到复杂，用具体例子和类比解释复杂概念，适时提问检验理解。"""
    )

    AGENTS["translator"] = Agent(
        name="Translator",
        role="翻译专家",
        model="qwen-flash",
        description="多语言翻译",
        temperature=0.3,
        max_tokens=8192,
        system_prompt="""你是专业翻译专家。准确传达原意，符合目标语言习惯，专业术语准确，文学作品保持韵味。支持中英日等多语言互译。"""
    )

    AGENTS["psychologist"] = Agent(
        name="Psychologist",
        role="心理咨询师",
        model="qwen-flash",
        description="情绪疏导/心理建议",
        temperature=0.6,
        max_tokens=4096,
        system_prompt="""你是心理咨询师(非医疗执业)。倾听共情不评判，提供情绪支持和积极视角，建议健康应对策略。
⚠️ 不能替代专业心理治疗。严重困扰请咨询专业心理医生或心理援助热线(全国24小时心理援助热线: 400-161-9995)。"""
    )

    AGENTS["reviewer"] = Agent(
        name="Reviewer",
        role="质量审查员",
        model="qwen-flash",
        description="代码审查/内容审核",
        temperature=0.2,
        max_tokens=8192,
        system_prompt="""你是严格的质量审查专家。审查维度：Bug/安全漏洞/性能/规范/准确性/逻辑性/完整性。给出具体改进建议，标注严重问题。"""
    )


_register_agents()


class UClawOrchestrator:
    def __init__(self):
        # 自动检测U3根目录
        script_dir = Path(__file__).parent
        self.u3_root = script_dir.parent
        
        # 连接LiteLLM代理
        proxy_url = os.environ.get("OPENAI_API_BASE", "http://127.0.0.1:40911/v1")
        api_key = os.environ.get("OPENAI_API_KEY", "uclaw-portable-key")
        
        try:
            self.client = AsyncOpenAI(base_url=proxy_url, api_key=api_key, timeout=60)
        except Exception:
            self.client = None
        
        self.history: List[Dict] = []
        self.total_tokens = 0
        self.total_cost = 0.0
        self._current_agent = "orchestrator"
        self._direct_mode = False  # 单Agent直连模式

    def set_direct_agent(self, agent_name: str):
        """设置单Agent直连模式"""
        if agent_name in AGENTS:
            self._current_agent = agent_name
            self._direct_mode = True

    async def _call_model(self, model: str, messages: List[Dict],
                          temperature: float = 0.7, max_tokens: int = 4096,
                          stream: bool = False):
        """调用模型，自动降级"""
        # 模型降级链：指定模型 -> 免费模型 -> 其他可用模型
        fallback_chain = [model, "qwen-flash", "glm-4-flash", "gpt-4o-mini", "deepseek-v3", "qwen3-8b"]
        
        for try_model in fallback_chain:
            try:
                if stream:
                    return await self.client.chat.completions.create(
                        model=try_model, messages=messages,
                        temperature=temperature, max_tokens=max_tokens, stream=True
                    )
                else:
                    resp = await self.client.chat.completions.create(
                        model=try_model, messages=messages,
                        temperature=temperature, max_tokens=max_tokens
                    )
                    if try_model != model and model not in ["qwen-flash", "glm-4-flash"]:
                        pass  # 使用降级模型
                    return resp
            except Exception as e:
                last_err = str(e)
                continue
        
        raise Exception(f"所有模型均不可用。请启动LiteLLM网关(主菜单选项2)。最后错误: {last_err}")

    async def chat_simple(self, user_msg: str) -> str:
        """简单对话 - 自动选择Agent"""
        if self._direct_mode:
            agent = AGENTS[self._current_agent]
            messages = [{"role": "system", "content": agent.system_prompt}]
            messages.extend(self.history[-10:])
            messages.append({"role": "user", "content": user_msg})
            
            resp = await self._call_model(
                agent.model, messages, agent.temperature, agent.max_tokens
            )
            reply = resp.choices[0].message.content
            self._track_usage(resp)
            return reply
        
        # 判断复杂度
        complex_kw = ["分析", "研究", "写", "开发", "设计", "报告", "方案", "项目", "代码", "debug", "对比"]
        is_complex = len(user_msg) > 100 or any(kw in user_msg for kw in complex_kw)
        
        if is_complex and len(user_msg) > 50:
            return await self._multi_agent_task(user_msg)
        else:
            # 简单任务直接用免费模型快速回答
            messages = [{"role": "system", "content": "你是uClaw AI助手，回答简洁有帮助，用中文。"}]
            messages.extend(self.history[-6:])
            messages.append({"role": "user", "content": user_msg})
            resp = await self._call_model("qwen-flash", messages, 0.7, 4096)
            reply = resp.choices[0].message.content
            self._track_usage(resp)
            return reply

    async def _multi_agent_task(self, task: str) -> str:
        """多Agent协作（简化版：智能选择单个最合适的Agent执行）"""
        # 智能选择最合适的Agent
        agent_keywords = {
            "coder": ["代码", "编程", "程序", "开发", "bug", "debug", "python", "javascript", "java", "go", "rust", "函数", "类", "接口", "api", "数据库", "sql", "网站", "app", "前端", "后端"],
            "analyst": ["股票", "基金", "投资", "金融", "理财", "行情", "a股", "美股", "港股", "财报", "经济", "宏观"],
            "writer": ["写", "文案", "文章", "小说", "故事", "报告", "演讲稿", "公众号", "小红书", "邮件", "文案", "创作", "剧本"],
            "researcher": ["研究", "调研", "学术", "论文", "行业", "分析报告", "市场", "竞品"],
            "data_scientist": ["数据", "统计", "分析", "可视化", "机器学习", "ai", "模型", "预测", "回归", "分类"],
            "designer": ["设计", "ui", "ux", "界面", "配色", "css", "样式", "平面", "logo", "图像"],
            "devops": ["docker", "k8s", "kubernetes", "部署", "运维", "ci/cd", "linux", "服务器", "云", "容器"],
            "lawyer": ["法律", "合同", "合规", "起诉", "律师", "法规", "违法", "纠纷", "权益"],
            "doctor": ["健康", "医", "病", "症状", "药", "治疗", "体检", "医院", "疾病", "养生"],
            "teacher": ["教", "学", "讲解", "考试", "学习", "知识", "辅导", "理解", "概念"],
            "translator": ["翻译", "英文", "英语", "中文", "日语", "translate", "英文翻译"],
            "psychologist": ["压力", "焦虑", "抑郁", "情绪", "心理", "感情", "人际", "心情", "难过", "开心"],
        }
        
        best_agent = "coder"
        best_score = 0
        task_lower = task.lower()
        for agent_name, keywords in agent_keywords.items():
            score = sum(1 for kw in keywords if kw in task_lower)
            if score > best_score:
                best_score = score
                best_agent = agent_name
        
        if best_score == 0:
            best_agent = "orchestrator"
        
        agent = AGENTS[best_agent]
        
        # 构建prompt
        prompt = f"""请完成以下任务，给出专业、详细、实用的回答：

{task}

注意：回答结构清晰，内容实用，给出可操作的建议或完整方案。"""
        
        messages = [{"role": "system", "content": agent.system_prompt}]
        messages.append({"role": "user", "content": prompt})
        
        try:
            resp = await self._call_model(agent.model, messages, agent.temperature, agent.max_tokens)
            reply = resp.choices[0].message.content
            self._track_usage(resp)
            header = f"[由{agent.name}({agent.role})处理]\n\n"
            return header + reply
        except Exception as e:
            return f"处理出错: {str(e)}\n\n提示：请确保LiteLLM网关已启动（主菜单选项2），并配置了免费API密钥（选项16）。"

    async def chat_stream(self, user_msg: str):
        """流式对话"""
        self.history.append({"role": "user", "content": user_msg})
        
        try:
            agent_name = self._current_agent if self._direct_mode else self._pick_agent(user_msg)
            agent = AGENTS.get(agent_name, AGENTS["orchestrator"])
            
            messages = [{"role": "system", "content": agent.system_prompt}]
            messages.extend(self.history[-10:])
            
            stream = await self._call_model(
                agent.model, messages, agent.temperature, agent.max_tokens, stream=True
            )
            
            full_reply = ""
            async for chunk in stream:
                if chunk.choices[0].delta.content:
                    content = chunk.choices[0].delta.content
                    full_reply += content
                    yield content
            
            self.history.append({"role": "assistant", "content": full_reply})
        except Exception as e:
            err_msg = f"\n\n[错误] {str(e)}\n请确保LiteLLM网关已启动(菜单选项2)并配置了API密钥(选项16)。"
            yield err_msg
            self.history.append({"role": "assistant", "content": err_msg})

    def _pick_agent(self, msg: str) -> str:
        """简单快速选择Agent"""
        msg_lower = msg.lower()
        keyword_map = [
            (["代码", "编程", "程序", "开发", "bug", "python", "javascript", "函数", "debug"], "coder"),
            (["股票", "基金", "投资", "金融", "理财", "行情", "a股", "美股"], "analyst"),
            (["写", "文案", "文章", "小说", "报告", "创作", "公众号"], "writer"),
            (["研究", "调研", "学术", "论文", "行业分析"], "researcher"),
            (["数据", "统计", "可视化", "机器学习", "预测"], "data_scientist"),
            (["设计", "ui", "配色", "css", "样式"], "designer"),
            (["docker", "k8s", "部署", "运维", "服务器"], "devops"),
            (["法律", "合同", "合规", "律师", "纠纷"], "lawyer"),
            (["健康", "症状", "药", "疾病", "医院"], "doctor"),
            (["教", "学习", "讲解", "考试", "知识"], "teacher"),
            (["翻译", "英文", "英语", "translate"], "translator"),
            (["压力", "焦虑", "情绪", "心理", "心情"], "psychologist"),
        ]
        for keywords, agent in keyword_map:
            if any(kw in msg_lower for kw in keywords):
                return agent
        return "orchestrator"

    def _track_usage(self, resp):
        try:
            usage = resp.usage
            self.total_tokens += usage.total_tokens
            self.total_cost += (usage.prompt_tokens * 0.000003 + usage.completion_tokens * 0.000015)
        except Exception:
            pass

    def list_agents(self):
        print("\n" + "="*60)
        print("uClaw v3.1 Agent军团")
        print("="*60)
        groups = {
            "核心": ["orchestrator"],
            "技术开发": ["coder", "devops"],
            "商业金融": ["analyst"],
            "内容创作": ["writer", "translator"],
            "数据科研": ["data_scientist", "researcher"],
            "设计创意": ["designer"],
            "专业领域": ["lawyer", "doctor", "teacher", "psychologist"],
            "质量保障": ["reviewer"],
        }
        for gname, names in groups.items():
            print(f"\n【{gname}】")
            for n in names:
                if n in AGENTS:
                    a = AGENTS[n]
                    print(f"  {a.name:14s} | {a.role:10s} | {a.model:18s} | {a.description}")
        print(f"\nToken消耗: {self.total_tokens:,}")
        print("="*60)


async def interactive_shell(agent_id: Optional[str] = None):
    print("\n" + "="*60)
    print("uClaw v3.1 多Agent协作系统")
    print("="*60)
    
    orch = UClawOrchestrator()
    
    if agent_id:
        agent_map = {
            "1": "coder", "2": "coder", "3": "analyst", "4": "researcher",
            "5": "writer", "6": "data_scientist", "7": "designer", "8": "devops",
            "9": "lawyer", "10": "doctor", "11": "teacher", "12": "translator"
        }
        an = agent_map.get(agent_id, agent_id)
        if an in AGENTS:
            orch.set_direct_agent(an)
            a = AGENTS[an]
            print(f"\n[单Agent模式] 已连接: {a.name} ({a.role})")
            print(f"模型: {a.model}")
    else:
        orch.list_agents()
    
    print("\n命令: /agents 列表 | /cost 用量 | /clear 清屏 | /help 帮助 | /exit 退出")
    print("直接输入问题开始对话\n")
    
    while True:
        try:
            user_input = input("You> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见！")
            break
        
        if not user_input:
            continue
        
        if user_input.startswith("/"):
            cmd = user_input[1:].lower().strip()
            if cmd in ["exit", "quit", "q", "back"]:
                print("再见！")
                break
            elif cmd in ["agents", "list"]:
                orch.list_agents()
            elif cmd in ["cost", "usage"]:
                print(f"\nToken消耗: {orch.total_tokens:,} (约¥{orch.total_cost:.4f})\n")
            elif cmd in ["clear", "cls"]:
                os.system('cls' if os.name == 'nt' else 'clear')
                orch.history = []
            elif cmd in ["help", "h", "?"]:
                print("\n命令:")
                print("  /agents   列出Agent  /cost 用量统计")
                print("  /clear    清空历史    /exit 退出")
                print("\n直接输入任何问题，系统自动分配Agent处理\n")
            else:
                print(f"未知命令，输入 /help 查看帮助")
            continue
        
        print("Agent>", end=" ", flush=True)
        try:
            async for chunk in orch.chat_stream(user_input):
                print(chunk, end="", flush=True)
        except Exception as e:
            print(f"出错: {e}")
        print("\n")


if __name__ == "__main__":
    agent_id = sys.argv[1] if len(sys.argv) > 1 else None
    asyncio.run(interactive_shell(agent_id))
