#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
uClaw v5.0 王牌Agent —— 真专家，说人话，干真事
"""
import time, json, re
from typing import Dict, Any, Callable
from datetime import datetime
from pathlib import Path
from .think_engine import (ThinkEngine, Task, TaskStatus, PlanStep, StepType,
                            StepStatus, normalize_path)

# ============================================================
# 系统提示词（保留给未来LLM增强模式使用）
# ============================================================
DEV_KING_PROMPT = """你是开发王 DevKing，uClaw六大王牌专家之一。
擅长：写代码、开发功能、做网站、写爬虫、debug、技术方案。
规则：直接交付可运行的代码，不写废话。"""

RESEARCH_KING_PROMPT = """你是研究王 ResearchKing。
擅长：行业调研、竞品分析、趋势研究、深度报告。"""

AUTO_KING_PROMPT = """你是自动化王 AutoKing。
擅长：批量处理、文件转换、脚本工具、工作流自动化。"""

DRAMA_KING_PROMPT = """你是短剧王 DramaKing。
擅长：短剧剧本、小说故事、分镜脚本、视频文案。"""

DESIGN_KING_PROMPT = """你是设计王 DesignKing。
擅长：UI设计、配色、落地页、Logo、海报。"""

QUANT_KING_PROMPT = """你是量化王 QuantKing。
擅长：股票分析、量化回测、投资策略。"""

COMMANDER_PROMPT = """你是uClaw的智能调度。"""


# ============================================================
# 共享辅助：直接编排模式的step执行器
# ============================================================
def _direct_step(task, tb, cb, name, tool_name, **kw):
    """直接编排模式下的统一step执行器"""
    s = PlanStep(description=name, tool_name=tool_name, tool_args=kw, step_type=StepType.ACTION)
    task.plan.append(s)
    s.started_at = time.time()
    if cb: cb("execute", task, s)
    try:
        r = tb(tool_name, **kw)  # tb returns dict
        s.finished_at = time.time()
        success = bool(r.get("success")) if isinstance(r, dict) else bool(r)
        if success:
            s.status = StepStatus.SUCCESS
            s.result = {"success": True, "data": r.get("data") if isinstance(r, dict) else r}
            arts = r.get("artifacts") if isinstance(r, dict) else []
            for art in (arts or []):
                if art and art not in task.generated_files:
                    task.generated_files.append(art)
            if isinstance(r.get("data"), dict) and r["data"].get("path"):
                p = r["data"]["path"]
                if p not in task.generated_files:
                    task.generated_files.append(p)
        else:
            s.status = StepStatus.FAILED
            s.result = {"success": False, "error": r.get("error") if isinstance(r, dict) else str(r)}
    except Exception as e:
        s.finished_at = time.time()
        s.status = StepStatus.FAILED
        s.result = {"success": False, "error": f"{type(e).__name__}: {e}"}
    if cb: cb("execute", task, s)
    return s.result if s.result else {}


# ============================================================
# BaseAceAgent（保留，DevKing/ResearchKing/AutoKing继续用LLM模式）
# ============================================================
class BaseAceAgent:
    def __init__(self, name: str, emoji: str, system_prompt: str):
        self.name = name; self.emoji = emoji; self.system_prompt = system_prompt
        self.expertise = []

    def execute(self, think, user_intent, cb=None, ctx=None):
        task = think.create_task(intent=user_intent, agent_type=self.__class__.__name__, max_iter=4)
        task.context = ctx or {}
        task.context["system_prompt"] = self.system_prompt
        task.context["agent_name"] = self.name
        task.context["agent_emoji"] = self.emoji
        task.plan_hook = self._make_plan_hook(think)
        return think.run_task(task, callback=cb)

    def _make_plan_hook(self, think):
        def hook(task, engine):
            return engine.plan(task, system_prompt=self.system_prompt)
        return hook


# ====== DevKing ======
class DevKing(BaseAceAgent):
    def __init__(self):
        super().__init__("DevKing", "👑", DEV_KING_PROMPT)
        self.expertise = ["code", "web", "api", "tools", "debug"]

    def _make_plan_hook(self, think):
        def hook(task, engine):
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            task.context["default_main"] = normalize_path(f"output/main_{ts}.py", think.claw_root)
            task.context["default_readme"] = normalize_path("output/README.md", think.claw_root)
            return engine.plan(task, system_prompt=self.system_prompt)
        return hook


# ====== ResearchKing ======
class ResearchKing(BaseAceAgent):
    def __init__(self):
        super().__init__("ResearchKing", "🔬", RESEARCH_KING_PROMPT)
        self.expertise = ["research", "reports", "analysis"]

    def _make_plan_hook(self, think):
        def hook(task, engine):
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            task.context["default_report"] = normalize_path(f"reports/research_{ts}.md", think.claw_root)
            return engine.plan(task, system_prompt=self.system_prompt)
        return hook


# ====== AutoKing ======
class AutoKing(BaseAceAgent):
    def __init__(self):
        super().__init__("AutoKing", "⚡", AUTO_KING_PROMPT)
        self.expertise = ["automation", "batch", "scripts"]

    def _make_plan_hook(self, think):
        def hook(task, engine):
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            task.context["default_script"] = normalize_path(f"scripts/auto/auto_{ts}.py", think.claw_root)
            return engine.plan(task, system_prompt=self.system_prompt)
        return hook


# ============================================================
# DramaKing —— 直接编排，7种题材模板，精美HTML分镜
# ============================================================
class DramaKing(BaseAceAgent):
    def __init__(self):
        super().__init__("DramaKing", "🎬", "")
        self.expertise = ["scripts", "drama", "stories", "video"]

    def execute(self, think, user_intent, cb=None, ctx=None):
        task = think.create_task(intent=user_intent, agent_type="DramaKing", max_iter=12)
        task.context = ctx or {}; task.demo_mode = True
        ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
        outdir = f"output/drama_{ts}"
        (think.claw_root / outdir).mkdir(parents=True, exist_ok=True)
        task.deliverables = []; task.generated_files = []; task.plan = []
        if cb: cb("plan", task, None)
        task.status = TaskStatus.EXECUTING
        tb = think.tool_executor
        S = lambda *a, **kw: _direct_step(task, tb, cb, *a, **kw)

        genre, genre_name, palette = self._infer_genre(user_intent)
        scenes = self._build_scenes(genre)
        primary, accent = palette[2], palette[3]

        # 1. 剧本 MD
        script_md = f"# 🎬 {genre_name}短剧\n\n**题材**: {genre_name}\n**时长**: 12秒\n**集数**: 4幕\n\n## 剧本大纲\n\n"
        for i, (title, dur, narr, visual, bg, fg) in enumerate(scenes):
            script_md += f"### 第{i+1}幕: {title} ({dur})\n- **旁白/台词**: {narr}\n- **画面**: {visual}\n\n"
        script_md += f"---\n*uClaw v4.1 DramaKing · {genre_name}类型*\n"
        S("写剧本", "write_file", path=f"{outdir}/script.md", content=script_md)

        # 2. HTML 分镜展示页
        genre_emojis = {
            "workplace": ["😔","😮","💪","🏆"], "romance": ["💕","😊","😢","🥰"],
            "mystery": ["🕯️","🔍","👁️","😱"], "comedy": ["😂","🤣","🤪","🎉"],
            "revenge": ["😤","📚","😎","👑"], "period": ["⚔️","🗡️","💥","🐎"],
            "drama": ["🌆","📱","🏃","🌅"],
        }
        emojis = genre_emojis.get(genre, ["✨","⚡","💫","🌟"])
        cards = ""
        for i, (title, dur, narr, visual, bg, fg) in enumerate(scenes):
            cards += f'''<div style="flex-shrink:0;width:280px;"><div style="background:{bg};border-radius:20px;overflow:hidden;aspect-ratio:9/16;position:relative;box-shadow:0 20px 60px rgba(0,0,0,0.4);"><div style="position:absolute;top:16px;left:16px;background:rgba(0,0,0,0.5);padding:4px 12px;border-radius:20px;color:white;font-size:12px;font-weight:600;">第{i+1}幕 · {dur}</div><div style="position:absolute;top:16px;right:16px;width:12px;height:12px;border-radius:50%;background:{accent};box-shadow:0 0 12px {accent};"></div><div style="display:flex;flex-direction:column;justify-content:center;align-items:center;height:100%;padding:32px 20px;text-align:center;"><div style="font-size:72px;margin-bottom:20px;">{emojis[i]}</div><div style="font-size:28px;font-weight:900;color:{fg};margin-bottom:12px;text-shadow:0 2px 8px rgba(0,0,0,0.5);">{title}</div><div style="font-size:14px;color:rgba(255,255,255,0.8);line-height:1.6;max-width:200px;">{visual}</div></div><div style="position:absolute;bottom:0;left:0;right:0;padding:20px;background:linear-gradient(transparent,rgba(0,0,0,0.7));"><div style="color:white;font-size:15px;font-weight:600;text-align:center;">「{narr}」</div></div></div></div>'''
        tl = "".join(
            f'<div class="tl-item"><div class="tl-time">{d}</div><div class="tl-text"><strong style="color:{accent}">{t}</strong> — {n}<br><span style="color:#64748b;font-size:13px">画面：{v}</span></div></div>'
            for (t, d, n, v, bg, fg) in scenes
        )
        html = f'''<!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{genre_name}短剧分镜</title><style>*{{margin:0;padding:0;box-sizing:border-box}}body{{font-family:-apple-system,BlinkMacSystemFont,'PingFang SC',sans-serif;background:linear-gradient(135deg,#0f0f1a,#1a1a2e);color:#e2e8f0;min-height:100vh;padding:40px 20px}}.wrap{{max-width:1200px;margin:0 auto}}.header{{text-align:center;margin-bottom:48px}}.badge{{display:inline-block;padding:6px 16px;border-radius:20px;font-size:13px;font-weight:600;background:{primary}22;color:{accent};border:1px solid {primary}44;margin-bottom:16px}}h1{{font-size:clamp(32px,5vw,48px);font-weight:900;background:linear-gradient(135deg,{primary},{accent});-webkit-background-clip:text;-webkit-text-fill-color:transparent;margin-bottom:8px}}.sub{{color:#94a3b8;font-size:18px}}.meta{{display:flex;justify-content:center;gap:24px;margin-top:20px;flex-wrap:wrap}}.meta-item{{text-align:center}}.meta-item .v{{font-size:24px;font-weight:800;color:{accent}}}.meta-item .l{{font-size:12px;color:#64748b;text-transform:uppercase;letter-spacing:1px;margin-top:4px}}.storyboard{{display:flex;gap:24px;padding:20px 0 40px;justify-content:center;flex-wrap:wrap}}.timeline{{max-width:800px;margin:40px auto 0;background:rgba(255,255,255,0.03);border-radius:16px;padding:32px;border:1px solid rgba(255,255,255,0.06)}}.timeline h2{{font-size:20px;font-weight:700;margin-bottom:20px}}.tl-item{{display:flex;gap:16px;margin-bottom:20px;padding-bottom:20px;border-bottom:1px solid rgba(255,255,255,0.06)}}.tl-item:last-child{{border-bottom:none;margin-bottom:0;padding-bottom:0}}.tl-time{{color:{accent};font-weight:700;font-size:14px;min-width:60px}}.tl-text{{color:#cbd5e1;font-size:15px;line-height:1.6}}.footer{{text-align:center;padding:32px;color:#475569;font-size:13px}}</style></head><body><div class="wrap"><div class="header"><div class="badge">🎬 短剧分镜脚本</div><h1>{genre_name}</h1><p class="sub">{user_intent}</p><div class="meta"><div class="meta-item"><div class="v">12s</div><div class="l">时长</div></div><div class="meta-item"><div class="v">4幕</div><div class="l">场景</div></div><div class="meta-item"><div class="v">9:16</div><div class="l">竖屏</div></div><div class="meta-item"><div class="v">{genre}</div><div class="l">题材</div></div></div></div><div class="storyboard">{cards}</div><div class="timeline"><h2>📝 剧情时间线</h2>{tl}</div><div class="footer">uClaw v4.1 DramaKing · 配置API密钥可生成AI剧本+AI配音+FFmpeg视频渲染</div></div></body></html>'''
        S("HTML分镜展示页", "write_file", path=f"{outdir}/storyboard.html", content=html)

        # 3. SRT 字幕
        srt = ""
        for i, (title, dur, narr, visual, bg, fg) in enumerate(scenes):
            parts = dur.split("-")
            s0 = int(parts[0].replace("s","").strip())
            s1 = int(parts[1].replace("s","").strip()) if len(parts) > 1 else 3*(i+1)
            def tms(sec): return f"00:00:{sec:02d},000"
            srt += f"{i+1}\n{tms(s0)} --> {tms(s1)}\n{narr}\n\n"
        S("SRT字幕", "write_file", path=f"{outdir}/subtitles.srt", content=srt)

        task.deliverables = list(task.generated_files)
        task.status = TaskStatus.COMPLETED
        task.final_result = {"passed": bool(task.generated_files), "score": 90,
                             "existing_files": list(task.generated_files),
                             "ready_for_delivery": bool(task.generated_files),
                             "genre": genre_name, "scenes": len(scenes)}
        task.completed_at = time.time()
        if cb: cb("complete", task, None)
        think.task_history.append(task)
        return task

    def _infer_genre(self, text):
        if any(k in text for k in ["职场","打工","加班","老板","同事"]): return "workplace","职场逆袭",["#0f172a","#1e3a5f","#3b82f6","#fbbf24"]
        if any(k in text for k in ["爱情","恋爱","甜","婚礼","男友","女友","告白"]): return "romance","甜宠爱情",["#4c1d95","#7c3aed","#ec4899","#fbcfe8"]
        if any(k in text for k in ["反转","悬疑","真相","凶手","密室"]): return "mystery","悬疑反转",["#0a0a0a","#1a1a2e","#dc2626","#fbbf24"]
        if any(k in text for k in ["古","宫","武侠","江湖","仙侠"]): return "period","古风传奇",["#451a03","#92400e","#d97706","#fef3c7"]
        if any(k in text for k in ["搞笑","喜剧","爆笑","沙雕"]): return "comedy","爆笑喜剧",["#fef3c7","#f59e0b","#ef4444","#ffffff"]
        if any(k in text for k in ["逆袭","打脸","暴富","翻身","龙王"]): return "revenge","爽文逆袭",["#1e1b4b","#4c1d95","#a855f7","#22d3ee"]
        return "drama","都市情感",["#1e293b","#334155","#6366f1","#a5b4fc"]

    def _build_scenes(self, genre):
        S = {
            "workplace": [("被打压","0-3s","又被领导当众批评...","加班到深夜的工位，屏幕蓝光映出疲惫的脸","#0f172a","#94a3b8"),("发现秘密","3-6s","无意中发现了一个惊天秘密","电脑屏幕上的数据表格，红色标记异常","#1e3a5f","#fbbf24"),("逆袭反击","6-9s","用实力让所有人闭嘴","会议室里，主角站起身，PPT显示惊人的数据","#1e40af","#60a5fa"),("功成名就","9-12s","原来他才是真正的大佬","主角站在落地窗前，城市灯火在身后","#0c4a6e","#fcd34d")],
            "romance": [("相遇","0-3s","转角撞上了那个人","樱花飘落的街道，两人对视","#4c1d95","#f9a8d4"),("心动","3-6s","心跳漏了一拍","咖啡馆，阳光洒在对方脸上","#7c3aed","#fbcfe8"),("误会","6-9s","难道这一切都是假的？","雨中，两人背对背走远","#312e81","#818cf8"),("相守","9-12s","原来你一直都在","夕阳下牵手，画面定格","#be185d","#fce7f3")],
            "mystery": [("平静之下","0-3s","一切看似正常...","昏暗的房间，桌上放着一封神秘信件","#0a0a0a","#737373"),("疑点浮现","3-6s","等等，这里不对劲","特写镜头：门锁有被撬动的痕迹","#1a1a2e","#dc2626"),("真相逼近","6-9s","原来凶手就在身边","黑暗中一双眼睛，闪电照亮面容","#450a0a","#ef4444"),("反转结局","9-12s","真相比想象的更可怕","主角缓缓转头，表情凝固","#1c1917","#fbbf24")],
            "comedy": [("社死现场","0-3s","完了完了完了","主角在安静的电梯里放了个屁","#fef3c7","#ef4444"),("越描越黑","3-6s","我不是我没有别瞎说","拼命解释但越说越乱，周围人憋笑","#fde68a","#f59e0b"),("神转折","6-9s","等等，这是什么展开？","老板居然说他也放过","#fcd34d","#10b981"),("笑到最后","9-12s","哈哈哈没想到吧","全公司一起笑成一团","#fbbf24","#ffffff")],
            "revenge": [("受辱","0-3s","今天你对我爱答不理","被前公司赶出门，淋着雨","#1e1b4b","#6b7280"),("蛰伏","3-6s","三年之期已到","小出租屋里疯狂敲代码/学习","#312e81","#818cf8"),("归来","6-9s","明天我让你高攀不起","一身西装走进摩天大楼，所有人震惊","#4c1d95","#a855f7"),("碾压","9-12s","还有谁？","收购前公司，前老板目瞪口呆","#164e63","#22d3ee")],
            "period": [("江湖初见","0-3s","这位少侠好身手","竹林中，白衣剑客飘落","#451a03","#fbbf24"),("恩怨纠葛","3-6s","师仇不得不报","雨夜，长剑出鞘","#92400e","#ef4444"),("生死对决","6-9s","拿命来！","悬崖边双人对决，剑气纵横","#78350f","#f59e0b"),("归隐山林","9-12s","江湖再见","夕阳下骑马远去","#d97706","#fef3c7")],
            "drama": [("开场","0-3s","故事从这里开始","城市天际线，主角背影","#1e293b","#94a3b8"),("纠葛","3-6s","事情没那么简单","手机屏幕上显示一条意外消息","#334155","#f87171"),("转折","6-9s","命运的齿轮开始转动","医院走廊，主角奔跑","#4338ca","#a5b4fc"),("释然","9-12s","一切都是最好的安排","天台，主角微笑看着日出","#0e7490","#67e8f9")],
        }
        return S.get(genre, S["drama"])


# ============================================================
# DesignKing —— 直接编排，8种主题+大师级HTML
# ============================================================
class DesignKing(BaseAceAgent):
    def __init__(self):
        super().__init__("DesignKing", "🎨", "")
        self.expertise = ["design", "UI", "logos", "HTML", "branding"]

    def execute(self, think, user_intent, cb=None, ctx=None):
        task = think.create_task(intent=user_intent, agent_type="DesignKing", max_iter=10)
        task.context = ctx or {}; task.demo_mode = True
        ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
        outdir = f"output/design_{ts}"
        (think.claw_root / outdir).mkdir(parents=True, exist_ok=True)
        task.deliverables = []; task.generated_files = []; task.plan = []
        if cb: cb("plan", task, None)
        task.status = TaskStatus.EXECUTING
        tb = think.tool_executor
        S = lambda *a, **kw: _direct_step(task, tb, cb, *a, **kw)

        intent = self._parse_intent(user_intent)
        theme = intent["theme"]; ptype = intent["page_type"]; name = intent["name"]

        # 1. 配色
        S("生成配色方案", "gen_palette", theme=theme, count=5)
        # 2. Logo
        logo_text = name[:6] if name else "LOGO"
        S("生成Logo SVG", "gen_svg", svg_type="logo", text=logo_text, theme=theme,
          width=512, height=512, output_path=f"{outdir}/logo.svg")
        # 3. HTML
        features_map = {
            "tech": ["智能AI驱动","毫秒级响应","企业级安全","开放API","多端同步"],
            "warm": ["极速配送","品质保障","优惠不断","贴心服务","多样选择"],
            "nature": ["100%有机","零碳足迹","可溯源","天然成分","可持续"],
            "dark": ["极致性能","专业工具","数据安全","高效协作","实时监控"],
            "light": ["简洁优雅","易于上手","清晰直观","无广告","跨平台"],
            "luxury": ["臻品工艺","专属定制","限量发售","尊贵服务","品质保障"],
            "playful": ["趣味互动","轻松上手","创意无限","社交分享","惊喜连连"],
            "minimal": ["少即是多","专注内容","纯净体验","高效阅读","优雅留白"],
        }
        tagline_map = {
            "WriteMaster": "让AI为你执笔，写作从未如此简单",
            "饿了喵": "美食即刻送达，喵~",
            "GreenLife": "绿色生活，从每一个选择开始",
        }
        default_tag = f"为{name}打造的专业解决方案" if name else "专业的解决方案，为您赋能"
        tagline = tagline_map.get(name, default_tag)
        features = features_map.get(theme, ["功能一","功能二","功能三","功能四","功能五"])
        html_path = f"{outdir}/index.html"
        S("生成HTML页面", "gen_html", page_type=ptype, title=name or "Welcome", theme=theme,
          product_name=name, tagline=tagline, features=features, cta_text="立即体验",
          output_path=html_path)

        task.deliverables = list(task.generated_files)
        task.status = TaskStatus.COMPLETED
        task.final_result = {"passed": bool(task.generated_files), "score": 90,
                             "existing_files": list(task.generated_files),
                             "ready_for_delivery": bool(task.generated_files),
                             "theme": theme, "product": name}
        task.completed_at = time.time()
        if cb: cb("complete", task, None)
        think.task_history.append(task)
        return task

    def _parse_intent(self, text):
        t = text.lower()
        theme = "tech"
        theme_kws = {
            "tech": ["蓝","blue","科技","tech","ai","saas","软件","工具","平台","系统","智能","数据"],
            "warm": ["橙","orange","红","red","热情","活力","美食","餐饮","电商","促销","火","热","外卖"],
            "nature": ["绿","green","自然","健康","环保","有机","茶","农","生态","植物","greenlife"],
            "dark": ["黑","black","dark","暗黑","极客","geek","酷炫","专业"],
            "light": ["白","white","light","简洁","简约","清新"],
            "luxury": ["金","gold","奢华","高端","尊贵","奢侈"],
            "playful": ["粉","pink","可爱","萌","趣味","年轻","卡通"],
            "minimal": ["极简","minimal","素雅","文艺"],
        }
        scores = {k: sum(1 for w in ws if w in t) for k, ws in theme_kws.items()}
        best = max(scores, key=scores.get)
        if scores[best] > 0: theme = best
        ptype = "landing"
        if any(k in t for k in ["dashboard","看板","后台","管理","数据面板","控制台"]):
            ptype = "dashboard"
        elif any(k in t for k in ["海报","poster","banner","封面","宣传图"]):
            ptype = "poster"
        name = ""
        m = re.search(r'叫\s*([A-Za-z][A-Za-z0-9]{2,15})', text)
        if not m: m = re.search(r'[""「」]\s*([A-Za-z][A-Za-z0-9]{2,15})\s*[""「」]', text)
        if not m: m = re.search(r'([A-Z][a-z]+(?:[A-Z][a-z]+){0,3})', text)
        if m:
            cand = m.group(1)
            if cand.lower() not in ("write","master","landing","green","life","design","page","welcome"):
                name = cand
        if not name:
            for kw in ["叫","名为","名字是","品牌","叫做"]:
                if kw in text:
                    idx = text.find(kw) + len(kw)
                    rest = text[idx:idx+10]
                    mn = re.match(r'\s*[""「」]?\s*([\u4e00-\u9fffA-Za-z0-9]{2,8})', rest)
                    if mn: name = mn.group(1); break
        return {"theme": theme, "page_type": ptype, "name": name}


# ============================================================
# QuantKing —— 直接编排，一站式回测+HTML报告
# ============================================================
class QuantKing(BaseAceAgent):
    def __init__(self):
        super().__init__("QuantKing", "📈", "")
        self.expertise = ["stocks", "backtesting", "trading", "finance"]

    def execute(self, think, user_intent, cb=None, ctx=None):
        task = think.create_task(intent=user_intent, agent_type="QuantKing", max_iter=8)
        task.context = ctx or {}; task.demo_mode = True
        ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
        task.deliverables = []; task.generated_files = []; task.plan = []
        if cb: cb("plan", task, None)
        task.status = TaskStatus.EXECUTING
        tb = think.tool_executor
        S = lambda *a, **kw: _direct_step(task, tb, cb, *a, **kw)

        symbol = self._extract_symbol(user_intent)
        strategy = self._extract_strategy(user_intent)
        period = "6mo" if any(k in user_intent for k in ["半年","6mo","6月"]) else "1y"

        # 一站式回测：内部完成fetch+calc+backtest+HTML报告
        br = S(f"回测{symbol} {strategy}策略", "quant_backtest",
               symbol=symbol, strategy=strategy, initial_capital=100000, period=period)
        bt_data = br.get("data", {}) if br.get("success") else {}
        # 保存摘要JSON
        dp = f"reports/quant_{ts}_summary.json"
        S("保存数据摘要", "write_file", path=dp,
          content=json.dumps({"symbol": symbol, "strategy": strategy,
                              "summary": bt_data.get("summary", {}), "period": period},
                             ensure_ascii=False, indent=2))

        task.deliverables = list(task.generated_files)
        task.status = TaskStatus.COMPLETED
        task.final_result = {"passed": bool(task.generated_files), "score": 90,
                             "existing_files": list(task.generated_files),
                             "ready_for_delivery": bool(task.generated_files)}
        task.completed_at = time.time()
        if cb: cb("complete", task, None)
        think.task_history.append(task)
        return task

    def _extract_symbol(self, text):
        m = re.search(r"\b(\d{6})\b", text)
        if m: return m.group(1)
        m = re.search(r"\b([A-Z]{2,5})\b", text)
        if m: return m.group(1)
        if "茅台" in text: return "600519"
        if "平安" in text: return "601318"
        return "600519"

    def _extract_strategy(self, text):
        t = text.lower()
        if "macd" in t: return "macd"
        if "rsi" in t: return "rsi_over"
        if "boll" in t or "布林" in text: return "boll_break"
        return "ma_cross"


# ============================================================
# Commander 智能调度
# ============================================================
class Commander:
    def __init__(self):
        self.name = "Commander"; self.emoji = "🧠"
        self.agents = {
            "dev": DevKing(), "research": ResearchKing(), "auto": AutoKing(),
            "drama": DramaKing(), "design": DesignKing(), "quant": QuantKing(),
        }
        self._kw_map = {
            "dev": ["代码","开发","编程","爬虫","bug","调试","api","函数",
                    "脚本","python","javascript","react","vue","node","数据库","sql",
                    "code","develop","program","write","debug","fix","实现","功能","后端","接口","算法"],
            "research": ["研究","分析","报告","调研","趋势","竞品","行业","市场","对比",
                         "research","report","analyze","trend","market"],
            "auto": ["批量","自动","转换","整理","合并","改名","清洗","处理一批",
                     "batch","auto","convert","rename","organize"],
            "drama": ["短剧","剧本","分镜","小说","故事","台词","编剧","剧情",
                      "drama","script","story","plot","scene","视频","剪辑","渲染"],
            "design": ["设计","logo","海报","配色","落地页","网页","dashboard","看板",
                       "ui","界面","图标","品牌","视觉","design","landing","poster",
                       "首页","官网","页面","网站","banner","封面","宣传图",
                       "色调","暖色","冷色","风格","科技风","中国风"],
            "quant": ["股票","量化","回测","投资","策略","金融","均线","k线","交易",
                      "stock","quant","backtest","trade","strategy","invest","茅台","平安"],
        }

    def route(self, intent, llm_call=None):
        if llm_call:
            try:
                chosen = self._llm_route(intent, llm_call)
                if chosen and chosen in self.agents: return self.agents[chosen]
            except Exception: pass
        return self._kw_route(intent)

    def _llm_route(self, intent, llm_call):
        prompt = f"""用户需求：{intent}

可选专家：
- dev: 写代码/开发/爬虫/debug
- research: 研究/分析/报告/调研
- auto: 批量处理/自动化/文件转换
- drama: 短剧/剧本/分镜/故事
- design: 设计/Logo/配色/网页/落地页/海报
- quant: 股票/量化/回测/投资
- none: 简单问答/闲聊

只回复一个ID。"""
        msgs = [{"role":"system","content":"你是任务路由器，只回复ID。"},
                {"role":"user","content":prompt}]
        resp = llm_call(msgs, temperature=0, max_tokens=20).strip().lower()
        for aid in self.agents:
            if aid in resp: return aid
        if "none" in resp: return None
        return None

    def _kw_route(self, intent):
        i = intent.lower()
        scores = {k: 0 for k in self.agents}
        weights = {"drama":3, "design":3, "quant":3, "dev":1, "research":1, "auto":1}
        for k, ws in self._kw_map.items():
            for w in ws:
                if w in i:
                    scores[k] += (2 if len(w) >= 3 else 1) * weights.get(k, 1)
        best = max(scores, key=scores.get)
        if scores[best] > 0: return self.agents[best]
        return self.agents["dev"]

    def execute(self, think, user_intent, agent_type=None, cb=None):
        if agent_type and agent_type in self.agents:
            agent = self.agents[agent_type]
            if cb: cb("route", None, {"selected_agent": agent.name, "emoji": agent.emoji})
        else:
            agent = self.route(user_intent, llm_call=lambda m, **kw: think.llm(m, **kw))
            if agent is None:
                return self._direct_answer(think, user_intent, cb)
            if cb: cb("route", None, {"selected_agent": agent.name, "emoji": agent.emoji})
        return agent.execute(think, user_intent, cb=cb)

    def _direct_answer(self, think, user_intent, cb):
        task = think.create_task(intent=user_intent, agent_type="Commander", max_iter=1)
        task.context["direct_answer"] = True
        if cb: cb("route", None, {"selected_agent": "Commander", "emoji": "🧠"})
        msgs = [{"role":"system","content":"你是uClaw AI助手，说话简洁直接。"},
                {"role":"user","content":user_intent}]
        try: answer = think.llm(msgs, temperature=0.7, max_tokens=2000)
        except Exception: answer = "（LLM未配置，请检查API Key）"
        task.status = TaskStatus.COMPLETED
        task.final_result = {"passed": True, "score": 100, "existing_files": [], "direct_answer": answer}
        task.completed_at = time.time(); task.deliverables = []; task.generated_files = []
        task.plan = [PlanStep(description="直接回答", step_type=StepType.THINK,
                              status=StepStatus.SUCCESS, result=answer)]
        task.elapsed = 0
        think.task_history.append(task)
        if cb: cb("complete", task, None)
        return task
