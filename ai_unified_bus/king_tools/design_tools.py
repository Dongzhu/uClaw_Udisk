#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DesignKing 工具集 - 大师级设计产出
配色/SVG Logo/落地页/Dashboard/海报
"""
import json, hashlib
from pathlib import Path
from typing import Dict, List, Optional

class DesignTools:
    def __init__(self, claw_root):
        self.claw_root = Path(claw_root).resolve()

    # ============ 配色系统 ============
    THEMES = {
        "tech": {
            "name": "科技蓝",
            "desc": "深邃专业",
            "palette": ["#0A1628", "#1A3A5C", "#2563EB", "#60A5FA", "#DBEAFE"],
            "accent": "#38BDF8",
            "bg": "#0A1628",
            "card": "#111827",
            "text": "#F1F5F9",
            "muted": "#94A3B8",
        },
        "warm": {
            "name": "暖阳橙",
            "desc": "活力热情",
            "palette": ["#7C2D12", "#C2410C", "#F97316", "#FDBA74", "#FFF7ED"],
            "accent": "#FBBF24",
            "bg": "#FFFBEB",
            "card": "#FFFFFF",
            "text": "#1C1917",
            "muted": "#78716C",
        },
        "nature": {
            "name": "自然绿",
            "desc": "清新健康",
            "palette": ["#14532D", "#166534", "#22C55E", "#86EFAC", "#F0FDF4"],
            "accent": "#10B981",
            "bg": "#FAFDF7",
            "card": "#FFFFFF",
            "text": "#1A2E1A",
            "muted": "#6B806B",
        },
        "dark": {
            "name": "黑金",
            "desc": "高端奢华",
            "palette": ["#0A0A0A", "#1A1A1A", "#D4AF37", "#F5E6A3", "#FFFDF5"],
            "accent": "#E8C36A",
            "bg": "#0A0A0A",
            "card": "#141414",
            "text": "#FAFAF9",
            "muted": "#A1A1AA",
        },
        "pink": {
            "name": "浪漫粉",
            "desc": "温柔甜美",
            "palette": ["#831843", "#BE185D", "#EC4899", "#F9A8D4", "#FDF2F8"],
            "accent": "#F472B6",
            "bg": "#FDF2F8",
            "card": "#FFFFFF",
            "text": "#500724",
            "muted": "#9D174D",
        },
        "cyber": {
            "name": "赛博朋克",
            "desc": "未来霓虹",
            "palette": ["#0D0221", "#1A0533", "#FF006E", "#8338EC", "#3A86FF"],
            "accent": "#00F5D4",
            "bg": "#0D0221",
            "card": "#150530",
            "text": "#F8F0FF",
            "muted": "#A78BFA",
        },
        "minimal": {
            "name": "极简白",
            "desc": "克制纯粹",
            "palette": ["#111111", "#333333", "#555555", "#DDDDDD", "#FFFFFF"],
            "accent": "#000000",
            "bg": "#FAFAFA",
            "card": "#FFFFFF",
            "text": "#111111",
            "muted": "#888888",
        },
        "ocean": {
            "name": "海洋青",
            "desc": "清凉宁静",
            "palette": ["#042F2E", "#0F766E", "#14B8A6", "#5EEAD4", "#F0FDFA"],
            "accent": "#06B6D4",
            "bg": "#F0FDFA",
            "card": "#FFFFFF",
            "text": "#134E4A",
            "muted": "#0D9488",
        },
    }

    def gen_palette(self, theme: str = "tech", count: int = 5) -> dict:
        t = self.THEMES.get(theme, self.THEMES["tech"])
        return {"success": True, "data": {"theme": theme, "theme_name": t["name"], "desc": t["desc"], "palette": t["palette"][:count], "colors": t}}

    # ============ Logo 生成 ============
    def gen_svg(self, svg_type: str = "logo", text: str = "LOGO", width: int = 512, height: int = 512,
                color: str = "#2563EB", output_path: str = None, theme: str = "tech") -> dict:
        t = self.THEMES.get(theme, self.THEMES["tech"])
        if svg_type == "logo":
            svg = self._logo_geometric(text, width, height, t)
        elif svg_type == "icon":
            svg = self._icon_mark(width, height, t)
        else:
            svg = self._logo_geometric(text, width, height, t)
        if output_path:
            fp = self._safe(output_path)
            fp.parent.mkdir(parents=True, exist_ok=True)
            fp.write_text(svg, encoding="utf-8")
            return {"success": True, "data": {"path": self._rel(fp), "type": svg_type}}
        return {"success": True, "data": {"svg": svg}}

    def _logo_geometric(self, text: str, w: int, h: int, t: dict) -> str:
        """几何风Logo - 渐变方块+品牌名"""
        n = len(text)
        if n <= 2: fs = int(h * 0.40)
        elif n <= 4: fs = int(h * 0.28)
        elif n <= 6: fs = int(h * 0.20)
        else: fs = int(h * 0.14)
        c1 = t["palette"][2] if len(t["palette"]) > 2 else "#2563EB"
        c2 = t.get("accent", c1)
        # 取首字母做icon
        initial = text[0].upper() if text else "L"
        return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <defs>
    <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{c1}"/>
      <stop offset="100%" stop-color="{c2}"/>
    </linearGradient>
  </defs>
  <rect width="{w}" height="{h}" rx="{int(w*0.12)}" fill="url(#bg)"/>
  <circle cx="{int(w*0.5)}" cy="{int(h*0.35)}" r="{int(w*0.13)}" fill="rgba(255,255,255,0.2)"/>
  <circle cx="{int(w*0.35)}" cy="{int(h*0.28)}" r="{int(w*0.05)}" fill="rgba(255,255,255,0.3)"/>
  <text x="{w//2}" y="{int(h*0.70)}" font-family="-apple-system, 'Segoe UI', 'Helvetica Neue', Arial, sans-serif" font-size="{fs}" fill="white" text-anchor="middle" font-weight="800" letter-spacing="1">{text}</text>
</svg>'''

    def _icon_mark(self, w: int, h: int, t: dict) -> str:
        c1 = t["palette"][2] if len(t["palette"])>2 else "#2563EB"
        c2 = t.get("accent", c1)
        return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <defs>
    <linearGradient id="g" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{c1}"/>
      <stop offset="100%" stop-color="{c2}"/>
    </linearGradient>
  </defs>
  <rect width="{w}" height="{h}" rx="{w//4}" fill="url(#g)"/>
  <path d="M{w//4} {h//3} L{w//2} {h*2//3} L{w*3//4} {h//3}" stroke="white" stroke-width="{w//16}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
</svg>'''

    # ============ 落地页生成 ============
    def gen_html(self, page_type: str = "landing", title: str = "Product",
                 theme_color: str = None, output_path: str = None,
                 theme: str = "tech", product_name: str = None,
                 tagline: str = None, features: List[str] = None,
                 cta_text: str = "立即开始") -> dict:
        t = self.THEMES.get(theme, self.THEMES["tech"])
        if theme_color:
            t = dict(t)
            t["palette"] = [theme_color] + t["palette"][1:]
            t["accent"] = theme_color

        name = product_name or self._extract_name(title)
        tag = tagline or self._auto_tagline(name, theme)
        feats = features or self._auto_features(name, page_type)

        if page_type == "landing":
            html = self._page_landing_v2(name, tag, t, feats, cta_text, title)
        elif page_type == "dashboard":
            html = self._page_dashboard_v2(name, t)
        elif page_type == "poster":
            html = self._page_poster(name, tag, t)
        else:
            html = self._page_landing_v2(name, tag, t, feats, cta_text, title)

        if output_path:
            fp = self._safe(output_path)
            fp.parent.mkdir(parents=True, exist_ok=True)
            fp.write_text(html, encoding="utf-8")
            return {"success": True, "data": {"path": self._rel(fp), "type": page_type, "product": name}}
        return {"success": True, "data": {"html": html}}

    def _extract_name(self, title: str) -> str:
        """从标题中提取产品名"""
        import re
        # 常见模式: "XX产品叫YY" "XX叫YY" "名为YY"
        for pat in [r"(?:产品|项目|品牌|网站|app|应用)\s*(?:叫|名为|名字是|叫做)\s*[\"']?([^\"'\s，。、！]{1,15})",
                    r"(?:叫|名为|名字是|叫做)\s*[\"']?([A-Za-z][A-Za-z0-9_\u4e00-\u9fa5]{1,15})",
                    r"\b([A-Z][A-Za-z0-9]{2,15})\b"]:
            m = re.search(pat, title)
            if m: return m.group(1)
        # 取第一个英文词或前4个汉字
        m = re.search(r"([A-Za-z][A-Za-z0-9]{2,15})", title)
        if m: return m.group(1)
        m = re.search(r"([一-龥]{2,6})", title)
        if m: return m.group(1)
        return title[:8] if title else "Product"

    def _auto_tagline(self, name: str, theme: str) -> str:
        """根据主题自动生成slogan"""
        taglines = {
            "tech": f"{name} —— 重新定义效率的智能工具",
            "warm": f"{name} —— 让生活更有温度",
            "nature": f"{name} —— 回归自然，焕发新生",
            "dark": f"{name} —— 极致体验，尊贵之选",
            "pink": f"{name} —— 遇见美好，绽放自我",
            "cyber": f"{name} —— 穿越未来，即刻启程",
            "minimal": f"{name} —— 少即是多",
            "ocean": f"{name} —— 心如止水，智海无涯",
        }
        return taglines.get(theme, f"{name} —— 为你而生")

    def _auto_features(self, name: str, page_type: str) -> List[dict]:
        """根据产品名自动生成功能卖点"""
        nl = name.lower()
        # 通用功能卡片
        return [
            {"icon": "⚡", "title": "极速体验", "desc": "毫秒级响应，流畅无卡顿。精心打磨每一个细节，让等待成为历史。"},
            {"icon": "🎯", "title": "精准智能", "desc": "AI驱动的智能引擎，精准理解你的每一个需求，给出恰到好处的答案。"},
            {"icon": "🔒", "title": "安全可靠", "desc": "企业级加密保护，数据本地存储，你的隐私只属于你自己。"},
            {"icon": "🎨", "title": "优雅设计", "desc": "大师级界面设计，每一个像素都经过反复推敲，美得令人心动。"},
            {"icon": "🌐", "title": "全平台覆盖", "desc": "Web、移动端、桌面端无缝同步，随时随地，想怎么用就怎么用。"},
            {"icon": "💎", "title": "品质承诺", "desc": "7×24小时专属服务，30天无理由退款，我们用诚意换你的信任。"},
        ]

    def _page_landing_v2(self, name: str, tagline: str, t: dict, features: list, cta: str, subtitle: str) -> str:
        """大师级SaaS落地页 v2"""
        dark = t["bg"] in ("#0A1628", "#0A0A0A", "#0D0221", "#111827")
        is_dark = dark
        bg = t["bg"]; card = t["card"]; txt = t["text"]; muted = t["muted"]
        primary = t["palette"][2] if len(t["palette"])>2 else "#2563EB"
        accent = t.get("accent", primary)
        secondary = t["palette"][3] if len(t["palette"])>3 else primary

        nav_txt = txt if not is_dark else txt
        # Feature cards HTML
        feat_html = ""
        icons = ["⚡","🎯","🔒","🎨","🌐","💎"]
        for i, f in enumerate(features[:6]):
            if isinstance(f, dict):
                ic = f.get("icon", icons[i % len(icons)])
                ft = f.get("title", f"特性{i+1}")
                fd = f.get("desc", "")
            else:
                ic = icons[i % len(icons)]
                ft = str(f)
                fd = ""
            feat_html += f'''
        <div style="background:{card};border:1px solid {'rgba(255,255,255,0.08)' if is_dark else 'rgba(0,0,0,0.06)'};border-radius:16px;padding:32px;transition:transform 0.3s,box-shadow 0.3s;">
          <div style="width:56px;height:56px;border-radius:14px;background:linear-gradient(135deg,{primary},{accent});display:flex;align-items:center;justify-content:center;font-size:28px;margin-bottom:20px;">{ic}</div>
          <h3 style="font-size:20px;font-weight:700;color:{txt};margin:0 0 12px;">{ft}</h3>
          <p style="font-size:15px;color:{muted};line-height:1.7;margin:0;">{fd}</p>
        </div>'''

        return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{name} · {tagline.split('——')[1].strip() if '——' in tagline else tagline}</title>
<style>
  *{{margin:0;padding:0;box-sizing:border-box}}
  html{{scroll-behavior:smooth}}
  body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif;background:{bg};color:{txt};line-height:1.6;overflow-x:hidden}}
  a{{color:inherit;text-decoration:none}}
  .container{{max-width:1200px;margin:0 auto;padding:0 24px}}

  /* Nav */
  nav{{position:fixed;top:0;left:0;right:0;z-index:100;padding:20px 0;transition:all 0.3s;background:{'rgba(10,22,40,0.8)' if is_dark else 'rgba(255,255,255,0.8)'};backdrop-filter:blur(20px);border-bottom:1px solid {'rgba(255,255,255,0.06)' if is_dark else 'rgba(0,0,0,0.06)'}}}
  nav .container{{display:flex;align-items:center;justify-content:space-between}}
  .logo{{font-size:24px;font-weight:800;background:linear-gradient(135deg,{primary},{accent});-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text}}
  .nav-links{{display:flex;gap:32px;align-items:center}}
  .nav-links a{{font-size:15px;color:{muted};transition:color 0.2s}}
  .nav-links a:hover{{color:{txt}}}
  .nav-cta{{padding:10px 24px;background:linear-gradient(135deg,{primary},{accent});color:white!important;border-radius:50px;font-weight:600;font-size:14px;transition:transform 0.2s,box-shadow 0.2s}}
  .nav-cta:hover{{transform:translateY(-1px);box-shadow:0 8px 24px {primary}44}}

  /* Hero */
  .hero{{min-height:100vh;display:flex;align-items:center;justify-content:center;text-align:center;padding:120px 24px 80px;position:relative;overflow:hidden}}
  .hero::before{{content:'';position:absolute;top:-50%;left:-50%;width:200%;height:200%;background:radial-gradient(ellipse at 30% 20%,{primary}22 0%,transparent 50%),radial-gradient(ellipse at 70% 80%,{accent}22 0%,transparent 50%);pointer-events:none}}
  .hero-badge{{display:inline-flex;align-items:center;gap:8px;padding:8px 20px;border:1px solid {primary}44;border-radius:50px;font-size:14px;color:{accent};margin-bottom:32px;background:{primary}11}}
  .hero-badge::before{{content:'';width:8px;height:8px;border-radius:50%;background:{accent};box-shadow:0 0 12px {accent};animation:pulse 2s infinite}}
  @keyframes pulse{{0%,100%{{opacity:1}}50%{{opacity:0.5}}}}
  .hero h1{{font-size:clamp(40px,7vw,72px);font-weight:900;line-height:1.1;margin-bottom:24px;letter-spacing:-1px}}
  .hero h1 .grad{{background:linear-gradient(135deg,{primary},{accent},{secondary});-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text}}
  .hero p{{font-size:clamp(18px,2.5vw,22px);color:{muted};max-width:600px;margin:0 auto 40px;line-height:1.6}}
  .hero-ctas{{display:flex;gap:16px;justify-content:center;flex-wrap:wrap}}
  .btn-primary{{padding:16px 40px;background:linear-gradient(135deg,{primary},{accent});color:white;border:none;border-radius:50px;font-size:16px;font-weight:600;cursor:pointer;transition:all 0.3s;box-shadow:0 4px 20px {primary}44}}
  .btn-primary:hover{{transform:translateY(-2px);box-shadow:0 12px 32px {primary}66}}
  .btn-secondary{{padding:16px 40px;background:transparent;color:{txt};border:1.5px solid {muted}44;border-radius:50px;font-size:16px;font-weight:600;cursor:pointer;transition:all 0.3s}}
  .btn-secondary:hover{{border-color:{primary}66;background:{primary}11}}

  /* Section */
  section{{padding:100px 0}}
  .section-label{{display:inline-block;font-size:14px;font-weight:600;color:{accent};text-transform:uppercase;letter-spacing:2px;margin-bottom:12px}}
  .section-title{{font-size:clamp(32px,5vw,48px);font-weight:800;text-align:center;margin-bottom:16px;letter-spacing:-1px}}
  .section-sub{{font-size:18px;color:{muted};text-align:center;max-width:600px;margin:0 auto 60px}}

  /* Features */
  .features-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:24px}}
  .features-grid > div:hover{{transform:translateY(-4px);box-shadow:0 20px 40px rgba(0,0,0,0.15)}}

  /* CTA banner */
  .cta-banner{{margin:60px auto;max-width:900px;background:linear-gradient(135deg,{primary},{accent});border-radius:32px;padding:60px 40px;text-align:center;position:relative;overflow:hidden}}
  .cta-banner::before{{content:'';position:absolute;top:-100px;right:-100px;width:300px;height:300px;background:rgba(255,255,255,0.1);border-radius:50%}}
  .cta-banner h2{{font-size:36px;font-weight:800;color:white;margin-bottom:16px}}
  .cta-banner p{{font-size:18px;color:rgba(255,255,255,0.85);margin-bottom:32px;max-width:500px;margin-left:auto;margin-right:auto}}
  .cta-banner .btn-white{{padding:16px 40px;background:white;color:{primary};border:none;border-radius:50px;font-size:16px;font-weight:700;cursor:pointer;transition:transform 0.2s}}
  .cta-banner .btn-white:hover{{transform:translateY(-2px)}}

  /* Footer */
  footer{{padding:40px 0;border-top:1px solid {'rgba(255,255,255,0.06)' if is_dark else 'rgba(0,0,0,0.06)'};text-align:center;color:{muted};font-size:14px}}

  @media(max-width:768px){{
    .nav-links a{{display:none}}
    .features-grid{{grid-template-columns:1fr}}
    .hero{{padding:100px 16px 60px}}
    section{{padding:60px 0}}
  }}
</style>
</head>
<body>

<nav>
  <div class="container">
    <a href="#" class="logo">{name}</a>
    <div class="nav-links">
      <a href="#features">功能</a>
      <a href="#about">关于</a>
      <a href="#pricing">定价</a>
      <a href="#contact">联系</a>
      <a href="#start" class="nav-cta">{cta}</a>
    </div>
  </div>
</nav>

<section class="hero">
  <div class="container">
    <div class="hero-badge">✨ 全新发布</div>
    <h1><span class="grad">{tagline.split('——')[0].strip() if '——' in tagline else name}</span></h1>
    <p>{tagline.split('——')[1].strip() if '——' in tagline else tagline}</p>
    <div class="hero-ctas">
      <button class="btn-primary" onclick="alert('感谢关注 {name}!')">{cta} →</button>
      <button class="btn-secondary">了解更多</button>
    </div>
  </div>
</section>

<section id="features">
  <div class="container">
    <div class="section-label">核心功能</div>
    <h2 class="section-title">为什么选择 {name}</h2>
    <p class="section-sub">每一项功能都经过精心打磨，只为给你最好的体验</p>
    <div class="features-grid">{feat_html}</div>
  </div>
</section>

<div class="container">
  <div class="cta-banner">
    <h2>准备好开始了吗？</h2>
    <p>加入成千上万的用户，一起体验 {name} 带来的改变</p>
    <button class="btn-white">{cta} 免费开始 →</button>
  </div>
</div>

<footer>
  <div class="container">
    <p>© 2026 {name}. Designed by uClaw DesignKing · 用心打造每一个细节</p>
  </div>
</footer>

</body>
</html>'''

    def _page_dashboard_v2(self, name: str, t: dict) -> str:
        """大师级Dashboard"""
        is_dark = t["bg"] in ("#0A1628","#0A0A0A","#0D0221")
        bg = t["bg"]; card = t["card"]; txt = t["text"]; muted = t["muted"]
        primary = t["palette"][2] if len(t["palette"])>2 else "#2563EB"
        accent = t.get("accent", primary)
        return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{name} Dashboard</title>
<style>
  *{{margin:0;padding:0;box-sizing:border-box}}
  body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC',sans-serif;background:{bg};color:{txt};display:flex;min-height:100vh}}
  aside{{width:240px;background:{card};border-right:1px solid {'rgba(255,255,255,0.06)' if is_dark else 'rgba(0,0,0,0.06)'};padding:24px 0;flex-shrink:0}}
  .side-logo{{font-size:22px;font-weight:800;padding:0 24px 24px;background:linear-gradient(135deg,{primary},{accent});-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text}}
  .side-item{{padding:12px 24px;display:flex;align-items:center;gap:12px;color:{muted};font-size:14px;cursor:pointer;transition:all 0.2s;border-left:3px solid transparent}}
  .side-item:hover{{color:{txt};background:{primary}11}}
  .side-item.active{{color:{primary};background:{primary}15;border-left-color:{primary};font-weight:600}}
  main{{flex:1;padding:32px;overflow-y:auto}}
  .topbar{{display:flex;justify-content:space-between;align-items:center;margin-bottom:32px}}
  .topbar h1{{font-size:28px;font-weight:800}}
  .topbar p{{color:{muted};font-size:14px;margin-top:4px}}
  .avatar{{width:40px;height:40px;border-radius:50%;background:linear-gradient(135deg,{primary},{accent});display:flex;align-items:center;justify-content:center;color:white;font-weight:700}}
  .stats{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:20px;margin-bottom:32px}}
  .stat-card{{background:{card};border-radius:16px;padding:24px;border:1px solid {'rgba(255,255,255,0.06)' if is_dark else 'rgba(0,0,0,0.06)'}}}
  .stat-label{{font-size:13px;color:{muted};margin-bottom:8px}}
  .stat-value{{font-size:32px;font-weight:800}}
  .stat-change{{font-size:13px;margin-top:8px}}
  .up{{color:#22C55E}} .down{{color:#EF4444}}
  .charts{{display:grid;grid-template-columns:2fr 1fr;gap:20px;margin-bottom:24px}}
  .chart-card{{background:{card};border-radius:16px;padding:24px;border:1px solid {'rgba(255,255,255,0.06)' if is_dark else 'rgba(0,0,0,0.06)'}}}
  .chart-title{{font-size:16px;font-weight:700;margin-bottom:20px}}
  .bar-chart{{display:flex;align-items:flex-end;gap:8px;height:200px;padding-top:20px}}
  .bar{{flex:1;background:linear-gradient(to top,{primary},{accent});border-radius:6px 6px 0 0;transition:height 0.5s;position:relative}}
  .bar:hover{{opacity:0.8}}
  .bar-label{{position:absolute;bottom:-24px;left:50%;transform:translateX(-50%);font-size:11px;color:{muted}}}
  .recent-list{{list-style:none}}
  .recent-item{{display:flex;align-items:center;justify-content:space-between;padding:14px 0;border-bottom:1px solid {'rgba(255,255,255,0.04)' if is_dark else 'rgba(0,0,0,0.04)'}}}
  .recent-item:last-child{{border-bottom:none}}
  .dot{{width:8px;height:8px;border-radius:50%;margin-right:12px;display:inline-block}}
  @media(max-width:900px){{.charts{{grid-template-columns:1fr}}aside{{display:none}}}}
</style>
</head>
<body>
<aside>
  <div class="side-logo">{name}</div>
  <div class="side-item active">📊 仪表盘</div>
  <div class="side-item">📈 数据分析</div>
  <div class="side-item">👥 用户管理</div>
  <div class="side-item">💰 订单</div>
  <div class="side-item">⚙️ 设置</div>
</aside>
<main>
  <div class="topbar">
    <div><h1>欢迎回来 👋</h1><p>这是你的数据概览</p></div>
    <div class="avatar">U</div>
  </div>
  <div class="stats">
    <div class="stat-card"><div class="stat-label">总用户数</div><div class="stat-value">12,847</div><div class="stat-change up">↑ 12.5% 较上周</div></div>
    <div class="stat-card"><div class="stat-label">总收入</div><div class="stat-value">¥89.2万</div><div class="stat-change up">↑ 8.3% 较上月</div></div>
    <div class="stat-card"><div class="stat-label">活跃率</div><div class="stat-value">76.8%</div><div class="stat-change down">↓ 2.1% 较上周</div></div>
    <div class="stat-card"><div class="stat-label">转化率</div><div class="stat-value">3.42%</div><div class="stat-change up">↑ 0.8% 较上周</div></div>
  </div>
  <div class="charts">
    <div class="chart-card">
      <div class="chart-title">月度趋势</div>
      <div class="bar-chart">
        <div class="bar" style="height:40%"><span class="bar-label">1月</span></div>
        <div class="bar" style="height:55%"><span class="bar-label">2月</span></div>
        <div class="bar" style="height:45%"><span class="bar-label">3月</span></div>
        <div class="bar" style="height:70%"><span class="bar-label">4月</span></div>
        <div class="bar" style="height:60%"><span class="bar-label">5月</span></div>
        <div class="bar" style="height:85%"><span class="bar-label">6月</span></div>
        <div class="bar" style="height:95%"><span class="bar-label">7月</span></div>
      </div>
    </div>
    <div class="chart-card">
      <div class="chart-title">最近动态</div>
      <ul class="recent-list">
        <li class="recent-item"><span><span class="dot" style="background:{primary}"></span>新用户注册</span><span style="color:{muted};font-size:13px">2分钟前</span></li>
        <li class="recent-item"><span><span class="dot" style="background:{accent}"></span>订单已支付</span><span style="color:{muted};font-size:13px">15分钟前</span></li>
        <li class="recent-item"><span><span class="dot" style="background:#22C55E"></span>系统更新完成</span><span style="color:{muted};font-size:13px">1小时前</span></li>
        <li class="recent-item"><span><span class="dot" style="background:#F59E0B"></span>待审核内容</span><span style="color:{muted};font-size:13px">3小时前</span></li>
      </ul>
    </div>
  </div>
</main>
</body>
</html>'''

    def _page_poster(self, name: str, tagline: str, t: dict) -> str:
        """海报/封面页 - 9:16竖版海报风格"""
        bg = t["bg"]; card = t["card"]; txt = t["text"]; muted = t["muted"]
        primary = t["palette"][2]; accent = t.get("accent", primary)
        secondary = t["palette"][3] if len(t["palette"]) > 3 else primary
        # 装饰元素
        deco = ""
        for i in range(8):
            x = 10 + (i * 13) % 80
            y = 5 + (i * 17) % 90
            sz = 40 + (i * 37) % 120
            op = 0.04 + (i * 0.013) % 0.08
            deco += f'<div class="deco d{i}" style="left:{x}%;top:{y}%;width:{sz}px;height:{sz}px;"></div>'
        return f'''<!DOCTYPE html>
<html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{name} · 新品发布</title>
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Segoe UI',sans-serif;background:{bg};min-height:100vh;display:flex;align-items:center;justify-content:center;padding:20px}}
.poster{{width:420px;min-height:720px;background:linear-gradient(160deg,{bg} 0%,{card} 100%);border-radius:24px;overflow:hidden;position:relative;box-shadow:0 40px 80px rgba(0,0,0,0.5);padding:56px 40px;display:flex;flex-direction:column;justify-content:space-between}}
.poster::before{{content:"";position:absolute;top:-100px;right:-100px;width:300px;height:300px;background:radial-gradient(circle,{primary}33 0%,transparent 70%);border-radius:50%}}
.poster::after{{content:"";position:absolute;bottom:-80px;left:-80px;width:250px;height:250px;background:radial-gradient(circle,{accent}22 0%,transparent 70%);border-radius:50%}}
.deco{{position:absolute;border-radius:50%;background:{primary};opacity:0.06;filter:blur(20px);z-index:0}}
.badge{{display:inline-block;padding:6px 16px;border-radius:20px;background:{primary}22;color:{accent};font-size:12px;font-weight:600;letter-spacing:2px;text-transform:uppercase;border:1px solid {primary}44;margin-bottom:32px;position:relative;z-index:1}}
.brand{{font-size:14px;color:{muted};letter-spacing:4px;font-weight:600;text-transform:uppercase;margin-bottom:20px;position:relative;z-index:1}}
h1{{font-size:56px;font-weight:900;line-height:1.05;background:linear-gradient(135deg,{primary},{accent});-webkit-background-clip:text;-webkit-text-fill-color:transparent;margin-bottom:20px;position:relative;z-index:1}}
.tag{{font-size:18px;color:{muted};line-height:1.7;margin-bottom:40px;position:relative;z-index:1}}
.feat{{display:flex;gap:12px;margin-bottom:12px;position:relative;z-index:1}}
.feat-dot{{width:6px;height:6px;border-radius:50%;background:{accent};margin-top:9px;flex-shrink:0}}
.feat-txt{{font-size:14px;color:{muted};line-height:1.6}}
.cta{{margin-top:40px;padding:18px 32px;background:linear-gradient(135deg,{primary},{accent});color:white;border-radius:14px;font-size:18px;font-weight:700;text-align:center;position:relative;z-index:1;box-shadow:0 8px 24px {primary}44}}
.cta-sub{{text-align:center;font-size:12px;color:{muted};margin-top:12px;position:relative;z-index:1}}
.date{{display:flex;justify-content:space-between;align-items:flex-end;margin-top:24px;padding-top:24px;border-top:1px solid {primary}33;position:relative;z-index:1}}
.date-big{{font-size:32px;font-weight:800;color:{txt}}}
.date-small{{font-size:12px;color:{muted}}}
.footer{{font-size:11px;color:{muted};text-align:center;letter-spacing:1px;margin-top:20px;position:relative;z-index:1;opacity:0.6}}
</style></head><body>
<div class="poster">
{deco}
<div>
  <div class="badge">NEW RELEASE</div>
  <div class="brand">{name.upper() if name.isascii() else name}</div>
  <h1>{name}</h1>
  <p class="tag">{tagline}</p>
  <div class="feat"><div class="feat-dot"></div><div class="feat-txt">匠心品质 · 极致体验</div></div>
  <div class="feat"><div class="feat-dot"></div><div class="feat-txt">限时首发 · 尊享优惠</div></div>
  <div class="feat"><div class="feat-dot"></div><div class="feat-txt">立即预约 · 抢先体验</div></div>
</div>
<div>
  <div class="cta">立即预约 →</div>
  <div class="cta-sub">限量首发 · 先到先得</div>
  <div class="footer">Designed by uClaw DesignKing</div>
</div>
</div>
</body></html>'''

    def _safe(self, p):
        fp = Path(p)
        if not fp.is_absolute(): fp = self.claw_root / p
        return fp.resolve()
    def _rel(self, fp):
        try: return str(fp.resolve().relative_to(self.claw_root.resolve())).replace("\\","/")
        except: return fp.name

def register_tools(tb):
    dt = DesignTools(tb.claw_root)
    def gen_palette(theme="tech",count=5): return dt.gen_palette(theme,count)
    def gen_svg(svg_type="logo",text="LOGO",width=512,height=512,color="#2563EB",output_path=None,theme="tech"):
        return dt.gen_svg(svg_type,text,width,height,color,output_path,theme)
    def gen_html(page_type="landing",title="Product",theme_color=None,output_path=None,theme="tech",product_name=None,tagline=None,features=None,cta_text="立即开始"):
        return dt.gen_html(page_type,title,theme_color,output_path,theme,product_name,tagline,features,cta_text)
    tb.register("gen_palette", gen_palette, "Generate color palette (tech/warm/nature/dark/pink/cyber/minimal/ocean)",
               {"theme":{"type":"string"},"count":{"type":"integer"}})
    tb.register("gen_svg", gen_svg, "Generate SVG logo/icon",
               {"svg_type":{"type":"string"},"text":{"type":"string"},"width":{"type":"integer"},"height":{"type":"integer"},"color":{"type":"string"},"output_path":{"type":"string"},"theme":{"type":"string"}})
    tb.register("gen_html", gen_html, "Generate HTML page (landing/dashboard/poster)",
               {"page_type":{"type":"string"},"title":{"type":"string"},"theme_color":{"type":"string"},"output_path":{"type":"string"},"theme":{"type":"string"},"product_name":{"type":"string"},"tagline":{"type":"string"},"features":{"type":"array"},"cta_text":{"type":"string"}})
    return dt
