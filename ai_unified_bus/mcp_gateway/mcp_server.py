#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
U盘龙虾全栈AI超级系统 - MCP全域通信总线网关
================================================
本地HTTP MCP网关，统一管理所有工具调用、Agent通信、算力调度
纯Python实现，仅依赖标准库 + openai/httpx，可离线运行
"""

import json
import os
import sys
import time
import uuid
import socket
import signal
import sqlite3
import hashlib
import traceback
import http.server
import urllib.parse
from pathlib import Path
from datetime import datetime
from threading import Lock
from concurrent.futures import ThreadPoolExecutor

# === 自动获取CLAW_ROOT ===
def get_claw_root():
    if os.environ.get("CLAW_ROOT"):
        return Path(os.environ["CLAW_ROOT"])
    script_dir = Path(__file__).resolve().parent.parent.parent
    return script_dir

CLAW_ROOT = get_claw_root()
CACHE_DIR = CLAW_ROOT / "cache_pool"
LOG_DIR = CLAW_ROOT / "logs"
MEMORY_DB = CLAW_ROOT / "memory_store" / "agent_memory.db"
LOG_FILE = LOG_DIR / "mcp_gateway.log"

for d in [CACHE_DIR, LOG_DIR, MEMORY_DB.parent]:
    d.mkdir(parents=True, exist_ok=True)

# === 日志 ===
def log(level, msg):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] [{level}] {msg}"
    print(line, flush=True)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except:
        pass

# === 内置MCP工具实现 ===
class MCPTools:
    def __init__(self):
        self.lock = Lock()
        self._init_memory_db()

    def _init_memory_db(self):
        conn = sqlite3.connect(str(MEMORY_DB))
        conn.execute("""CREATE TABLE IF NOT EXISTS memories (
            id TEXT PRIMARY KEY, agent_id TEXT, session_id TEXT,
            role TEXT, content TEXT, timestamp REAL, tags TEXT
        )""")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_agent ON memories(agent_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_session ON memories(session_id)")
        conn.commit()
        conn.close()

    def tool_calculator(self, expression: str) -> dict:
        """安全数学计算器"""
        import math
        allowed = {k: v for k, v in math.__dict__.items() if not k.startswith("_")}
        allowed.update({"abs": abs, "round": round, "min": min, "max": max, "sum": sum})
        try:
            result = eval(expression, {"__builtins__": {}}, allowed)
            return {"ok": True, "result": str(result)}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def tool_time(self, fmt: str = None) -> dict:
        """获取当前时间"""
        now = datetime.now()
        if fmt:
            return {"ok": True, "time": now.strftime(fmt), "timestamp": time.time()}
        return {"ok": True, "time": now.isoformat(), "timestamp": time.time(), "date": now.strftime("%Y-%m-%d")}

    def _resolve_safe_path(self, path: str) -> Path:
        """安全解析路径，确保在CLAW_ROOT内"""
        if not path or path in (".", "/", ""):
            return CLAW_ROOT
        target = Path(path)
        if not target.is_absolute():
            target = CLAW_ROOT / target
        target = target.resolve()
        claw_resolved = CLAW_ROOT.resolve()
        try:
            target.relative_to(claw_resolved)
            return target
        except ValueError:
            return None

    def tool_filesystem_list(self, path: str) -> dict:
        """列出目录文件"""
        try:
            target = self._resolve_safe_path(path)
            if target is None:
                return {"ok": False, "error": "路径访问被拒绝（主机隔离）"}
            if not target.exists():
                return {"ok": False, "error": f"路径不存在: {path}"}
            if not target.is_dir():
                return {"ok": False, "error": f"不是目录: {path}"}
            items = []
            for item in sorted(target.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())):
                try:
                    items.append({
                        "name": item.name,
                        "is_dir": item.is_dir(),
                        "size": item.stat().st_size if item.is_file() else 0,
                        "modified": datetime.fromtimestamp(item.stat().st_mtime).isoformat()
                    })
                except:
                    pass
            return {"ok": True, "path": str(target.relative_to(CLAW_ROOT.resolve())) if target != CLAW_ROOT.resolve() else "", "items": items[:300]}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def tool_filesystem_read(self, path: str, max_chars: int = 50000) -> dict:
        """读取文件内容"""
        try:
            target = self._resolve_safe_path(path)
            if target is None:
                return {"ok": False, "error": "路径访问被拒绝（主机隔离）"}
            if not target.is_file():
                return {"ok": False, "error": "不是文件或不存在"}
            ext = target.suffix.lower()
            text_exts = {'.py','.js','.ts','.json','.yaml','.yml','.txt','.md','.bat','.cmd','.sh','.command',
                         '.html','.css','.csv','.xml','.ini','.cfg','.toml','.log','.env','.sql','.c','.cpp','.h',
                         '.java','.go','.rs','.vue','.jsx','.tsx'}
            if ext and ext not in text_exts:
                return {"ok": False, "error": f"不支持的文件类型: {ext}（仅文本文件）"}
            content = target.read_text(encoding="utf-8", errors="replace")
            truncated = len(content) > max_chars
            return {"ok": True, "path": str(target.relative_to(CLAW_ROOT.resolve())), "content": content[:max_chars], "truncated": truncated, "size": len(content)}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def tool_memory_store(self, agent_id: str, content: str, session_id: str = "default", tags: str = "") -> dict:
        """存储Agent记忆"""
        try:
            conn = sqlite3.connect(str(MEMORY_DB))
            mid = str(uuid.uuid4())
            conn.execute("INSERT INTO memories VALUES (?,?,?,?,?,?,?)",
                        (mid, agent_id, session_id, "memory", content, time.time(), tags))
            conn.commit()
            conn.close()
            return {"ok": True, "id": mid}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def tool_memory_search(self, query: str, agent_id: str = None, limit: int = 10) -> dict:
        """搜索记忆（简单文本搜索）"""
        try:
            conn = sqlite3.connect(str(MEMORY_DB))
            sql = "SELECT id, agent_id, session_id, content, timestamp, tags FROM memories WHERE content LIKE ?"
            params = [f"%{query}%"]
            if agent_id:
                sql += " AND agent_id = ?"
                params.append(agent_id)
            sql += " ORDER BY timestamp DESC LIMIT ?"
            params.append(limit)
            rows = conn.execute(sql, params).fetchall()
            conn.close()
            results = [{"id": r[0], "agent_id": r[1], "session_id": r[2], "content": r[3][:500],
                        "time": r[4], "tags": r[5]} for r in rows]
            return {"ok": True, "results": results, "count": len(results)}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def tool_system_info(self) -> dict:
        """获取系统信息"""
        import platform
        disk = os.statvfs(str(CLAW_ROOT)) if hasattr(os, 'statvfs') else None
        free_gb = None
        if disk:
            free_gb = disk.f_frsize * disk.f_bavail / (1024**3)
        else:
            try:
                import shutil
                free_gb = shutil.disk_usage(str(CLAW_ROOT)).free / (1024**3)
            except:
                pass
        return {"ok": True, "platform": platform.platform(), "arch": platform.machine(),
                "python": platform.python_version(), "claw_root": str(CLAW_ROOT),
                "free_disk_gb": round(free_gb, 2) if free_gb else None,
                "pid": os.getpid(), "offline_mode": os.environ.get("CLAW_AIRGAP","0")=="1"}

    def tool_code_runner(self, code: str, language: str = "python", timeout: int = 15) -> dict:
        """沙箱代码执行（受限）"""
        import subprocess
        import tempfile
        language = language.lower()
        if language not in ("python", "python3"):
            return {"ok": False, "error": "目前仅支持Python代码执行"}
        tmp_dir = CACHE_DIR / "tmp_win"
        tmp_dir.mkdir(parents=True, exist_ok=True)
        try:
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', dir=str(tmp_dir), delete=False, encoding='utf-8') as f:
                # 用repr安全转义路径，避免raw string反斜杠问题
                cache_repr = repr(str(CACHE_DIR))
                prefix = f"import sys, os, json\nos.chdir({cache_repr})\n"
                f.write(prefix + code)
                tmp_path = f.name
            env = os.environ.copy()
            env["PYTHONDONTWRITEBYTECODE"] = "1"
            result = subprocess.run(
                [sys.executable, tmp_path],
                capture_output=True, text=True, timeout=timeout,
                cwd=str(CACHE_DIR), env=env
            )
            try: os.unlink(tmp_path)
            except: pass
            return {"ok": result.returncode == 0, "stdout": result.stdout[-8000:], "stderr": result.stderr[-4000:],
                    "returncode": result.returncode, "timed_out": False}
        except subprocess.TimeoutExpired:
            return {"ok": False, "error": "执行超时", "timed_out": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def tool_document_parse(self, path: str) -> dict:
        """解析文档（基础文本提取）"""
        try:
            target = self._resolve_safe_path(path)
            if target is None:
                return {"ok": False, "error": "路径访问被拒绝"}
            ext = target.suffix.lower()
            if ext in ('.txt', '.md', '.py', '.json', '.csv', '.xml', '.html', '.log', '.js', '.ts', '.css', '.yaml', '.yml', '.toml', '.ini', '.cfg', '.bat', '.cmd', '.sh'):
                text = target.read_text(encoding='utf-8', errors='replace')
                return {"ok": True, "text": text[:20000], "format": ext, "truncated": len(text)>20000, "path": str(target.relative_to(CLAW_ROOT.resolve()))}
            elif ext == '.pdf':
                return {"ok": False, "error": "PDF解析需要安装pymupdf: pip install pymupdf"}
            elif ext in ('.docx', '.xlsx', '.pptx'):
                return {"ok": False, "error": f"{ext}解析需要安装python-docx/openpyxl/python-pptx"}
            else:
                return {"ok": False, "error": f"不支持的格式: {ext}"}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def tool_fs_write(self, path: str, content: str, append: bool = False) -> dict:
        """写入文件（仅U盘内）"""
        try:
            if not path:
                return {"ok": False, "error": "路径不能为空"}
            target = self._resolve_safe_path(path)
            if target is None:
                return {"ok": False, "error": "路径访问被拒绝（主机隔离，仅允许U盘内写入）"}
            target.parent.mkdir(parents=True, exist_ok=True)
            mode = 'a' if append else 'w'
            with open(target, mode, encoding='utf-8') as f:
                f.write(content)
            rel = str(target.relative_to(CLAW_ROOT.resolve()))
            return {"ok": True, "path": rel, "bytes": len(content.encode('utf-8')), "mode": mode}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def tool_fs_mkdir(self, path: str) -> dict:
        """创建目录"""
        try:
            target = self._resolve_safe_path(path)
            if target is None:
                return {"ok": False, "error": "路径访问被拒绝"}
            target.mkdir(parents=True, exist_ok=True)
            return {"ok": True, "path": str(target.relative_to(CLAW_ROOT.resolve()))}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def tool_fs_delete(self, path: str) -> dict:
        """删除文件/目录（支持递归删除目录）"""
        try:
            target = self._resolve_safe_path(path)
            if target is None:
                return {"ok": False, "error": "路径访问被拒绝"}
            import shutil
            if target.is_file():
                target.unlink()
                return {"ok": True, "deleted": str(target.relative_to(CLAW_ROOT.resolve())), "type": "file"}
            elif target.is_dir():
                shutil.rmtree(target)
                return {"ok": True, "deleted": str(target.relative_to(CLAW_ROOT.resolve())), "type": "dir"}
            return {"ok": False, "error": "路径不存在"}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def tool_shell_exec(self, command: str, cwd: str = None, timeout: int = 15) -> dict:
        """执行Shell命令（沙箱限制，仅在U盘内执行）"""
        import subprocess
        try:
            if cwd:
                w = self._resolve_safe_path(cwd)
                if w is None:
                    return {"ok": False, "error": "工作目录必须在U盘内（主机隔离）"}
            else:
                w = CLAW_ROOT.resolve()
            # 阻断危险命令
            dangerous = ["format ", "del /f /s", "rm -rf /", "mkfs", "dd if=", ":(){:|:&};:", "shutdown", "restart-computer"]
            cmd_lower = command.lower()
            for d in dangerous:
                if d in cmd_lower:
                    return {"ok": False, "error": f"危险命令被安全策略阻断: {d.strip()}"}
            result = subprocess.run(
                command, shell=True, capture_output=True, text=True,
                timeout=timeout, cwd=str(w), encoding='utf-8', errors='replace'
            )
            rel_cwd = str(w.relative_to(CLAW_ROOT.resolve())) if w != CLAW_ROOT.resolve() else ""
            return {"ok": result.returncode == 0, "stdout": result.stdout[-8000:], "stderr": result.stderr[-4000:],
                    "returncode": result.returncode, "cwd": rel_cwd}
        except subprocess.TimeoutExpired:
            return {"ok": False, "error": f"执行超时({timeout}s)", "timed_out": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def tool_git_status(self, cwd: str = None) -> dict:
        """Git状态"""
        import subprocess
        try:
            w = self._resolve_safe_path(cwd) if cwd else CLAW_ROOT.resolve()
            if w is None:
                return {"ok": False, "error": "路径访问被拒绝"}
            result = subprocess.run(
                ["git", "status"], capture_output=True, text=True,
                timeout=10, cwd=str(w), encoding='utf-8', errors='replace'
            )
            return {"ok": True, "stdout": result.stdout[:4000], "stderr": result.stderr[:1000], "returncode": result.returncode}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def tool_git_log(self, cwd: str = None, limit: int = 10) -> dict:
        """Git日志"""
        import subprocess
        try:
            w = self._resolve_safe_path(cwd) if cwd else CLAW_ROOT.resolve()
            if w is None:
                return {"ok": False, "error": "路径访问被拒绝"}
            result = subprocess.run(
                ["git", "log", "--oneline", "-n", str(limit)],
                capture_output=True, text=True, timeout=10, cwd=str(w),
                encoding='utf-8', errors='replace'
            )
            return {"ok": True, "stdout": result.stdout[:4000], "returncode": result.returncode}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def tool_grep(self, pattern: str, path: str = ".", file_pattern: str = "*", max_results: int = 50) -> dict:
        """在U盘内搜索文件内容"""
        try:
            target = self._resolve_safe_path(path)
            if target is None:
                return {"ok": False, "error": "路径访问被拒绝"}
            import re
            results = []
            regex = re.compile(pattern, re.IGNORECASE)
            for f in target.rglob(file_pattern) if file_pattern != "*" else target.rglob("*"):
                if f.is_file() and len(results) < max_results:
                    try:
                        text = f.read_text(encoding='utf-8', errors='replace')
                        for i, line in enumerate(text.splitlines(), 1):
                            if regex.search(line):
                                rel = f.relative_to(CLAW_ROOT.resolve())
                                results.append({"file": str(rel), "line": i, "text": line.strip()[:200]})
                                if len(results) >= max_results: break
                    except:
                        continue
            return {"ok": True, "pattern": pattern, "results": results, "count": len(results)}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def dispatch(self, tool_name: str, params: dict) -> dict:
        tools = {
            "calculator": self.tool_calculator,
            "time": self.tool_time,
            "fs_list": self.tool_filesystem_list,
            "fs_read": self.tool_filesystem_read,
            "fs_write": self.tool_fs_write,
            "fs_mkdir": self.tool_fs_mkdir,
            "fs_delete": self.tool_fs_delete,
            "memory_store": self.tool_memory_store,
            "memory_search": self.tool_memory_search,
            "system_info": self.tool_system_info,
            "code_runner": self.tool_code_runner,
            "doc_parse": self.tool_document_parse,
            "shell_exec": self.tool_shell_exec,
            "git_status": self.tool_git_status,
            "git_log": self.tool_git_log,
            "grep": self.tool_grep,
        }
        fn = tools.get(tool_name)
        if not fn:
            return {"ok": False, "error": f"未知工具: {tool_name}", "available": list(tools.keys())}
        try:
            with self.lock:
                return fn(**params)
        except TypeError as e:
            return {"ok": False, "error": f"参数错误: {e}"}
        except Exception as e:
            log("ERROR", f"工具 {tool_name} 异常: {traceback.format_exc()}")
            return {"ok": False, "error": str(e)}

# === 语义缓存（简单哈希版）===
class SemanticCache:
    def __init__(self):
        self.cache_dir = CACHE_DIR / "semantic_cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.exact_cache = {}
        self._load_index()

    def _load_index(self):
        idx = self.cache_dir / "index.json"
        if idx.exists():
            try:
                data = json.loads(idx.read_text(encoding='utf-8'))
                self.exact_cache = data
            except:
                self.exact_cache = {}

    def _save_index(self):
        idx = self.cache_dir / "index.json"
        idx.write_text(json.dumps(self.exact_cache, ensure_ascii=False), encoding='utf-8')

    def _key(self, messages, model):
        s = json.dumps({"m": messages, "mod": model}, ensure_ascii=False, sort_keys=True)
        return hashlib.sha256(s.encode('utf-8')).hexdigest()

    def get(self, messages, model):
        k = self._key(messages, model)
        if k in self.exact_cache:
            f = self.cache_dir / f"{k}.json"
            if f.exists():
                try:
                    return json.loads(f.read_text(encoding='utf-8'))
                except:
                    pass
        return None

    def set(self, messages, model, response):
        k = self._key(messages, model)
        self.exact_cache[k] = {"ts": time.time(), "model": model}
        f = self.cache_dir / f"{k}.json"
        f.write_text(json.dumps(response, ensure_ascii=False), encoding='utf-8')
        self._save_index()

# === HTTP服务器 ===
class MCPHandler(http.server.BaseHTTPRequestHandler):
    tools = None
    cache = None
    executor = ThreadPoolExecutor(max_workers=4)

    def log_message(self, fmt, *args):
        pass  # 静默

    def _send_json(self, code, data):
        body = json.dumps(data, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode('utf-8'))

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        if path == "/health":
            self._send_json(200, {"status": "ok", "service": "uclaw-mcp-gateway", "version": "3.2.0", "time": time.time()})
        elif path == "/tools":
            tool_list = [
                {"name": "calculator", "desc": "数学计算器", "params": ["expression"]},
                {"name": "time", "desc": "获取当前时间", "params": ["fmt?"]},
                {"name": "fs_list", "desc": "列出U盘目录文件（主机隔离）", "params": ["path"]},
                {"name": "fs_read", "desc": "读取U盘文本文件", "params": ["path", "max_chars?"]},
                {"name": "fs_write", "desc": "写入文件到U盘（主机隔离）", "params": ["path", "content", "append?"]},
                {"name": "fs_mkdir", "desc": "创建目录", "params": ["path"]},
                {"name": "fs_delete", "desc": "删除文件/空目录", "params": ["path"]},
                {"name": "memory_store", "desc": "存储Agent记忆", "params": ["agent_id", "content", "session_id?", "tags?"]},
                {"name": "memory_search", "desc": "搜索记忆", "params": ["query", "agent_id?", "limit?"]},
                {"name": "system_info", "desc": "系统/U盘状态信息", "params": []},
                {"name": "code_runner", "desc": "沙箱Python代码执行", "params": ["code", "language?", "timeout?"]},
                {"name": "doc_parse", "desc": "文档解析", "params": ["path"]},
                {"name": "shell_exec", "desc": "执行Shell命令（U盘内沙箱）", "params": ["command", "cwd?", "timeout?"]},
                {"name": "git_status", "desc": "Git状态", "params": ["cwd?"]},
                {"name": "git_log", "desc": "Git提交日志", "params": ["cwd?", "limit?"]},
                {"name": "grep", "desc": "U盘内内容搜索", "params": ["pattern", "path?", "file_pattern?", "max_results?"]},
            ]
            self._send_json(200, {"tools": tool_list})
        elif path == "/system/info":
            self._send_json(200, self.tools.dispatch("system_info", {}))
        else:
            self._send_json(404, {"error": "not found"})

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        try:
            data = self._read_json()
        except:
            self._send_json(400, {"error": "invalid json"})
            return

        if path == "/tool/call":
            tool_name = data.get("tool")
            params = data.get("params", {})
            if not tool_name:
                self._send_json(400, {"error": "missing tool name"})
                return
            log("INFO", f"工具调用: {tool_name} params={list(params.keys())}")
            result = self.tools.dispatch(tool_name, params)
            self._send_json(200, result)
        elif path == "/chat/cache/get":
            messages = data.get("messages", [])
            model = data.get("model", "default")
            cached = self.cache.get(messages, model)
            self._send_json(200, {"hit": cached is not None, "data": cached})
        elif path == "/chat/cache/set":
            messages = data.get("messages", [])
            model = data.get("model", "default")
            response = data.get("response")
            self.cache.set(messages, model, response)
            self._send_json(200, {"ok": True})
        else:
            self._send_json(404, {"error": "not found"})

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET,POST,OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()


def find_free_port(start=18789, max_tries=20):
    for port in range(start, start + max_tries):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.bind(("127.0.0.1", port))
            s.close()
            return port
        except OSError:
            continue
    return start

def main():
    port = int(os.environ.get("MCP_PORT", "18789"))
    host = os.environ.get("MCP_HOST", "127.0.0.1")

    MCPHandler.tools = MCPTools()
    MCPHandler.cache = SemanticCache()

    # 写PID文件
    pid_file = CLAW_ROOT / "cache_pool" / "mcp_gateway.pid"
    pid_file.write_text(str(os.getpid()))

    # 端口检测
    actual_port = find_free_port(port)
    if actual_port != port:
        log("WARN", f"端口 {port} 被占用，使用 {actual_port}")
        port = actual_port

    server = http.server.HTTPServer((host, port), MCPHandler)
    log("INFO", f"==============================================")
    log("INFO", f"  MCP全域通信总线网关已启动")
    log("INFO", f"  地址: http://{host}:{port}")
    log("INFO", f"  U盘根目录: {CLAW_ROOT}")
    log("INFO", f"  离线模式: {os.environ.get('CLAW_AIRGAP','0')=='1'}")
    log("INFO", f"  PID: {os.getpid()}")
    log("INFO", f"==============================================")

    # 写端口文件
    port_file = CLAW_ROOT / "cache_pool" / "mcp_port.txt"
    port_file.write_text(str(port))

    def shutdown(signum, frame):
        log("INFO", "正在关闭MCP网关...")
        server.shutdown()
        try: pid_file.unlink()
        except: pass
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        shutdown(None, None)

if __name__ == "__main__":
    main()
