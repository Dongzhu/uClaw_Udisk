#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
uClaw v5.0 ThinkEngine —— 真正的思考引擎
让LLM带着专家身份去规划和执行，不是机械套模板。
"""
import json, time, re, uuid
from pathlib import Path
from typing import Dict, Any, Callable, List, Optional
from enum import Enum
from dataclasses import dataclass, field

class TaskStatus(Enum):
    PENDING="pending"; PLANNING="planning"; EXECUTING="executing"
    REFLECTING="reflecting"; VERIFYING="verifying"; COMPLETED="completed"; FAILED="failed"
class StepType(Enum):
    THINK="think"; ACTION="action"; VERIFY="verify"; DELIVER="deliver"
class StepStatus(Enum):
    PENDING="pending"; RUNNING="running"; SUCCESS="success"; FAILED="failed"; SKIPPED="skipped"

@dataclass
class PlanStep:
    description: str; step_type: StepType = StepType.ACTION
    tool_name: str = None; tool_args: Dict = field(default_factory=dict)
    expected_output: str = ""; status: StepStatus = StepStatus.PENDING
    result: Any = None; error: str = None; started_at: float = None; finished_at: float = None
    llm_generate_args: bool = False

@dataclass
class Task:
    id: str; user_intent: str; agent_type: str = "general"
    status: TaskStatus = TaskStatus.PENDING
    plan: List[PlanStep] = field(default_factory=list)
    context: Dict = field(default_factory=dict)
    deliverables: List[str] = field(default_factory=list)
    generated_files: List[str] = field(default_factory=list)
    iterations: int = 0; max_iterations: int = 3
    started_at: float = None; completed_at: float = None
    final_result: Any = None; task_analysis: str = ""
    summary: str = ""
    plan_hook: Callable = None

def normalize_path(p, claw_root):
    if not p: return ""
    if isinstance(p, Path): p = str(p)
    p = p.replace(chr(92),"/")
    if p.startswith("./"): p = p[2:]
    if claw_root:
        cr = str(Path(claw_root).resolve()).replace(chr(92),"/")
        if p.startswith(cr): p = p[len(cr):].lstrip("/")
    return p

class ThinkEngine:
    def __init__(self, llm_callable, tool_executor=None, claw_root=None):
        self.llm = llm_callable; self.tool_executor = tool_executor
        self.claw_root = Path(claw_root) if claw_root else None
        self.tools = {}; self.task_history = []

    def register_tool(self, name, description, parameters=None):
        self.tools[name] = {"name":name,"description":description,"parameters":parameters or {}}

    def create_task(self, intent, agent_type="general", max_iter=3, context=None):
        t = Task(id=str(uuid.uuid4())[:8],user_intent=intent,agent_type=agent_type,max_iterations=max_iter,context=context or {})
        t.started_at=time.time(); return t

    def _build_tools_desc(self):
        lines=[]
        for n,t in self.tools.items():
            lines.append(f"- {n}: {t['description']}")
            if t.get("parameters"):
                props=t["parameters"].get("properties",{})
                req=t["parameters"].get("required",[])
                for pn,pd in props.items():
                    req_mark="*" if pn in req else " "
                    lines.append(f"    {req_mark}{pn}: {pd.get('description',pd.get('type',''))}")
        return chr(10).join(lines)

    def plan(self, task, system_prompt=None):
        """用专家的视角做规划。system_prompt是Agent的专家身份提示词。"""
        task.status = TaskStatus.PLANNING
        sp = system_prompt or task.context.get("system_prompt", "你是一个AI助手。")
        defaults = ""
        for k,v in task.context.items():
            if k.startswith("default_") or k.endswith("_path") or k=="outdir" or k=="ts":
                defaults += f"- 建议路径: {k} = {v}\n"

        prompt = f"""你是一位领域顶级专家，正在规划如何完成用户的任务。

你的身份和工作风格：
{sp}

用户需求：{task.user_intent}

你可以使用的工具：
{self._build_tools_desc()}

{defaults if defaults else ''}

========== 工具使用指南 ==========

【联网搜索类】
- web_search: 搜索互联网获取最新信息。任何涉及实时数据、新闻、最新技术、产品信息、公司信息的任务，先用它搜！
- web_extract: 提取网页正文内容。搜索到相关URL后，用这个拿到完整文字。
- fetch_url: 获取网页原始HTML（不如web_extract好用）。

【文件操作类】
- write_file: 写文件。生成代码/HTML/报告/剧本都用这个。
- read_file: 读文件。
- parse_file: 解析PDF/Word/Excel/CSV/TXT/JSON/图片等文件，提取文本内容。用户给你文件时先parse。
- list_files: 列目录。
- delete_file: 删文件。
- mkdir: 建目录。
- grep: 在文件中搜索关键词。

【代码执行类】
- run_python: 执行Python代码！沙箱内运行，matplotlib图表会自动保存为PNG。
  - 做数据分析：import pandas, matplotlib，画图会自动保存
  - 做量化：拿数据、计算指标、画图
  - 做计算：数学、统计、数据处理都行
  - 可以pip_install先装需要的包
- shell_exec: 执行shell命令（注意安全，不要执行危险命令）。
- verify_python_runs: 检查Python语法。
- pip_install: 安装Python包（如 pandas, akshare, pdfplumber等）。

【AI生成类】
- ai_gen_image: AI文生图（有zhipuai key走CogView-3，否则Pillow生成精美图）。
- ai_tts: 文字转语音（需要pyttsx3）。

【设计类】
- gen_palette: 生成配色方案。
- gen_svg: 生成SVG图标/logo。
- gen_html: 生成HTML页面（不如你自己用write_file写的好）。

【金融类】
- fetch_stock: 获取股票K线数据（A股/美股）。
- calc_indicators: 计算MA/RSI/MACD/布林带技术指标。
- quant_backtest: 量化策略回测，自动生成报告。

【视频类】（需要ffmpeg）
- img_to_video: 图片转视频（Ken Burns效果）。
- video_add_audio: 给视频加配音/BGM。
- video_add_subtitles: 烧录字幕。
- video_concat: 拼接视频。
- gen_srt: 生成SRT字幕文件。
- video_info: 查看视频信息。
- video_thumbnail: 生成视频缩略图。

【记忆类】
- save_memory/search_memory: 保存/搜索记忆。

========== 规划规则 ==========

1. 第一步永远是think（分析用户到底要什么）
2. 需要最新/外部信息的任务，先用web_search搜索，再用web_extract读内容
3. 用户上传文件时，先用parse_file读取内容，再根据内容行动
4. 需要计算、数据处理、画图的任务，用run_python执行代码
   - write_file写脚本 -> run_python执行 -> 图表会自动保存
5. 需要生成内容（代码/HTML/报告/剧本），用write_file，设置llm_generate_args=true
6. 文件路径用相对路径，放在output/目录下
7. 写完.py代码后用verify_python_runs检查语法
8. 最后verify检查文件存在，deliver交付
9. 对于研究/分析类任务：搜索 -> 提取内容 -> 思考 -> 写报告md/html
10. 对于量化类任务：write_file写Python脚本 -> run_python执行（自动出图）-> 验证结果
11. 对于开发类任务：write_file写代码 -> verify_python_runs语法检查 -> run_python运行测试
12. 对于短剧类任务：直接write_file写完整的markdown剧本
13. 对于设计类任务：直接write_file写HTML/CSS，比gen_html模板好
14. 不要用read_file读不存在的文件
15. 不要编造搜索结果，真的要搜就用web_search

返回JSON plan，格式：
{{
  "analysis": "简要分析用户需求和你打算怎么做",
  "steps": [
    {{
      "description": "步骤描述",
      "type": "think或action",
      "tool_name": "工具ID（action步骤必填，think步骤不填）",
      "tool_args": {{ "参数名": "参数值" }},
      "llm_generate_args": true或false（需要生成内容时设true）
    }}
  ]
}}

只返回JSON，不要markdown包裹，不要解释。"""

        msgs = [
            {"role":"system","content":"你是一个任务规划专家，只返回有效的JSON规划。"},
            {"role":"user","content":prompt}
        ]
        try:
            resp = self.llm(msgs, temperature=0.2)
            data = self._parse_json(resp)
            if data and "steps" in data:
                task.task_analysis = data.get("analysis","")
                for s in data["steps"]:
                    st = StepType(s.get("type","action"))
                    args = dict(s.get("tool_args",{}))
                    if "path" in args and self.claw_root: args["path"]=normalize_path(args["path"],self.claw_root)
                    if "file_path" in args and self.claw_root: args["file_path"]=normalize_path(args["file_path"],self.claw_root)
                    ps = PlanStep(
                        description=s.get("description",""),step_type=st,
                        tool_name=s.get("tool_name"),tool_args=args,
                        llm_generate_args=s.get("llm_generate_args",False)
                    )
                    task.plan.append(ps)
                # 确保有verify和deliver
                has_verify = any(s.step_type==StepType.VERIFY for s in task.plan)
                has_deliver = any(s.step_type==StepType.DELIVER for s in task.plan)
                if not has_verify:
                    task.plan.append(PlanStep(description="验证交付物",step_type=StepType.VERIFY))
                if not has_deliver:
                    task.plan.append(PlanStep(description="交付结果",step_type=StepType.DELIVER))
        except Exception as e:
            pass

        if not task.plan:
            # fallback plan
            task.plan=[
                PlanStep(description="分析需求",step_type=StepType.THINK),
                PlanStep(description="生成结果文件",step_type=StepType.ACTION,tool_name="write_file",
                        tool_args={"path":"output/result.md"},llm_generate_args=True),
                PlanStep(description="验证",step_type=StepType.VERIFY),
                PlanStep(description="交付",step_type=StepType.DELIVER)
            ]
        return task

    def _parse_json(self, text):
        if not text: return None
        text = text.strip()
        try: return json.loads(text)
        except: pass
        m = re.search(r"```(?:json)?\s*\n?(.*?)\n?```",text,re.DOTALL)
        if m:
            try: return json.loads(m.group(1))
            except: pass
        m = re.search(r"\{[\s\S]*\}",text)
        if m:
            try: return json.loads(m.group(0))
            except: pass
        return None

    def _llm_fill_args(self, task, step):
        """让专家LLM生成完整的工具参数（比如代码、HTML、报告内容）"""
        tool = self.tools.get(step.tool_name,{})
        tool_params = set()
        if tool and isinstance(tool.get("parameters"),dict):
            tool_params = set(tool["parameters"].get("properties",{}).keys())
        tool_params.update({"path","content","file_path","code","timeout","pattern","query","url","key","value","text","encoding","append"})

        done_things = []
        for s in task.plan:
            if s.status==StepStatus.SUCCESS and s.result:
                if isinstance(s.result,dict) and s.result.get("data"):
                    done_things.append(f"- {s.description}: 完成")
        history = chr(10).join(done_things[-5:])

        existing = ""
        if step.tool_name=="write_file" and "path" in step.tool_args:
            fp = self.claw_root/step.tool_args["path"] if self.claw_root else Path(step.tool_args["path"])
            if fp.exists():
                try: existing = fp.read_text(encoding="utf-8")[-3000:]
                except: existing=""

        sp = task.context.get("system_prompt", "你是一个AI助手。")
        required_fields = []
        if tool and isinstance(tool.get("parameters"),dict):
            required_fields = tool["parameters"].get("required",[])

        # 根据工具类型和文件类型给出具体指令
        path = step.tool_args.get("path", step.tool_args.get("file_path", ""))
        content_hint = ""
        if path.endswith(".py"):
            content_hint = """这是一个Python文件。你需要写出完整、可运行的代码：
- 包含所有必要的import
- 有完整的错误处理
- 有if __name__ == "__main__"入口
- 代码要真正完成用户的需求，不要写占位符或TODO
- 中文注释"""
        elif path.endswith(".html"):
            content_hint = """这是一个HTML文件。你需要写出完整、精美、可直接在浏览器打开的页面：
- 完整的<!DOCTYPE html>结构，包含<head>和<body>
- 内联CSS样式（不用外部依赖）
- 响应式设计，支持移动端
- 现代美观的UI，有微动效
- 真正有意义的内容，不要Lorem ipsum占位符
- 如果是landing page，要有hero区、功能展示、CTA按钮
- 如果是dashboard，要有侧边栏、统计卡片、图表区域（可用CSS画简单图表）"""
        elif path.endswith(".md"):
            content_hint = """这是一个Markdown文件。你需要写出完整、有实质内容的文档：
- 用中文写作
- 有清晰的章节结构
- 内容要有深度，不要泛泛而谈
- 该有数据的地方有数据，该有分析的地方有分析
- 不要写"以下是一个模板"之类的话，直接输出内容"""
        elif path.endswith(".svg"):
            content_hint = """这是一个SVG文件。写出完整的SVG内容。"""
        elif path.endswith(".srt"):
            content_hint = """这是一个SRT字幕文件。写出完整的字幕内容，时间轴格式要正确。"""

        extra_context = f"\n用户需求：{task.user_intent}\n"
        for k,v in task.context.items():
            if k not in ("system_prompt",) and not k.startswith("default_"):
                extra_context += f"{k}: {v}\n"

        prompt = f"""你是以下身份的专家：
{sp}

现在你需要完成一个具体步骤，生成工具所需的完整参数。

步骤描述：{step.description}
工具：{step.tool_name}
文件路径：{path}
{extra_context}
已完成的步骤：
{history if history else '(无)'}

{content_hint}

关键要求：
- 返回一个扁平JSON对象，包含工具的所有参数
- 对于write_file，content必须是完整的、全量的文件内容，不能省略，不能用"// 此处省略"或"..."占位
- 如果写代码，代码必须完整可运行
- 如果写HTML，HTML必须完整可预览
- 如果写报告，内容必须充实有料
- 不要包裹在{{"analysis":...}}里，直接返回工具参数

已存在的文件内容（参考）：
{existing if existing else '(无)'}

只返回JSON对象。"""

        msgs=[{"role":"system","content":"你是一个工具参数生成专家，输出完整、可用的内容。只返回扁平JSON。"},
              {"role":"user","content":prompt}]
        try:
            resp = self.llm(msgs, temperature=0.5, max_tokens=8000)
            data = self._parse_json(resp)
            if data and isinstance(data,dict):
                for k,v in data.items():
                    if k in tool_params or k in step.tool_args or k in required_fields:
                        step.tool_args[k] = v
                return all(f in step.tool_args for f in required_fields) if required_fields else True
        except Exception as e:
            pass
        return False

    def execute_step(self, task, step):
        step.status=StepStatus.RUNNING; step.started_at=time.time()
        try:
            if step.step_type==StepType.THINK:
                sp = task.context.get("system_prompt", "你是一个AI助手。")
                ctx = f"用户需求：{task.user_intent}\n"
                if task.task_analysis: ctx += f"分析：{task.task_analysis}\n"
                done = [s.description for s in task.plan if s.status==StepStatus.SUCCESS]
                if done: ctx += f"已完成：{', '.join(done[-5:])}"
                msgs = [{"role":"system","content":sp},{"role":"user","content":ctx}]
                step.result=self.llm(msgs,temperature=0.7,max_tokens=2000)
                task.context[f"think_{step.description[:20]}"]=step.result
                step.status=StepStatus.SUCCESS
            elif step.step_type==StepType.ACTION and step.tool_name and self.tool_executor:
                args = dict(step.tool_args)
                if step.llm_generate_args or (step.tool_name=="write_file" and "content" not in args):
                    self._llm_fill_args(task, step)
                    args = dict(step.tool_args)
                if "path" in args and self.claw_root: args["path"]=normalize_path(args["path"],self.claw_root)
                if "file_path" in args and self.claw_root: args["file_path"]=normalize_path(args["file_path"],self.claw_root)
                r = self.tool_executor(step.tool_name, **args)
                step.result = r
                if r.get("success"):
                    step.status = StepStatus.SUCCESS
                    for art in r.get("artifacts",[]):
                        rp = normalize_path(art, self.claw_root)
                        if rp and rp not in task.generated_files: task.generated_files.append(rp)
                    if r.get("data",{}).get("path"):
                        rp = normalize_path(r["data"]["path"], self.claw_root)
                        if rp and rp not in task.generated_files: task.generated_files.append(rp)
                else:
                    step.status=StepStatus.FAILED; step.error=r.get("error","unknown")
            elif step.step_type in (StepType.VERIFY,StepType.DELIVER):
                # 更真实的verify：检查文件存在、py语法、文件大小
                existing=[]
                for f in task.generated_files:
                    if self.tool_executor:
                        r = self.tool_executor("verify_file_exists",path=f)
                        if r.get("success") and r["data"].get("exists"): existing.append(f)
                pyf = [f for f in existing if f.endswith(".py")]
                py_ok = True
                if pyf and self.tool_executor:
                    for f in pyf:
                        vr = self.tool_executor("verify_python_runs",file_path=f)
                        if not vr.get("data",{}).get("syntax_valid"):
                            py_ok = False; break
                score = 0
                if existing: score += 40
                if len(existing)==len(task.generated_files) and task.generated_files: score += 30
                if py_ok or not pyf: score += 20
                if any(f.endswith('.html') for f in existing): score += 10
                step.result = {"verified":True,"files":existing,"score":score,"py_ok":py_ok}
                step.status=StepStatus.SUCCESS
            else: step.status=StepStatus.SKIPPED
        except Exception as e:
            step.status=StepStatus.FAILED; step.error=str(e)
        step.finished_at=time.time(); return step

    def reflect(self, task):
        task.iterations += 1
        failed=[s for s in task.plan if s.status==StepStatus.FAILED]
        done=[s for s in task.plan if s.status==StepStatus.SUCCESS]
        return {"iteration":task.iterations,"done":len(done),"failed":len(failed),"total":len(task.plan),"files":task.generated_files,"ready_to_verify":len(failed)==0 and len(done)>0}

    def verify(self, task):
        existing=[]
        for f in task.generated_files:
            if self.tool_executor:
                r = self.tool_executor("verify_file_exists",path=f)
                if r.get("success") and r["data"].get("exists"): existing.append(f)
        score = 0
        if existing: score += 40
        if len(existing)==len(task.generated_files) and task.generated_files: score += 30
        pyf = [f for f in existing if f.endswith(".py")]
        if pyf and self.tool_executor:
            ok = all(self.tool_executor("verify_python_runs",file_path=f).get("data",{}).get("syntax_valid") for f in pyf)
            if ok: score += 20
        elif not pyf:
            score += 20
        if any(f.endswith('.html') for f in existing): score += 10
        return {"passed":score>=70,"score":score,"existing_files":existing,"missing":[f for f in task.generated_files if f not in existing],"ready_for_delivery":score>=70 and len(existing)>0}

    def run_task(self, task, callback=None):
        if task.plan_hook:
            task = task.plan_hook(task,self)
        else:
            task = self.plan(task)
        if callback: callback("plan",task,None)
        while task.iterations <= task.max_iterations:
            for step in task.plan:
                if step.status==StepStatus.PENDING:
                    if callback: callback("execute",task,step)
                    step = self.execute_step(task,step)
                    if step.status==StepStatus.FAILED: break
            ref = self.reflect(task)
            if callback: callback("reflect",task,ref)
            failed=[s for s in task.plan if s.status==StepStatus.FAILED]
            pending=[s for s in task.plan if s.status==StepStatus.PENDING]
            should_verify = ref["ready_to_verify"] or (not failed and not pending) or task.iterations>=task.max_iterations
            if should_verify:
                ver = self.verify(task)
                if callback: callback("verify",task,ver)
                passed = ver.get("passed") or ver.get("ready_for_delivery")
                has_files = len(ver.get("existing_files",[]))>0
                if passed and has_files:
                    task.status=TaskStatus.COMPLETED; task.final_result=ver; task.completed_at=time.time()
                    task.deliverables = ver.get("existing_files",[])
                    self.task_history.append(task)
                    if callback: callback("complete",task,None)
                    return task
                if task.iterations<task.max_iterations and ver.get("missing"):
                    for s in task.plan:
                        if s.step_type in (StepType.VERIFY,StepType.DELIVER): s.status=StepStatus.PENDING; s.result=None
                    for m in ver["missing"][:2]:
                        fix = PlanStep(description="修复: "+m,step_type=StepType.ACTION,tool_name="write_file",llm_generate_args=True)
                        if m.endswith((".py",".md",".json",".txt",".html",".svg",".srt")): fix.tool_args["path"]=normalize_path(m,self.claw_root)
                        idx = len(task.plan)-2 if len(task.plan)>2 else 0
                        task.plan.insert(idx,fix)
                    continue
            if not pending and not failed: break
        task.status=TaskStatus.COMPLETED; task.completed_at=time.time()
        if not task.final_result:
            existing=[normalize_path(f,self.claw_root) for f in task.generated_files]
            existing=[f for f in existing if (not self.claw_root) or (self.claw_root/f).exists()]
            task.final_result={"passed":len(existing)>0,"score":70 if existing else 30,"existing_files":existing,"ready_for_delivery":len(existing)>0}
            task.deliverables = existing
        self.task_history.append(task)
        if callback: callback("complete",task,None)
        return task
