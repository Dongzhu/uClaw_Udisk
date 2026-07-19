#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI生成工具集 v5.0 Pro
====================
文生图：智谱CogView-3 API / 本地精美Pillow概念图渲染
TTS：本地pyttsx3引擎
"""

import os, json, math, random, hashlib, subprocess, sys, re
from pathlib import Path
from typing import Dict, Any, Optional, Tuple
from urllib import request, error
from datetime import datetime

# ===== 配色方案库 =====
STYLE_PALETTES = {
    "tech":      [("#0f0c29","#302b63","#24243e"), ("#667eea","#764ba2"), ("#4facfe","#00f2fe")],
    "nature":    [("#134e5e","#71b280"), ("#11998e","#38ef7d"), ("#56ab2f","#a8e063")],
    "sunset":    [("#ff6a00","#ee0979"), ("#f12711","#f5af19"), ("#fc4a1a","#f7b733")],
    "ocean":     [("#2193b0","#6dd5ed"), ("#2b5876","#4e4376"), ("#0052d4","#4364f7","#6fb1fc")],
    "night":     [("#0f0c29","#302b63","#24243e"), ("#141e30","#243b55"), ("#232526","#414345")],
    "warm":      [("#f7971e","#ffd200"), ("#ff512f","#f09819"), ("#e65c00","#f9d423")],
    "business":  [("#141e30","#243b55"), ("#0f2027","#203a43","#2c5364"), ("#2c3e50","#3498db")],
    "cyberpunk": [("#0f0c29","#302b63"), ("#f953c6","#b91d73"), ("#00c6ff","#0072ff")],
    "romance":   [("#ee0979","#ff6a00"), ("#ff0099","#493240"), ("#c94b4b","#4b134f")],
    "default":   [("#667eea","#764ba2"), ("#f093fb","#f5576c"), ("#4facfe","#00f2fe")],
}

KEYWORD_HINTS = [
    (["科技","tech","ai","数字","code","数据","编程","未来","程序","代码"],"tech"),
    (["自然","山","森林","花","树","草","绿","植物","nature","forest","green"],"nature"),
    (["日落","sunset","晚霞","黄昏","夕阳","橙"],"sunset"),
    (["海","ocean","水","蓝","湖","wave","sea","blue"],"ocean"),
    (["夜","星空","dark","黑","月亮","宇宙","night","star","space"],"night"),
    (["暖","阳光","sun","金","黄","warm","gold"],"warm"),
    (["商业","办公","business","专业","企业","corporate","工作"],"business"),
    (["赛博","cyber","霓虹","neon","朋克","punk"],"cyberpunk"),
    (["爱","浪漫","love","粉","pink","心","romance"],"romance"),
]


class AIGenTools:
    def __init__(self, claw_root, api_keys=None):
        self.claw_root = Path(claw_root).resolve()
        self.cache_dir = self.claw_root / "cache_pool" / "ai_gen"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        (self.claw_root / "output").mkdir(parents=True, exist_ok=True)
        self.api_keys = api_keys or {}
        self._load_keys()
        self._seed = 42

    def _load_keys(self):
        kf = self.claw_root / "config_center" / "api-keys-active.json"
        if kf.exists():
            try: self.api_keys.update(json.loads(kf.read_text(encoding="utf-8")))
            except: pass

    @staticmethod
    def _hex2rgb(h):
        h = h.lstrip("#")
        return tuple(int(h[i:i+2],16) for i in (0,2,4))

    @staticmethod
    def _lerp(c1,c2,t):
        return tuple(int(c1[i]+(c2[i]-c1[i])*t) for i in range(3))

    def _detect_style(self, prompt):
        pl = prompt.lower()
        for kws, sty in KEYWORD_HINTS:
            if any(k.lower() in pl for k in kws):
                return sty
        return "default"

    def _get_font(self, size):
        try:
            from PIL import ImageFont
            for fp in ["C:/Windows/Fonts/msyh.ttc","C:/Windows/Fonts/simhei.ttf",
                       "C:/Windows/Fonts/simsun.ttc","/System/Library/Fonts/PingFang.ttc"]:
                if Path(fp).exists():
                    return ImageFont.truetype(fp, size)
            return ImageFont.truetype("arial.ttf", size)
        except:
            try:
                from PIL import ImageFont
                return ImageFont.load_default(size)
            except:
                from PIL import ImageFont
                return ImageFont.load_default()

    def _http_post(self, url, data, headers=None, timeout=60):
        hdrs = {"Content-Type":"application/json"}
        if headers: hdrs.update(headers)
        req = request.Request(url, data=json.dumps(data).encode("utf-8"), headers=hdrs, method="POST")
        try:
            with request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except error.HTTPError as e:
            return {"error": f"HTTP {e.code}: {e.read().decode('utf-8',errors='ignore')[:300]}"}
        except Exception as e:
            return {"error": str(e)}

    def _http_get(self, url, headers=None, timeout=30):
        req = request.Request(url, headers=headers or {}, method="GET")
        with request.urlopen(req, timeout=timeout) as r:
            return r.read()

    def generate_image(self, prompt, size="1024x1024", style="photorealistic", output_path=None):
        if not output_path:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"output/img_{ts}.png"
        full = self.claw_root / output_path
        full.parent.mkdir(parents=True, exist_ok=True)

        self._seed = int(hashlib.md5(prompt.encode()).hexdigest()[:8], 16)
        random.seed(self._seed)

        # 智谱CogView
        zhipu = self.api_keys.get("zhipuai","")
        if zhipu:
            r = self._cogview(prompt, size, full)
            if r.get("success"): return r

        # 本地渲染
        return self._local_render(prompt, size, full)

    def _cogview(self, prompt, size, out):
        try:
            sm = {"1024x1024":"1024x1024","768x1344":"768x1344","1344x768":"1344x768",
                  "864x1152":"864x1152","1152x864":"1152x864"}
            resp = self._http_post(
                "https://open.bigmodel.cn/api/paas/v4/images/generations",
                {"model":"cogview-3","prompt":prompt,"size":sm.get(size,"1024x1024"),"n":1},
                headers={"Authorization":f"Bearer {self.api_keys['zhipuai']}"}
            )
            if "error" in resp: return {"success":False,"error":resp["error"]}
            if resp.get("data"):
                url = resp["data"][0].get("url","")
                if url:
                    out.write_bytes(self._http_get(url))
                    rel = str(out.relative_to(self.claw_root)).replace("\\","/")
                    return {"success":True,"path":rel,"size":out.stat().st_size,"provider":"zhipu_cogview3","artifacts":[rel]}
            return {"success":False,"error":"API返回格式异常"}
        except Exception as e:
            return {"success":False,"error":str(e)}

    def _local_render(self, prompt, size, out):
        """本地Pillow渲染精美概念图"""
        w,h = 1024,1024
        if "x" in size:
            try: w,h = map(int, size.split("x"))
            except: pass

        try:
            from PIL import Image, ImageDraw, ImageFilter, ImageFont
        except ImportError:
            return self._svg_render(prompt, w, h, out)

        sty = self._detect_style(prompt)
        palettes = STYLE_PALETTES.get(sty, STYLE_PALETTES["default"])
        colors = random.choice(palettes)

        # 1. 渐变背景
        img = Image.new("RGB",(w,h))
        draw = ImageDraw.Draw(img)
        n = len(colors)
        for y in range(h):
            t = y/h
            seg = min(int(t*(n-1)), n-2)
            lt = (t*(n-1))-seg
            c = self._lerp(self._hex2rgb(colors[seg]), self._hex2rgb(colors[min(seg+1,n-1)]), lt)
            draw.line([(0,y),(w,y)], fill=c)

        # 2. 装饰圆/光晕
        glow = Image.new("RGBA",(w,h),(0,0,0,0))
        gd = ImageDraw.Draw(glow)
        for _ in range(random.randint(4,9)):
            cx,cy = random.randint(-w//6,w*7//6), random.randint(-h//6,h*7//6)
            r = random.randint(w//6,w//2)
            col = self._hex2rgb(random.choice(colors))
            a = random.randint(12,40)
            gd.ellipse([cx-r,cy-r,cx+r,cy+r], fill=(*col,a))
        for _ in range(random.randint(2,5)):
            cx,cy = random.randint(0,w), random.randint(0,h)
            r = random.randint(w//8,w//3)
            gd.ellipse([cx-r,cy-r,cx+r,cy+r], outline=(255,255,255,18), width=2)
        glow = glow.filter(ImageFilter.GaussianBlur(radius=max(20,w//25)))
        img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")

        # 3. 散点星光
        draw = ImageDraw.Draw(img, "RGBA")
        for _ in range(random.randint(30,80)):
            sx,sy = random.randint(0,w), random.randint(0,h)
            sr = random.randint(1,3)
            b = random.randint(180,255)
            draw.ellipse([sx-sr,sy-sr,sx+sr,sy+sr], fill=(b,b,b,random.randint(30,100)))

        # 4. 底部渐变遮罩 + 文字
        draw = ImageDraw.Draw(img, "RGBA")
        oh = int(h*0.38)
        for y in range(h-oh, h):
            a = int(140*(y-(h-oh))/oh)
            draw.line([(0,y),(w,y)], fill=(0,0,0,a))

        # 清理prompt中的英文风格词
        clean = re.sub(r',\s*(photorealistic|8k|ultra detailed|professional|sharp focus|high quality|anime style|cinematic lighting|3d render|watercolor|pixel art|detailed illustration|octane render).*$','',prompt,flags=re.I)
        txt = clean[:100].strip() or prompt[:60]

        ft_title = self._get_font(max(26, w//28))
        ft_sub = self._get_font(max(15, w//50))
        ft_small = self._get_font(max(11, w//70))

        # 分行
        cpl = max(8, w//34)
        lines = []
        for i in range(0, len(txt), cpl):
            lines.append(txt[i:i+cpl])
        lines = lines[:3]

        # 绘制文字（阴影+主色）
        y0 = h-oh+28
        for i,line in enumerate(lines):
            f = ft_title if i==0 else ft_sub
            bb = draw.textbbox((0,0), line, font=f)
            tw = bb[2]-bb[0]
            tx = (w-tw)//2
            ty = y0 + i*(f.size+10)
            draw.text((tx+2,ty+2), line, fill=(0,0,0,160), font=f)
            draw.text((tx,ty), line, fill=(255,255,255,240), font=f)

        footer = "uClaw AI  ·  本地概念渲染"
        bb = draw.textbbox((0,0), footer, font=ft_small)
        fw = bb[2]-bb[0]
        draw.text(((w-fw)//2, h-28), footer, fill=(255,255,255,100), font=ft_small)

        img = img.convert("RGB")
        img.save(str(out), "PNG", quality=95)
        rel = str(out.relative_to(self.claw_root)).replace("\\","/")
        return {"success":True,"path":rel,"size":out.stat().st_size,
                "provider":"local_art","style":sty,"artifacts":[rel],
                "note":f"本地概念图(风格:{sty})，配置智谱API Key可获得真实AI绘图"}

    def _svg_render(self, prompt, w, h, out):
        """无Pillow时用SVG"""
        svg_path = out.with_suffix(".svg")
        pal = random.choice(list(STYLE_PALETTES.values()))
        colors = random.choice(pal)
        stops = "".join(f'<stop offset="{i/(len(colors)-1)*100}%" stop-color="{c}"/>' for i,c in enumerate(colors))
        circles = "".join(f'<circle cx="{random.randint(0,w)}" cy="{random.randint(0,h)}" r="{random.randint(50,250)}" fill="white" opacity="{round(random.uniform(0.04,0.15),2)}"/>' for _ in range(8))
        short = prompt[:40].replace("&","&amp;").replace("<","&lt;")
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">{stops}</linearGradient></defs>
<rect width="100%" height="100%" fill="url(#g)"/>
{circles}
<rect x="0" y="{h*2//3}" width="{w}" height="{h//3}" fill="black" opacity="0.3"/>
<text x="{w//2}" y="{h//2+10}" fill="white" font-size="{w//25}" font-family="sans-serif" text-anchor="middle" opacity="0.9">{short}</text>
</svg>'''
        svg_path.write_text(svg, encoding="utf-8")
        rel = str(svg_path.relative_to(self.claw_root)).replace("\\","/")
        return {"success":True,"path":rel,"size":svg_path.stat().st_size,"provider":"local_svg","artifacts":[rel]}

    def generate_voice(self, text, voice_id="female_calm", output_path=None, speed=1.0):
        if not output_path:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"cache_pool/ai_gen/voice_{ts}.wav"
        full = self.claw_root / output_path
        full.parent.mkdir(parents=True, exist_ok=True)
        try:
            import pyttsx3
            eng = pyttsx3.init()
            wav = full.with_suffix(".wav")
            eng.save_to_file(text, str(wav))
            eng.runAndWait()
            if wav.exists() and wav.stat().st_size > 500:
                rel = str(wav.relative_to(self.claw_root)).replace("\\","/")
                return {"success":True,"path":rel,"size":wav.stat().st_size,"provider":"pyttsx3","artifacts":[rel]}
        except Exception:
            pass
        return {"success":False,"error":"TTS不可用：pip install pyttsx3 安装本地语音引擎"}


def register_tools(tb):
    ag = AIGenTools(tb.claw_root)

    def gen_image(prompt, size="1024x1024", style="photorealistic", output_path=None):
        r = ag.generate_image(prompt, size=size, style=style, output_path=output_path)
        if not r.get("success"):
            return {"success":False,"error":r.get("error","生图失败")}
        return r

    def gen_voice(text, voice_id="female_calm", speed=1.0, output_path=None):
        r = ag.generate_voice(text, voice_id=voice_id, output_path=output_path, speed=speed)
        if not r.get("success"):
            return {"success":False,"error":r.get("error","TTS失败")}
        return r

    tb.register("ai_gen_image", gen_image,
        "AI文生图：有智谱Key走CogView-3真实绘图，无Key本地Pillow渲染精美概念氛围图",
        {"prompt":{"type":"string","description":"图片描述，越详细越好（中文/英文）"},
         "size":{"type":"string","description":"尺寸: 1024x1024 / 1344x768(横屏) / 768x1344(竖屏)"},
         "style":{"type":"string","description":"风格: photorealistic/anime/cinematic/3d/watercolor"},
         "output_path":{"type":"string","description":"自定义输出路径(可选)"}})

    tb.register("ai_tts", gen_voice,
        "文字转语音：本地pyttsx3引擎（pip install pyttsx3）",
        {"text":{"type":"string","description":"要朗读的文本"},
         "voice_id":{"type":"string","description":"声音: female_calm/male_professional"},
         "speed":{"type":"number","description":"语速 0.5-2.0，默认1.0"},
         "output_path":{"type":"string","description":"自定义输出路径(可选)"}})
    return ag
