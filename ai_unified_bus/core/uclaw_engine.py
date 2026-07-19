#!/usr/bin/env python3
import time
from pathlib import Path
from typing import Dict,Any,Callable,Optional
from datetime import datetime
from .llm_connector import LLMConnector
from .tool_bus import ToolBus
from .think_engine import ThinkEngine,Task,TaskStatus,PlanStep,StepType,StepStatus,normalize_path
from .agents import Commander

class uClawEngine:
    VERSION="5.0-pro"
    def __init__(self,claw_root=None):
        if claw_root is None: claw_root=Path(__file__).resolve().parent.parent.parent
        self.claw_root=claw_root.resolve();self.start_time=time.time()
        self.llm=LLMConnector(claw_root);self.tool_bus=ToolBus(claw_root)
        self.think=ThinkEngine(lambda m,**k:self.llm.chat(m,**k),lambda n,**kw:self.tool_bus.execute(n,**kw).to_dict(),claw_root=self.claw_root)
        for n,t in self.tool_bus.tools.items(): self.think.register_tool(n,t.get("description",""),t.get("parameters",{}))
        self.commander=Commander()
        self.dev_king=self.commander.agents["dev"];self.research_king=self.commander.agents["research"]
        self.auto_king=self.commander.agents["auto"];self.drama_king=self.commander.agents["drama"]
        self.design_king=self.commander.agents["design"];self.quant_king=self.commander.agents["quant"]
        self.task_history=[]
        for d in ["output","reports","scripts/auto","memory_store"]: (self.claw_root/d).mkdir(parents=True,exist_ok=True)
    def submit_task(self,msg:str,agent_type:Optional[str]=None,callback:Optional[Callable]=None):
        """Submit a task and return the completed Task object. callback(etype, task, step_or_ref)"""
        st=time.time()
        def pcb(et,task,step):
            if not callback: return
            u={"type":et,"time":datetime.now().strftime("%H:%M:%S")}
            if et=="route":
                u["message"]="智能路由分析中..."
            elif et=="plan":
                total=len(task.plan) if task.plan else 0
                u["message"]=f"制定计划: {total} 个步骤" if total>0 else "规划中..."
                u["total_steps"]=total
            elif et=="execute" and step:
                ic={"write_file":"编写文件","verify_python_runs":"语法检查","verify_file_exists":"文件检查",
                    "run_python":"运行代码","read_file":"读取文件","list_files":"列出文件",
                    "mkdir":"创建目录","shell_exec":"执行命令","grep":"搜索内容",
                    "fetch_url":"获取网页","save_memory":"保存记忆","append_file":"追加内容",
                    "delete_file":"删除文件","search_memory":"搜索记忆",
                    "gen_palette":"生成配色","gen_svg":"生成SVG","gen_html":"生成HTML",
                    "fetch_stock":"获取行情","calc_indicators":"计算指标","quant_backtest":"策略回测",
                    "ai_gen_image":"AI生图","ai_tts":"语音合成",
                    "web_search":"联网搜索","web_extract":"提取网页","parse_file":"解析文件",
                    "pip_install":"安装依赖","img_to_video":"图片转视频","video_add_audio":"添加音轨",
                    "video_add_subtitles":"添加字幕","video_concat":"拼接视频","gen_srt":"生成字幕",
                    "video_info":"视频信息","video_thumbnail":"视频缩略图"}
                st_name=ic.get(step.tool_name,step.description[:20])
                u["message"]=f"{st_name}: {step.description}"
                u["description"]=step.description; u["tool"]=step.tool_name
                total=len(task.plan) if task.plan else 0
                done_ct=sum(1 for s in (task.plan or []) if s.status in (StepStatus.SUCCESS,StepStatus.FAILED,StepStatus.SKIPPED))
                u["done"]=done_ct; u["total"]=total
                if step.result and isinstance(step.result,dict):
                    if step.result.get("error"): u["error"]=step.result["error"]
                    if step.result.get("data",{}).get("path"):
                        p=normalize_path(step.result["data"]["path"],self.claw_root)
                        u["artifacts"]=[p]
            elif et=="reflect":
                u["message"]="反思与校验..."
                if step: u.update(step if isinstance(step,dict) else {})
            elif et=="verify":
                u["message"]="验证交付物..."
                if step and isinstance(step,dict): u.update(step)
            elif et=="complete":
                el=time.time()-st
                files=[normalize_path(f,self.claw_root) for f in list(set((task.deliverables or [])+(task.generated_files or []))) if f]
                files=[f for f in files if (self.claw_root/f).exists()]
                u["message"]=f"完成! 耗时 {el:.1f}s, 产出 {len(files)} 个文件"
                u["deliverables"]=files; u["files"]=files
                if task.final_result: u["score"]=task.final_result.get("score",0)
            callback(u)
        task=self.commander.execute(self.think,msg,agent_type=agent_type,cb=pcb)
        el=time.time()-st
        ef=[normalize_path(f,self.claw_root) for f in list(set(task.deliverables+task.generated_files)) if f]
        ef=[f for f in ef if (self.claw_root/f).exists() and (self.claw_root/f).is_file()]
        task.deliverables=ef; task.generated_files=ef; task.elapsed=el
        self.task_history.append(task)
        return task
    def chat(self,msg,cb=None,agent_type=None):
        """Backwards-compatible chat returning dict"""
        task=self.submit_task(msg,agent_type=agent_type,callback=cb)
        ef=task.deliverables
        plan=task.plan or []
        succ=sum(1 for s in plan if s.status==StepStatus.SUCCESS)
        lines=["## 任务报告",f"- Agent: {task.agent_type}",f"- 耗时: {task.elapsed:.1f}s",
               f"- 步骤: {succ}/{len(plan)}"]
        if ef:
            lines.append(f"\n## 产出文件 ({len(ef)})")
            for f in ef:
                sz=(self.claw_root/f).stat().st_size
                lines.append(f"- {f} ({sz/1024:.1f}KB)" if sz>=1024 else f"- {f} ({sz}B)")
        return {"success":task.status==TaskStatus.COMPLETED,"summary":"\n".join(lines),
                "deliverables":ef,"generated_files":ef,"elapsed_seconds":task.elapsed,
                "task":{"id":task.id,"steps_total":len(plan),"steps_completed":succ},
                "verification":task.final_result}
    def quick_chat(self,msg,agent_type=None):
        """Quick chat with auto task detection"""
        s=msg.strip(); lo=s.lower()
        if lo in ("你好","hi","hello","帮助","help","?"): return self._help_msg()
        if lo in ("status","状态"): return self._status_msg()
        tk=["设计","logo","配色","海报","落地页","dashboard","看板","html",
            "短剧","剧本","分镜","剪辑","渲染","视频",
            "股票","量化","回测","策略","投资","金融","均线",
            "写代码","开发","编程","写个","做个","爬虫","批量","脚本",
            "生成","创建","帮我写","帮我做",
            "code","develop","write","create","design","backtest","stock","drama"]
        is_task=any(k in s for k in tk)
        explicit=agent_type and agent_type!="commander"
        if explicit or is_task:
            try:
                r=self.chat(s,cb=None,agent_type=agent_type if explicit else None)
                if r.get("success"):
                    f=r.get("deliverables",[]); ft=""
                    if f: ft="\n\n📦 生成文件:\n"+"\n".join(f"  - {x}" for x in f[:10])
                    return f"✅ {r.get('summary','任务完成')}{ft}"
                return f"⚠️ {r.get('summary','遇到问题')}"
            except Exception as e:
                import traceback
                traceback.print_exc()
        try:
            rep=self.llm.chat([{"role":"system","content":f"uClaw v{self.VERSION} AI助手，中文简洁回答。王牌:👑开发🔬研究⚡自动化🎬短剧🎨设计📈量化"},{"role":"user","content":msg}],temperature=0.7,max_tokens=2000)
            if rep and len(rep)>5: return rep
        except: pass
        return f"收到：「{s}」\n\n直接描述任务（如「科技蓝配色」「600519均线回测」）即可生成文件。"
    def _help_msg(self):
        return f"🦞 uClaw v{self.VERSION} 王牌AI\n\n👑DevKing全栈开发 🔬ResearchKing研究 ⚡AutoKing自动化\n🎬DramaKing短剧 🎨DesignKing设计(配色/Logo/HTML) 📈QuantKing量化(股票回测)\n\n直接描述任务即可！"
    def _status_msg(self):
        mode="演示模式" if not bool(getattr(self.llm,"api_keys",{})) else "LLM驱动"
        return f"🦞 uClaw v{self.VERSION}\n模式: {mode}\n工具: {len(self.tool_bus.tools)}\nAgents: 6"
    def get_status(self):
        return {"version":self.VERSION,"uptime":time.time()-self.start_time,
                "tools_count":len(self.tool_bus.tools),"tools":list(self.tool_bus.tools.keys()),
                "llm_stats":self.llm.get_stats(),"task_count":len(self.task_history)}
def create_engine(claw_root=None): return uClawEngine(claw_root)
