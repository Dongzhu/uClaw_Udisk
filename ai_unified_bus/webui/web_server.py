#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, sys, json, time, uuid, urllib.parse, sqlite3, threading, traceback, argparse
import queue as queue_mod
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from datetime import datetime
from ai_unified_bus.core.think_engine import StepStatus

WEBUI_DIR = Path(__file__).resolve().parent / "webui"
CLAW_ROOT = Path(__file__).resolve().parent.parent.parent
if str(CLAW_ROOT) not in sys.path:
    sys.path.insert(0, str(CLAW_ROOT))

def log(level, msg):
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}] [{level}] {msg}", flush=True)

DB_PATH = CLAW_ROOT / "memory_store" / "webui.db"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)
_db_lock = threading.Lock()

def db_init():
    with _db_lock:
        c = sqlite3.connect(str(DB_PATH))
        c.execute("CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, agent TEXT, title TEXT, created REAL, updated REAL)")
        c.execute("CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY AUTOINCREMENT, sid TEXT, role TEXT, content TEXT, evtype TEXT, evdata TEXT, ts REAL)")
        c.commit(); c.close()
db_init()

def db(sql, params=(), fetch=False):
    with _db_lock:
        c = sqlite3.connect(str(DB_PATH)); c.row_factory = sqlite3.Row
        cur = c.execute(sql, params); r = None
        if fetch: r = [dict(x) for x in cur.fetchall()]
        c.commit(); c.close(); return r

_engine = None
_eng_lock = threading.Lock()

def get_engine():
    global _engine
    if _engine: return _engine
    with _eng_lock:
        if _engine: return _engine
        try:
            from ai_unified_bus.core.uclaw_engine import uClawEngine
            _engine = uClawEngine(CLAW_ROOT)
            log("INFO", f"uClaw v{_engine.VERSION} loaded, {len(_engine.tool_bus.tools)} tools, 6 agents")
            return _engine
        except Exception as e:
            log("ERROR", f"Engine load failed: {e}")
            traceback.print_exc(); return None

KEYS_FILE = CLAW_ROOT / "config_center" / "api-keys-active.json"
KEYS_FILE.parent.mkdir(parents=True, exist_ok=True)

PROVIDER_ENV = {
    "zhipuai": "ZHIPUAI_API_KEY",
    "deepseek": "DEEPSEEK_API_KEY",
    "dashscope": "DASHSCOPE_API_KEY",
    "openai": "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
}

def load_keys():
    if KEYS_FILE.exists():
        try:
            d = json.loads(KEYS_FILE.read_text(encoding="utf-8"))
            if isinstance(d, dict) and not d.get("_uclaw_encrypted"):
                return {k:v for k,v in d.items() if v and not k.startswith("_")}
        except: pass
    return {}

def save_keys(keys):
    ex = load_keys(); ex.update({k:v for k,v in keys.items() if v})
    ex = {k:v for k,v in ex.items() if v}
    KEYS_FILE.write_text(json.dumps(ex, ensure_ascii=False, indent=2), encoding="utf-8")
    for k,v in ex.items():
        os.environ[PROVIDER_ENV.get(k, f"{k.upper()}_API_KEY")] = v
    global _engine; _engine = None
    get_engine()

AGENTS_DEF = [
    {"id":"commander","name":"智能路由","emoji":"🧠","role":"自动分析需求，选择最合适的王牌Agent","color":"#a855f7"},
    {"id":"dev","name":"开发王 DevKing","emoji":"👑","role":"全栈开发，需求→代码→测试→交付","color":"#ffd700"},
    {"id":"research","name":"研究王 ResearchKing","emoji":"🔬","role":"深度调研，多源分析→专业报告","color":"#4a9eff"},
    {"id":"auto","name":"自动化王 AutoKing","emoji":"⚡","role":"批量处理与工作流自动化","color":"#00d68f"},
    {"id":"drama","name":"短剧王 DramaKing","emoji":"🎬","role":"剧本、小说、分镜、故事创作","color":"#ff6b9d"},
    {"id":"design","name":"设计王 DesignKing","emoji":"🎨","role":"UI设计、配色方案、视觉稿生成","color":"#f97316"},
    {"id":"quant","name":"量化王 QuantKing","emoji":"📈","role":"量化策略、回测代码、投资分析报告","color":"#22c55e"},
]

def task_thread(msg, agent_type, sid, q):
    try:
        eng = get_engine()
        if not eng:
            q.put(("error",{"message":"引擎未就绪，请先配置API密钥"}))
            q.put(("done",None)); return

        def cb(update):
            q.put(("progress", update))

        task = eng.submit_task(msg, agent_type=None if agent_type=="commander" else agent_type, callback=cb)

        files = task.deliverables or []
        def _step_ok(s):
            try: return s.status == StepStatus.SUCCESS
            except: return str(s.status).lower() in ("success","completed")
        succ = sum(1 for s in (task.plan or []) if _step_ok(s))
        total = len(task.plan or [])

        # 收集各步骤的关键结果，让LLM生成自然的专家总结
        step_results = []
        for s in (task.plan or []):
            if s.status == StepStatus.SUCCESS and s.result:
                desc = s.description
                r = s.result
                if isinstance(r, dict):
                    if r.get("error"):
                        step_results.append(f"- {desc}: 失败 - {r['error'][:100]}")
                    elif r.get("stdout"):
                        out = r["stdout"][-500:].strip()
                        step_results.append(f"- {desc}: 完成 (输出: {out[:200]})")
                    elif r.get("data"):
                        d = r["data"]
                        if isinstance(d, dict):
                            if d.get("path"):
                                step_results.append(f"- {desc}: 生成文件 {d['path']}")
                            elif d.get("title") and d.get("url"):
                                step_results.append(f"- {desc}: {d['title'][:80]}")
                            elif d.get("results"):
                                step_results.append(f"- {desc}: 找到{len(d['results'])}条结果")
                            elif d.get("content"):
                                step_results.append(f"- {desc}: 获取内容({len(d['content'])}字符)")
                            elif d.get("stdout"):
                                step_results.append(f"- {desc}: {d['stdout'][:200]}")
                            else:
                                step_results.append(f"- {desc}: 完成")
                        else:
                            step_results.append(f"- {desc}: 完成")
                elif isinstance(r, str):
                    step_results.append(f"- {desc}: {r[:200]}")

        files_list = ""
        if files:
            files_list = "\n".join(f"- {f}" for f in files)

        # 用LLM生成自然的专家总结，而不是套模板
        agent_name = {"dev":"开发王","research":"研究王","auto":"自动化王","drama":"短剧王","design":"设计王","quant":"量化王"}.get(task.agent_type, "AI专家")
        agent_emoji = {"dev":"👑","research":"🔬","auto":"⚡","drama":"🎬","design":"🎨","quant":"📈"}.get(task.agent_type, "🤖")
        summary_prompt = f"""你是{agent_emoji}{agent_name}，一位顶级专家。你刚完成了用户的任务。

用户需求：{msg}

执行情况：
{chr(10).join(step_results[-10:]) if step_results else '(无详细步骤)'}

产出文件：
{files_list if files_list else '(无文件产出)'}

耗时：{task.elapsed:.1f}秒，步骤完成：{succ}/{total}

请用自然、专业、像高手对话一样的语气，告诉用户你做了什么、结果在哪里。
要求：
1. 说人话，不要"## 任务报告"这种机器味标题
2. 直接说你干了什么，文件在什么位置
3. 如果有代码/HTML/报告，简单说下内容亮点
4. 不要列参数表，不要用"Agent: xxx"这种格式
5. 简洁但有信息量，像同事之间说话
6. 文件路径用 markdown 链接格式 [文件名](f/路径)
7. 如果有错误，诚实说

直接输出你的回复，用Markdown格式。"""
        try:
            eng2 = get_engine()
            natural_summary = eng2.llm.chat(
                [{"role": "user", "content": summary_prompt}],
                temperature=0.7, max_tokens=1500
            )
            if not natural_summary or len(natural_summary) < 10:
                natural_summary = f"搞定了。{f'产出{len(files)}个文件' if files else ''}"
        except:
            natural_summary = f"任务完成。{f'产出{len(files)}个文件' if files else ''}"

        q.put(("message",{"content":natural_summary,"role":"assistant","deliverables":files,
                          "success": task.final_result.get("passed",False) if task.final_result else len(files)>0}))
        db("INSERT INTO messages (sid,role,content,evtype,ts) VALUES (?,?,?,?,?)",
           (sid,"assistant",natural_summary,"complete",time.time()))
    except Exception as e:
        err = f"执行错误: {e}"; traceback.print_exc()
        q.put(("error",{"message":err}))
    finally:
        q.put(("done",None))

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin","*")
        self.send_header("Access-Control-Allow-Methods","GET,POST,OPTIONS")
        self.send_header("Access-Control-Allow-Headers","Content-Type")
    def do_OPTIONS(self): self.send_response(200); self._cors(); self.end_headers()
    def _json(self, code, data):
        b = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type","application/json; charset=utf-8"); self._cors()
        self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
    def _file(self, path, ct):
        try:
            b = path.read_bytes(); self.send_response(200)
            self.send_header("Content-Type",ct); self._cors()
            self.send_header("Content-Length",str(len(b))); self.send_header("Cache-Control","no-cache")
            self.end_headers(); self.wfile.write(b)
        except: self._json(404,{"error":"not found"})
    def _sse(self, q):
        self.send_response(200)
        self.send_header("Content-Type","text/event-stream; charset=utf-8")
        self.send_header("Cache-Control","no-cache"); self.send_header("Connection","keep-alive")
        self.send_header("Access-Control-Allow-Origin","*"); self.end_headers()
        try:
            while True:
                try: et, d = q.get(timeout=30)
                except queue_mod.Empty:
                    self.wfile.write(b": hb\n\n"); self.wfile.flush(); continue
                if et == "done":
                    self.wfile.write(b"event: done\ndata: [DONE]\n\n"); self.wfile.flush(); break
                p = json.dumps(d or {}, ensure_ascii=False)
                self.wfile.write(f"event: {et}\ndata: {p}\n\n".encode("utf-8")); self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError): pass
    def do_GET(self):
        p = urllib.parse.urlparse(self.path).path
        if p in ("/","/index.html"):
            self._file(WEBUI_DIR/"index.html","text/html; charset=utf-8"); return
        if p == "/api/status":
            eng = get_engine()
            st = {"version":"5.0-pro","name":"uClaw Pro","engine_ready":eng is not None,
                  "api_keys":{k:bool(v) for k,v in load_keys().items()},
                  "tools_count":len(eng.tool_bus.tools) if eng else 0,
                  "task_count":len(eng.task_history) if eng else 0,
                  "agents_count":len(AGENTS_DEF)}
            self._json(200,st)
        elif p == "/api/agents":
            self._json(200,{"agents":AGENTS_DEF})
        elif p == "/api/keys": self._json(200,{"keys":load_keys()})
        elif p == "/api/sessions":
            rows = db("SELECT * FROM sessions ORDER BY updated DESC LIMIT 50", fetch=True)
            self._json(200,{"sessions":rows or []})
        elif p.startswith("/api/sessions/"):
            sid = urllib.parse.unquote(p[len("/api/sessions/"):])
            msgs = db("SELECT * FROM messages WHERE sid=? ORDER BY ts ASC", (sid,), fetch=True)
            sess = db("SELECT * FROM sessions WHERE id=?", (sid,), fetch=True)
            self._json(200,{"session":sess[0] if sess else None,"messages":msgs or []})
        elif p.startswith("/api/file/"):
            try:
                rel = urllib.parse.unquote(p[len("/api/file/"):])
                fp = (CLAW_ROOT/rel).resolve()
                fp.relative_to(CLAW_ROOT.resolve())
                if fp.exists() and fp.is_file():
                    content = fp.read_text(encoding="utf-8",errors="replace")
                    self._json(200,{"path":str(fp.relative_to(CLAW_ROOT)).replace(chr(92),"/"),"content":content,"size":fp.stat().st_size})
                else: self._json(404,{"error":"not found"})
            except Exception as e: self._json(403,{"error":"forbidden: "+str(e)})
        elif p.startswith("/api/files/"):
            try:
                rel = urllib.parse.unquote(p[len("/api/files/"):])
                fp = (CLAW_ROOT/rel).resolve() if rel else CLAW_ROOT
                fp.relative_to(CLAW_ROOT.resolve())
                items = []
                if fp.is_dir():
                    for child in sorted(fp.iterdir(), key=lambda x: (x.is_file(), x.name.lower())):
                        try:
                            rp = str(child.relative_to(CLAW_ROOT)).replace(chr(92),"/")
                            items.append({"name":child.name,"path":rp,"is_dir":child.is_dir(),"size":child.stat().st_size if child.is_file() else 0})
                        except: pass
                self._json(200,{"path":str(fp.relative_to(CLAW_ROOT)).replace(chr(92),"/"),"items":items})
            except Exception as e: self._json(403,{"error":str(e)})
        elif p.startswith("/f/"):
            # 直接serve文件：/f/output/xxx.html 或 /f/reports/xxx.md
            try:
                rel = urllib.parse.unquote(p[3:])
                fp = (CLAW_ROOT/rel).resolve()
                fp.relative_to(CLAW_ROOT.resolve())
                if fp.exists() and fp.is_file():
                    ct_map = {".html":"text/html; charset=utf-8",".svg":"image/svg+xml",
                              ".md":"text/markdown; charset=utf-8",".json":"application/json",
                              ".png":"image/png",".jpg":"image/jpeg",".css":"text/css",
                              ".js":"application/javascript",".py":"text/plain; charset=utf-8",
                              ".srt":"text/plain; charset=utf-8",".txt":"text/plain; charset=utf-8"}
                    ct = ct_map.get(fp.suffix.lower(), "application/octet-stream")
                    self._file(fp, ct)
                else:
                    self._json(404,{"error":"file not found: "+rel})
            except Exception as e:
                self._json(403,{"error":"forbidden: "+str(e)})
        else:
            sf = WEBUI_DIR/p.lstrip("/")
            if sf.exists() and sf.is_file():
                ct = {".css":"text/css",".js":"application/javascript",".png":"image/png",".svg":"image/svg+xml",".ico":"image/x-icon",".woff2":"font/woff2"}.get(sf.suffix.lower(),"application/octet-stream")
                self._file(sf,ct)
            else: self._json(404,{"error":"not found"})
    def do_POST(self):
        p = urllib.parse.urlparse(self.path).path
        body = self._read()
        if p in ("/api/chat","/api/chat/stream"):
            self._chat(body, stream=(p=="/api/chat/stream"))
        elif p == "/api/keys":
            if isinstance(body.get("keys"),dict): save_keys(body["keys"])
            self._json(200,{"ok":True})
        elif p == "/api/keys/test":
            eng = get_engine()
            if not eng: self._json(200,{"ok":False,"msg":"引擎未就绪"}); return
            try:
                r = eng.llm.chat([{"role":"user","content":"Reply with just OK"}],temperature=0)
                ok = not r.startswith("[API") and not r.startswith("[uClaw")
                self._json(200,{"ok":ok,"msg":r[:200] if ok else r[:300]})
            except Exception as e: self._json(200,{"ok":False,"msg":str(e)})
        elif p == "/api/sessions/new":
            self._json(200,{"ok":True})
        else: self._json(404,{"error":"not found"})
    def _read(self):
        l = int(self.headers.get("Content-Length",0))
        if l==0: return {}
        try: return json.loads(self.rfile.read(l).decode("utf-8"))
        except: return {}
    def _chat(self, body, stream=False):
        msg = (body.get("message") or "").strip()
        agent = body.get("agent","commander"); sid = body.get("session_id")
        if not msg: self._json(400,{"error":"empty message"}); return
        if not sid:
            sid = uuid.uuid4().hex[:12]
            title = msg[:40] + ("..." if len(msg)>40 else "")
            db("INSERT INTO sessions (id,agent,title,created,updated) VALUES (?,?,?,?,?)",
               (sid,agent,title,time.time(),time.time()))
        else:
            db("UPDATE sessions SET updated=?, agent=? WHERE id=?",(time.time(),agent,sid))
        db("INSERT INTO messages (sid,role,content,evtype,ts) VALUES (?,?,?,?,?)",
           (sid,"user",msg,"msg",time.time()))
        if stream:
            q = queue_mod.Queue()
            threading.Thread(target=task_thread,args=(msg,agent,sid,q),daemon=True).start()
            self._sse(q)
        else:
            # Synchronous mode: execute and return reply directly
            try:
                eng = get_engine()
                if not eng:
                    self._json(200,{"reply":"引擎未就绪，请配置API密钥。","sid":sid})
                    return
                reply = eng.quick_chat(msg, agent_type=None if agent=="commander" else agent)
                db("INSERT INTO messages (sid,role,content,evtype,ts) VALUES (?,?,?,?,?)",
                   (sid,"assistant",reply,"complete",time.time()))
                self._json(200,{"reply":reply,"sid":sid})
            except Exception as e:
                traceback.print_exc()
                self._json(200,{"reply":f"执行错误: {e}","sid":sid})

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--port",type=int,default=None)
    p.add_argument("--host",default=None)
    p.add_argument("--no-browser",action="store_true")
    a = p.parse_args()
    port = a.port or int(os.environ.get("CLAW_PORT","7860"))
    host = a.host or os.environ.get("CLAW_HOST","127.0.0.1")
    log("INFO","Starting uClaw v5.0 Pro..."); get_engine()
    srv = HTTPServer((host,port),Handler); url=f"http://{host}:{port}"
    log("INFO",f"Server running at {url}")
    (CLAW_ROOT/"cache_pool"/"webui_port.txt").write_text(str(port))
    if not a.no_browser:
        try: import webbrowser; webbrowser.open(url,new=2)
        except: pass
    try: srv.serve_forever()
    except KeyboardInterrupt: log("INFO","Shutting down..."); srv.shutdown()

if __name__ == "__main__": main()
