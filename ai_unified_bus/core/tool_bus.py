#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, sys, json, subprocess, time, re, shutil
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass
from typing import Any, Optional, List

@dataclass
class ToolResult:
    success: bool
    data: Any = None
    error: Optional[str] = None
    artifacts: List[str] = None
    def to_dict(self):
        return {"success": self.success, "data": self.data, "error": self.error,
                "artifacts": self.artifacts or []}

class ToolBus:
    def __init__(self, claw_root):
        self.claw_root = Path(claw_root).resolve()
        for d in ["cache_pool", "memory_store", "cache_pool/tmp_code", "output", "reports", "scripts/auto"]:
            (self.claw_root/d).mkdir(parents=True, exist_ok=True)
        self.mem_db = self.claw_root/"memory_store"/"tool_mem.db"
        self.mem_file = self.claw_root/"memory_store"/"memories.jsonl"
        self.tools = {}
        self._register_all()

    def _safe(self, p):
        """Resolve path safely within claw_root"""
        if not p:
            return None
        try:
            pp = Path(p)
            if not pp.is_absolute():
                pp = self.claw_root / pp
            pp = pp.resolve()
            pp.relative_to(self.claw_root.resolve())
            return pp
        except Exception:
            try:
                return (self.claw_root / Path(p).name).resolve()
            except:
                return None

    def _rel(self, fp):
        """Get relative path string"""
        try:
            return str(fp.resolve().relative_to(self.claw_root.resolve())).replace(chr(92), "/")
        except:
            return fp.name

    def execute(self, tool_name, **kwargs):
        if tool_name not in self.tools:
            return ToolResult(False, error=f"Unknown tool: {tool_name}")
        try:
            r = self.tools[tool_name]["func"](**kwargs)
            if isinstance(r, ToolResult):
                return r
            if isinstance(r, dict):
                arts = r.get("artifacts") if isinstance(r, dict) else None
                return ToolResult(r.get("success", True), data=r.get("data", r),
                                  error=r.get("error"), artifacts=arts)
            return ToolResult(True, data=r)
        except Exception as e:
            return ToolResult(False, error=f"{type(e).__name__}: {e}")

    def _register_all(self):
        T = self.tools

        # === write_file ===
        def write_file(path, content, encoding="utf-8", append=False):
            try:
                fp = self._safe(path)
                if fp is None: return ToolResult(False, error="Invalid path")
                fp.parent.mkdir(parents=True, exist_ok=True)
                if append:
                    with open(fp, "a", encoding=encoding) as f:
                        f.write(content)
                else:
                    fp.write_text(content, encoding=encoding)
                rp = self._rel(fp)
                return ToolResult(True, data={"path": rp, "size": len(content.encode(encoding))}, artifacts=[rp])
            except Exception as e:
                return ToolResult(False, error=str(e))
        T["write_file"] = {
            "func": write_file,
            "description": "Write content to a file (creates parent dirs if needed)",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path relative to workspace"},
                    "content": {"type": "string", "description": "Complete file content to write"},
                    "encoding": {"type": "string", "description": "File encoding (default utf-8)"},
                    "append": {"type": "boolean", "description": "Append instead of overwrite"}
                },
                "required": ["path", "content"]
            }
        }

        # === read_file ===
        def read_file(path, encoding="utf-8", max_chars=200000):
            try:
                fp = self._safe(path)
                if fp is None: return ToolResult(False, error="Invalid path")
                if not fp.exists(): return ToolResult(False, error="File not found")
                content = fp.read_text(encoding=encoding, errors="replace")
                if len(content) > max_chars:
                    content = content[:max_chars] + f"\n... [truncated, total {fp.stat().st_size} bytes]"
                return ToolResult(True, data={"path": self._rel(fp), "content": content, "size": fp.stat().st_size})
            except Exception as e:
                return ToolResult(False, error=str(e))
        T["read_file"] = {
            "func": read_file,
            "description": "Read file content",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path"},
                    "max_chars": {"type": "integer", "description": "Max characters to read"}
                },
                "required": ["path"]
            }
        }

        # === append_file ===
        def append_file(path, content, encoding="utf-8"):
            return write_file(path, content, encoding, append=True)
        T["append_file"] = {
            "func": append_file,
            "description": "Append content to end of file",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path"},
                    "content": {"type": "string", "description": "Content to append"}
                },
                "required": ["path", "content"]
            }
        }

        # === delete_file ===
        def delete_file(path):
            try:
                fp = self._safe(path)
                if fp is None: return ToolResult(False, error="Invalid path")
                if fp.exists():
                    if fp.is_file():
                        fp.unlink()
                    elif fp.is_dir():
                        shutil.rmtree(str(fp))
                return ToolResult(True, data={"path": self._rel(fp), "deleted": True})
            except Exception as e:
                return ToolResult(False, error=str(e))
        T["delete_file"] = {
            "func": delete_file,
            "description": "Delete a file or directory",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string", "description": "Path to delete"}},
                "required": ["path"]
            }
        }

        # === list_files ===
        def list_files(path=".", pattern="*", recursive=False):
            try:
                fp = self._safe(path)
                if fp is None: return ToolResult(False, error="Invalid path")
                if not fp.is_dir(): return ToolResult(False, error="Not a directory")
                glob_func = fp.rglob if recursive else fp.glob
                files, dirs = [], []
                for entry in glob_func(pattern):
                    rp = self._rel(entry)
                    try:
                        if entry.is_file():
                            files.append({"path": rp, "size": entry.stat().st_size})
                        elif entry.is_dir():
                            dirs.append(rp)
                    except:
                        pass
                return ToolResult(True, data={"files": files, "dirs": dirs, "file_count": len(files), "dir_count": len(dirs), "items": files + [{"path":d,"type":"dir"} for d in dirs]})
            except Exception as e:
                return ToolResult(False, error=str(e))
        T["list_files"] = {
            "func": list_files,
            "description": "List files and directories",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Directory path (default .)"},
                    "pattern": {"type": "string", "description": "Glob pattern (default *)"},
                    "recursive": {"type": "boolean", "description": "Search recursively"}
                }
            }
        }

        # === mkdir ===
        def mkdir(path):
            try:
                fp = self._safe(path)
                if fp is None: return ToolResult(False, error="Invalid path")
                fp.mkdir(parents=True, exist_ok=True)
                return ToolResult(True, data={"path": self._rel(fp), "created": True})
            except Exception as e:
                return ToolResult(False, error=str(e))
        T["mkdir"] = {
            "func": mkdir,
            "description": "Create directory (and parents)",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string", "description": "Directory path"}},
                "required": ["path"]
            }
        }

        # === run_python ===
        def run_python(code, timeout=30):
            td = self.claw_root/"cache_pool"/"tmp_code"
            td.mkdir(parents=True, exist_ok=True)
            import tempfile
            try:
                with tempfile.NamedTemporaryFile(mode="w", suffix=".py", dir=str(td), delete=False, encoding="utf-8") as f:
                    f.write(f"import sys, os\nos.chdir({repr(str(self.claw_root))})\nsys.path.insert(0, os.getcwd())\n"+code)
                    tp = f.name
                env = os.environ.copy()
                env["PYTHONDONTWRITEBYTECODE"] = "1"
                r = subprocess.run([sys.executable, tp], capture_output=True, text=True, timeout=timeout,
                                   cwd=str(self.claw_root), env=env)
                try: os.unlink(tp)
                except: pass
                return ToolResult(r.returncode == 0, data={
                    "stdout": r.stdout[-12000:], "stderr": r.stderr[-6000:],
                    "returncode": r.returncode
                })
            except subprocess.TimeoutExpired:
                return ToolResult(False, error=f"Execution timed out after {timeout}s")
            except Exception as e:
                return ToolResult(False, error=str(e))
        T["run_python"] = {
            "func": run_python,
            "description": "Execute Python code in sandboxed workspace",
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {"type": "string", "description": "Python source code to execute"},
                    "timeout": {"type": "integer", "description": "Timeout in seconds (default 30)"}
                },
                "required": ["code"]
            }
        }

        # === verify_file_exists ===
        def verify_file_exists(path):
            try:
                fp = self._safe(path)
                if fp is None: return ToolResult(False, error="Invalid path")
                ex = fp.exists() and fp.is_file()
                d = {"path": self._rel(fp), "exists": ex}
                if ex: d["size"] = fp.stat().st_size
                return ToolResult(ex, data=d)
            except Exception as e:
                return ToolResult(False, error=str(e))
        T["verify_file_exists"] = {
            "func": verify_file_exists,
            "description": "Check if a file exists",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string", "description": "File path"}},
                "required": ["path"]
            }
        }

        # === verify_python_runs ===
        def verify_python_runs(file_path):
            try:
                fp = self._safe(file_path)
                if fp is None: return ToolResult(False, error="Invalid path")
                if not fp.exists(): return ToolResult(False, error="File not found")
                r = subprocess.run([sys.executable, "-m", "py_compile", str(fp)],
                                   capture_output=True, text=True, timeout=15)
                ok = r.returncode == 0
                return ToolResult(ok, data={
                    "file": self._rel(fp), "syntax_valid": ok,
                    "error": r.stderr.strip() if not ok else None
                })
            except subprocess.TimeoutExpired:
                return ToolResult(False, error="Syntax check timed out")
            except Exception as e:
                return ToolResult(False, error=str(e))
        T["verify_python_runs"] = {
            "func": verify_python_runs,
            "description": "Verify Python file has valid syntax (compile check)",
            "parameters": {
                "type": "object",
                "properties": {"file_path": {"type": "string", "description": "Path to .py file"}},
                "required": ["file_path"]
            }
        }

        # === shell_exec ===
        # 危险命令黑名单
        DANGEROUS_PATTERNS = [
            r"rm\s+-rf\s+/", r"del\s+/[sqf]\s+[A-Za-z]:\\Windows", r"format\s+[A-Za-z]:",
            r"mkfs", r"dd\s+if=", r":(){:\|:&};:", r">\s*/dev/sd", r"chmod\s+-R\s+777\s+/",
            r"shutdown", r"reboot", r"halt", r"poweroff", r"rmdir\s+/s\s+C:\\Windows",
            r"reg\s+delete\s+HKLM", r"reg\s+delete\s+HKCU\\Software\\Microsoft\\Windows",
            r"taskkill\s+/f\s+/im\s+lsass", r"wmic\s+.*\s+delete", r"cipher\s+/w",
        ]
        import re as _re
        def _is_dangerous(cmd):
            cmd_lower = cmd.lower()
            for pat in DANGEROUS_PATTERNS:
                if _re.search(pat, cmd_lower):
                    return True
            return False

        def shell_exec(command, timeout=30, cwd=None):
            if _is_dangerous(command):
                return ToolResult(False, error=f"命令被安全策略拦截：可能破坏系统。请使用更安全的方式操作。")
            try:
                workdir = str(self._safe(cwd) if cwd else self.claw_root)
                r = subprocess.run(command, shell=True, capture_output=True, text=True,
                                   timeout=timeout, cwd=workdir,
                                   env={**os.environ, "PYTHONDONTWRITEBYTECODE":"1"})
                return ToolResult(r.returncode == 0, data={
                    "stdout": r.stdout[-12000:], "stderr": r.stderr[-6000:],
                    "returncode": r.returncode, "command": command
                })
            except subprocess.TimeoutExpired:
                return ToolResult(False, error=f"Command timed out after {timeout}s")
            except Exception as e:
                return ToolResult(False, error=str(e))
        T["shell_exec"] = {
            "func": shell_exec,
            "description": "Execute a shell command in workspace",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string", "description": "Shell command to run"},
                    "timeout": {"type": "integer", "description": "Timeout in seconds"}
                },
                "required": ["command"]
            }
        }

        # === grep ===
        def grep(pattern, path=".", file_pattern="*", max_results=50):
            try:
                fp = self._safe(path)
                if fp is None: return ToolResult(False, error="Invalid path")
                results = []
                search_root = fp if fp.is_dir() else fp.parent
                pat = re.compile(pattern, re.IGNORECASE)
                for fpath in search_root.rglob(file_pattern):
                    if not fpath.is_file(): continue
                    try:
                        lines = fpath.read_text(encoding="utf-8", errors="replace").splitlines()
                        for i, line in enumerate(lines, 1):
                            if pat.search(line):
                                results.append({
                                    "file": self._rel(fpath), "line": i,
                                    "content": line.strip()[:300]
                                })
                                if len(results) >= max_results: break
                    except: continue
                    if len(results) >= max_results: break
                return ToolResult(True, data={"pattern": pattern, "matches": results, "count": len(results)})
            except Exception as e:
                return ToolResult(False, error=str(e))
        T["grep"] = {
            "func": grep,
            "description": "Search for text pattern in files",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string", "description": "Regex pattern to search"},
                    "path": {"type": "string", "description": "Search directory (default .)"},
                    "file_pattern": {"type": "string", "description": "File glob pattern"},
                    "max_results": {"type": "integer", "description": "Max matches to return"}
                },
                "required": ["pattern"]
            }
        }

        # === fetch_url ===
        def fetch_url(url, timeout=15, max_chars=50000):
            try:
                import urllib.request
                req = urllib.request.Request(url, headers={"User-Agent": "uClaw/4.0"})
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    raw = resp.read()
                    enc = resp.headers.get_content_charset() or "utf-8"
                    content = raw.decode(enc, errors="replace")
                    if len(content) > max_chars:
                        content = content[:max_chars] + f"\n... [truncated]"
                    return ToolResult(True, data={"url": url, "status": resp.status, "content": content, "length": len(raw)})
            except Exception as e:
                return ToolResult(False, error=str(e))
        T["fetch_url"] = {
            "func": fetch_url,
            "description": "Fetch web page content from URL",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "Full URL to fetch"},
                    "timeout": {"type": "integer", "description": "Timeout in seconds"}
                },
                "required": ["url"]
            }
        }

        # === save_memory ===
        def save_memory(key, value, tags=""):
            try:
                self.mem_file.parent.mkdir(parents=True, exist_ok=True)
                entry = {
                    "key": key, "value": value,
                    "tags": [x.strip() for x in tags.split(",") if x.strip()],
                    "ts": datetime.now().isoformat()
                }
                with open(self.mem_file, "a", encoding="utf-8") as f:
                    f.write(json.dumps(entry, ensure_ascii=False) + "\n")
                return ToolResult(True, data={"key": key, "saved": True})
            except Exception as e:
                return ToolResult(False, error=str(e))
        T["save_memory"] = {
            "func": save_memory,
            "description": "Save a key-value memory entry for later recall",
            "parameters": {
                "type": "object",
                "properties": {
                    "key": {"type": "string", "description": "Memory key/title"},
                    "value": {"type": "string", "description": "Memory content"},
                    "tags": {"type": "string", "description": "Comma-separated tags"}
                },
                "required": ["key", "value"]
            }
        }

        # === search_memory ===
        def search_memory(query, limit=10):
            try:
                if not self.mem_file.exists():
                    return ToolResult(True, data={"results": [], "count": 0})
                ql = query.lower()
                kws = [k for k in ql.split() if len(k) > 1]
                results = []
                for line in reversed(self.mem_file.read_text(encoding="utf-8").splitlines()):
                    try:
                        entry = json.loads(line)
                        text = (entry.get("key","") + " " + entry.get("value","") + " " + " ".join(entry.get("tags",[]))).lower()
                        score = sum(1 for k in kws if k in text)
                        if ql in text: score += 3
                        if score > 0:
                            entry["_score"] = score
                            results.append(entry)
                        if len(results) >= limit: break
                    except: continue
                results.sort(key=lambda x: x["_score"], reverse=True)
                return ToolResult(True, data={"results": results, "count": len(results)})
            except Exception as e:
                return ToolResult(False, error=str(e))
        T["search_memory"] = {
            "func": search_memory,
            "description": "Search saved memories by keyword",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query"},
                    "limit": {"type": "integer", "description": "Max results"}
                },
                "required": ["query"]
            }
        }

        # === KING TOOLS: 注册所有king模块的工具（使用正确的register方式） ===
        self._register_king_tools()

        # === 联网能力 ===
        self._add_web_tools()

        # === 文件解析和数据处理能力 ===
        self._add_data_tools()

    def register(self, name, func, description, parameters=None):
        """公开的注册方法，供外部模块注册工具"""
        self.tools[name] = {
            "func": func,
            "description": description,
            "parameters": parameters or {"type": "object", "properties": {}, "required": []}
        }

    def _register_king_tools(self):
        """注册所有king tools，使用正确的参数schema"""
        T = self.tools
        try:
            try:
                from ai_unified_bus.king_tools.design_tools import register_tools as reg_design
                from ai_unified_bus.king_tools.finance_tools import register_tools as reg_finance
                from ai_unified_bus.king_tools.media_tools import register_tools as reg_media
                from ai_unified_bus.king_tools.ai_gen_tools import register_tools as reg_aigen
            except ImportError:
                import sys as _sys
                _here = str(Path(__file__).resolve().parent.parent)  # ai_unified_bus/
                _parent = str(Path(_here).parent)                   # uClaw_Udisk/
                for _p in (_here, _parent):
                    if _p not in _sys.path: _sys.path.insert(0, _p)
                from king_tools.design_tools import register_tools as reg_design
                from king_tools.finance_tools import register_tools as reg_finance
                from king_tools.media_tools import register_tools as reg_media
                from king_tools.ai_gen_tools import register_tools as reg_aigen
            reg_design(self)
            reg_finance(self)
            reg_media(self)
            reg_aigen(self)
            print(f"[ToolBus] {len(T)} tools total (king OK)", flush=True)
        except Exception as _e:
            import traceback
            print(f"[ToolBus WARN] King tools: {_e}", flush=True)
            traceback.print_exc()
            print(f"[ToolBus] {len(T)} tools total (king partial)", flush=True)

    def _add_web_tools(self):
        """联网搜索和网页提取工具"""
        T = self.tools

        # === web_search: 多引擎搜索（无需API Key） ===
        def web_search(query, max_results=8):
            """Try multiple search engines, return first successful result"""
            errors = []
            # Try DuckDuckGo HTML (most reliable for scraping)
            try:
                r = _ddg_search(query, max_results)
                if r.success and r.data.get("count", 0) > 0:
                    return r
                errors.append(f"ddg: {r.error or 'no results'}")
            except Exception as e:
                errors.append(f"ddg: {e}")
            # Try DuckDuckGo lite
            try:
                r = _ddg_lite_search(query, max_results)
                if r.success and r.data.get("count", 0) > 0:
                    return r
                errors.append(f"ddg-lite: {r.error or 'no results'}")
            except Exception as e:
                errors.append(f"ddg-lite: {e}")
            # Try Bing
            try:
                r = web_search_bing(query, max_results)
                if r.success and r.data.get("count", 0) > 0:
                    return r
                errors.append(f"bing: {r.error or 'no results'}")
            except Exception as e:
                errors.append(f"bing: {e}")
            return ToolResult(False, error="All search engines failed: " + "; ".join(errors[:3]))

        def _ddg_search(query, max_results=8):
            """DuckDuckGo HTML search"""
            import urllib.request, urllib.parse, re as _re, html as _htmlmod
            q = urllib.parse.quote(query)
            url = f"https://html.duckduckgo.com/html/?q={q}"
            req = urllib.request.Request(url, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml",
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8"
            })
            with urllib.request.urlopen(req, timeout=15) as resp:
                h = resp.read().decode("utf-8", errors="replace")
            results = []
            # DDG HTML: <a class="result__a" href="...">title</a>
            links = _re.findall(r'<a[^>]*class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', h, _re.DOTALL)
            snippets = _re.findall(r'<a[^>]*class="result__snippet"[^>]*>(.*?)</a>', h, _re.DOTALL)
            for i, (href, title) in enumerate(links[:max_results+5]):
                # Skip ads (duckduckgo.com/y.js or ad_domain)
                if 'ad_domain' in href or '/y.js' in href or 'sponsored' in href.lower():
                    continue
                # DDG redirects through /l/?uddg=
                real_url = href
                m = _re.search(r'uddg=([^&]+)', href)
                if m:
                    real_url = urllib.parse.unquote(m.group(1))
                clean_title = _htmlmod.unescape(_re.sub(r'<[^>]+>', '', title)).strip()
                snippet = ""
                if i < len(snippets):
                    snippet = _htmlmod.unescape(_re.sub(r'<[^>]+>', '', snippets[i])).strip()
                if real_url.startswith('http') and 'duckduckgo.com' not in real_url:
                    results.append({"title": clean_title, "url": real_url, "snippet": snippet[:300]})
                if len(results) >= max_results:
                    break
            return ToolResult(True, data={"query": query, "results": results, "count": len(results), "source": "duckduckgo"})

        def _ddg_lite_search(query, max_results=8):
            """DuckDuckGo Lite (simpler HTML, easier to parse)"""
            import urllib.request, urllib.parse, re as _re, html as _htmlmod
            q = urllib.parse.quote(query)
            url = f"https://lite.duckduckgo.com/lite/?q={q}"
            req = urllib.request.Request(url, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept-Language": "zh-CN,zh;q=0.9"
            })
            with urllib.request.urlopen(req, timeout=15) as resp:
                h = resp.read().decode("utf-8", errors="replace")
            results = []
            # DDG Lite uses table layout: <a class="result-link" href="...">title</a>
            rows = _re.findall(r'<tr[^>]*>(.*?)</tr>', h, _re.DOTALL)
            for row in rows:
                link_m = _re.search(r'<a[^>]*class="result-link"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', row, _re.DOTALL)
                snip_m = _re.search(r'<td[^>]*class="result-snippet"[^>]*>(.*?)</td>', row, _re.DOTALL)
                if link_m:
                    href = link_m.group(1)
                    title = _htmlmod.unescape(_re.sub(r'<[^>]+>', '', link_m.group(2))).strip()
                    snippet = ""
                    if snip_m:
                        snippet = _htmlmod.unescape(_re.sub(r'<[^>]+>', '', snip_m.group(1))).strip()
                    # DDG lite redirects through /l/?uddg=
                    m = _re.search(r'uddg=([^&]+)', href)
                    real_url = urllib.parse.unquote(m.group(1)) if m else href
                    if real_url.startswith('http'):
                        results.append({"title": title, "url": real_url, "snippet": snippet[:300]})
                    if len(results) >= max_results:
                        break
            return ToolResult(True, data={"query": query, "results": results, "count": len(results), "source": "duckduckgo-lite"})

        def web_search_bing(query, max_results=8):
            import urllib.request, urllib.parse, re as _re, html as _htmlmod
            q = urllib.parse.quote(query)
            url = f"https://www.bing.com/search?q={q}&setlang=zh-CN"
            req = urllib.request.Request(url, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8"
            })
            with urllib.request.urlopen(req, timeout=15) as resp:
                html = resp.read().decode("utf-8", errors="replace")
            results = []
            # Bing wraps results in <li class="b_algo">, links are <h2><a href="...">
            # Try multiple patterns for robustness
            items = _re.findall(r'<li class="b_algo"(.*?)</li>', html, _re.DOTALL)
            for item in items[:max_results]:
                # Get href - Bing sometimes uses /ck/a?... redirect URLs
                href_m = _re.search(r'<h2[^>]*>\s*<a[^>]*href="([^"]+)"', item)
                if not href_m:
                    href_m = _re.search(r'<a[^>]*href="(https?://[^"]+)"', item)
                title_m = _re.search(r'<h2[^>]*>(.*?)</h2>', item, _re.DOTALL)
                snippet_m = _re.search(r'<p[^>]*>(.*?)</p>', item, _re.DOTALL)
                if href_m:
                    raw_url = href_m.group(1)
                    # Handle Bing redirect URLs
                    if raw_url.startswith('/ck/a?') or raw_url.startswith('https://www.bing.com/ck/a?'):
                        u_m = _re.search(r'[?&]u=([^&]+)', raw_url)
                        if u_m:
                            try:
                                raw_url = urllib.parse.unquote(u_m.group(1))
                                # Bing sometimes a1=... base64 encoded, skip those
                                if raw_url.startswith('a1='):
                                    # fallback: extract from actual visible URL in the caption
                                    cap_m = _re.search(r'<cite[^>]*>(.*?)</cite>', item)
                                    if cap_m:
                                        raw_url = 'https://' + _re.sub(r'<[^>]+>', '', cap_m.group(1)).strip()
                            except: pass
                    # HTML entities in title
                    title = ""
                    if title_m:
                        title = _htmlmod.unescape(_re.sub(r'<[^>]+>', '', title_m.group(1))).strip()
                    snippet = ""
                    if snippet_m:
                        snippet = _htmlmod.unescape(_re.sub(r'<[^>]+>', '', snippet_m.group(1))).strip()
                    # Clean up URL
                    if raw_url.startswith('http'):
                        results.append({"title": title or raw_url[:60], "url": raw_url, "snippet": snippet[:200]})
            return ToolResult(True, data={"query": query, "results": results, "count": len(results), "source": "bing"})

        T["web_search"] = {
            "func": web_search,
            "description": "Search the web (no API key needed) - returns title, url, snippet for each result",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query"},
                    "max_results": {"type": "integer", "description": "Max results (default 8)"}
                },
                "required": ["query"]
            }
        }

        # === web_extract: 提取网页正文文本 ===
        def web_extract(url, max_chars=30000):
            try:
                import urllib.request, re as _re
                req = urllib.request.Request(url, headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                })
                with urllib.request.urlopen(req, timeout=20) as resp:
                    raw = resp.read()
                    ct = resp.headers.get("Content-Type", "")
                    if "pdf" in ct.lower():
                        return ToolResult(True, data={"url": url, "content": "[PDF文件，建议用parse_file解析本地下载的PDF]", "is_pdf": True})
                    enc = resp.headers.get_content_charset() or "utf-8"
                    html = raw.decode(enc, errors="replace")
                # 提取title
                title_m = _re.search(r'<title[^>]*>(.*?)</title>', html, _re.DOTALL | _re.IGNORECASE)
                title = _re.sub(r'<[^>]+>', '', title_m.group(1)).strip() if title_m else ""
                # 移除script/style/nav/header/footer/aside
                html = _re.sub(r'<script[^>]*>.*?</script>', '', html, flags=_re.DOTALL | _re.IGNORECASE)
                html = _re.sub(r'<style[^>]*>.*?</style>', '', html, flags=_re.DOTALL | _re.IGNORECASE)
                html = _re.sub(r'<nav[^>]*>.*?</nav>', '', html, flags=_re.DOTALL | _re.IGNORECASE)
                html = _re.sub(r'<header[^>]*>.*?</header>', '', html, flags=_re.DOTALL | _re.IGNORECASE)
                html = _re.sub(r'<footer[^>]*>.*?</footer>', '', html, flags=_re.DOTALL | _re.IGNORECASE)
                # 提取正文（优先article/main标签）
                body = ""
                for tag in ['article', 'main', 'div[class*="content"]', 'div[id*="content"]', 'body']:
                    m = _re.search(rf'<{tag}[^>]*>(.*?)</{tag.split("[")[0]}>', html, _re.DOTALL | _re.IGNORECASE)
                    if m and len(m.group(1)) > 200:
                        body = m.group(1)
                        break
                if not body:
                    body = html
                # HTML转纯文本
                text = _re.sub(r'<br\s*/?>', '\n', body, flags=_re.IGNORECASE)
                text = _re.sub(r'</p>', '\n', text, flags=_re.IGNORECASE)
                text = _re.sub(r'</h[1-6]>', '\n\n', text, flags=_re.IGNORECASE)
                text = _re.sub(r'</li>', '\n', text, flags=_re.IGNORECASE)
                text = _re.sub(r'<[^>]+>', '', text)
                import html as _html
                text = _html.unescape(text)
                # 清理空白
                lines = [l.strip() for l in text.split('\n')]
                text = '\n'.join(l for l in lines if l)
                text = _re.sub(r'\n{3,}', '\n\n', text)
                if len(text) > max_chars:
                    text = text[:max_chars] + f"\n... [truncated, total {len(text)} chars]"
                return ToolResult(True, data={"url": url, "title": title, "content": text, "length": len(text)})
            except Exception as e:
                return ToolResult(False, error=f"Failed to extract {url}: {e}")

        T["web_extract"] = {
            "func": web_extract,
            "description": "Extract clean text content from a web page URL",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "Full URL to extract"},
                    "max_chars": {"type": "integer", "description": "Max characters (default 30000)"}
                },
                "required": ["url"]
            }
        }

    def _add_data_tools(self):
        """文件解析和数据处理工具"""
        T = self.tools

        # === pip_install: 安装Python包 ===
        def pip_install(package):
            try:
                r = subprocess.run(
                    [sys.executable, "-m", "pip", "install", package, "--quiet"],
                    capture_output=True, text=True, timeout=120
                )
                ok = r.returncode == 0
                msg = r.stdout[-2000:] if ok else (r.stderr[-2000:] or r.stdout[-2000:])
                return ToolResult(ok, data={"package": package, "output": msg})
            except subprocess.TimeoutExpired:
                return ToolResult(False, error="pip install timed out")
            except Exception as e:
                return ToolResult(False, error=str(e))

        T["pip_install"] = {
            "func": pip_install,
            "description": "Install a Python package via pip",
            "parameters": {
                "type": "object",
                "properties": {"package": {"type": "string", "description": "Package name (e.g. requests, pandas)"}},
                "required": ["package"]
            }
        }

        # === parse_file: 通用文件解析（PDF/Word/Excel/CSV/JSON/TXT） ===
        def parse_file(path, max_chars=50000):
            fp = self._safe(path)
            if fp is None or not fp.exists():
                return ToolResult(False, error="File not found")
            ext = fp.suffix.lower()
            try:
                if ext == ".pdf":
                    return _parse_pdf(fp, max_chars)
                elif ext in (".docx", ".doc"):
                    return _parse_docx(fp, max_chars)
                elif ext in (".xlsx", ".xls", ".csv"):
                    return _parse_spreadsheet(fp, max_chars)
                elif ext in (".json", ".jsonl"):
                    return _parse_text(fp, max_chars)
                elif ext in (".txt", ".md", ".py", ".js", ".ts", ".html", ".css", ".xml", ".yaml", ".yml", ".ini", ".cfg", ".log", ".srt"):
                    return _parse_text(fp, max_chars)
                elif ext in (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"):
                    return ToolResult(True, data={"path": self._rel(fp), "type": "image", "size": fp.stat().st_size,
                                                "note": "图片文件，可用于AI生图参考或视频素材"})
                else:
                    # 尝试文本读取
                    try:
                        return _parse_text(fp, max_chars)
                    except:
                        return ToolResult(False, error=f"Unsupported file type: {ext}")
            except Exception as e:
                return ToolResult(False, error=f"Parse error: {e}")

        def _parse_text(fp, max_chars):
            content = fp.read_text(encoding="utf-8", errors="replace")
            if len(content) > max_chars:
                content = content[:max_chars] + f"\n... [truncated {fp.stat().st_size} bytes]"
            return ToolResult(True, data={"path": self._rel(fp), "type": "text", "content": content, "size": fp.stat().st_size})

        def _parse_pdf(fp, max_chars):
            try:
                import pdfplumber
                text_parts = []
                with pdfplumber.open(str(fp)) as pdf:
                    for i, page in enumerate(pdf.pages):
                        t = page.extract_text() or ""
                        text_parts.append(f"--- 第{i+1}页 ---\n{t}")
                        if len('\n'.join(text_parts)) > max_chars:
                            break
                text = '\n'.join(text_parts)[:max_chars]
                return ToolResult(True, data={"path": self._rel(fp), "type": "pdf", "content": text, "pages": len(pdf.pages) if 'pdf' in dir() else 0})
            except ImportError:
                return ToolResult(False, error="PDF解析需要pdfplumber，请运行: pip install pdfplumber")
            except Exception as e:
                return ToolResult(False, error=f"PDF parse error: {e}")

        def _parse_docx(fp, max_chars):
            try:
                import docx
                doc = docx.Document(str(fp))
                paras = [p.text for p in doc.paragraphs if p.text.strip()]
                text = '\n'.join(paras)[:max_chars]
                return ToolResult(True, data={"path": self._rel(fp), "type": "docx", "content": text, "paragraphs": len(paras)})
            except ImportError:
                return ToolResult(False, error="Word解析需要python-docx，请运行: pip install python-docx")
            except Exception as e:
                return ToolResult(False, error=f"DOCX parse error: {e}")

        def _parse_spreadsheet(fp, max_chars):
            ext = fp.suffix.lower()
            if ext == ".csv":
                import csv
                content = fp.read_text(encoding="utf-8", errors="replace")
                lines = content.splitlines()[:100]
                return ToolResult(True, data={"path": self._rel(fp), "type": "csv", "content": '\n'.join(lines),
                                            "rows": len(content.splitlines()), "note": "显示前100行"})
            try:
                import openpyxl
                wb = openpyxl.load_workbook(str(fp), read_only=True, data_only=True)
                sheets_info = []
                all_text = []
                for sname in wb.sheetnames:
                    ws = wb[sname]
                    rows = []
                    for i, row in enumerate(ws.iter_rows(values_only=True)):
                        if i >= 50: break
                        rows.append([str(c) if c is not None else "" for c in row])
                    sheets_info.append({"sheet": sname, "preview_rows": len(rows)})
                    all_text.append(f"=== {sname} ===\n" + '\n'.join(['\t'.join(r) for r in rows]))
                wb.close()
                text = '\n\n'.join(all_text)[:max_chars]
                return ToolResult(True, data={"path": self._rel(fp), "type": "excel", "content": text, "sheets": sheets_info})
            except ImportError:
                return ToolResult(False, error="Excel解析需要openpyxl，请运行: pip install openpyxl")
            except Exception as e:
                return ToolResult(False, error=f"Excel parse error: {e}")

        T["parse_file"] = {
            "func": parse_file,
            "description": "Parse and extract text from files (PDF/DOCX/XLSX/CSV/JSON/TXT/MD/PY/HTML)",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path relative to workspace"},
                    "max_chars": {"type": "integer", "description": "Max characters to extract"}
                },
                "required": ["path"]
            }
        }

        # === run_python_enhanced: 增强的Python执行，能保存图表 ===
        def run_python_enhanced(code, timeout=60, save_plots=True):
            td = self.claw_root/"cache_pool"/"tmp_code"
            td.mkdir(parents=True, exist_ok=True)
            import tempfile
            plot_dir = self.claw_root/"output"/"plots"
            plot_dir.mkdir(parents=True, exist_ok=True)
            plot_id = datetime.now().strftime("%Y%m%d_%H%M%S")
            try:
                # 在代码开头注入matplotlib后端设置和保存
                setup_code = f"""import sys, os
os.chdir({repr(str(self.claw_root))})
sys.path.insert(0, os.getcwd())
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
_PLOT_DIR = {repr(str(plot_dir))}
_PLOT_ID = "{plot_id}"
_plot_count = [0]
_orig_save = plt.savefig
def _auto_save(*args, **kwargs):
    _plot_count[0] += 1
    p = os.path.join(_PLOT_DIR, f"{{_PLOT_ID}}_{{_plot_count[0]}}.png")
    _orig_save(p, dpi=150, bbox_inches='tight', *args[1:], **kwargs)
plt.savefig = _auto_save
"""
                with tempfile.NamedTemporaryFile(mode="w", suffix=".py", dir=str(td), delete=False, encoding="utf-8") as f:
                    f.write(setup_code + code)
                    # 末尾自动savefig如果有plt.show()
                    if "plt.show()" in code or "plt.show(" in code:
                        pass  # savefig已被注入
                    # 如果有plt.但没有show也没有savefig，自动保存
                    if "matplotlib" in code or "plt." in code:
                        f.write(f"\nif _plot_count[0] == 0:\n    try:\n        plt.savefig(os.path.join(_PLOT_DIR, f'{{_PLOT_ID}}_auto.png'), dpi=150, bbox_inches='tight')\n        _plot_count[0] = 1\n    except: pass\n")
                    f.write(f"\nprint('\\n[PLOTS_SAVED]', _plot_count[0])\n")
                    tp = f.name
                env = os.environ.copy()
                env["PYTHONDONTWRITEBYTECODE"] = "1"
                env["MPLBACKEND"] = "Agg"
                r = subprocess.run([sys.executable, tp], capture_output=True, text=True, timeout=timeout,
                                   cwd=str(self.claw_root), env=env)
                try: os.unlink(tp)
                except: pass
                artifacts = []
                # 检查生成的图表
                import glob as _glob
                for pf in _glob.glob(str(plot_dir/f"{plot_id}_*.png")):
                    rp = self._rel(Path(pf))
                    artifacts.append(rp)
                # 解析plot count
                stdout = r.stdout[-12000:]
                stderr = r.stderr[-6000:]
                plot_msg = ""
                if artifacts:
                    plot_msg = f"\n生成了{len(artifacts)}张图表"
                return ToolResult(r.returncode == 0, data={
                    "stdout": stdout, "stderr": stderr, "returncode": r.returncode,
                    "plots": artifacts, "plot_count": len(artifacts)
                }, artifacts=artifacts)
            except subprocess.TimeoutExpired:
                return ToolResult(False, error=f"Execution timed out after {timeout}s")
            except Exception as e:
                return ToolResult(False, error=str(e))

        # 用增强版替换原来的run_python
        T["run_python"] = {
            "func": run_python_enhanced,
            "description": "Execute Python code in sandbox, auto-saves matplotlib plots as PNG files",
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {"type": "string", "description": "Python source code to execute"},
                    "timeout": {"type": "integer", "description": "Timeout in seconds (default 60)"},
                    "save_plots": {"type": "boolean", "description": "Auto-save matplotlib plots"}
                },
                "required": ["code"]
            }
        }
