#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
uClaw v5.0 Pro - Launcher
直接启动web服务器，不再覆盖核心文件。
Usage: python start_uclaw.py [--port PORT] [--no-browser]
"""
import sys, os, argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

# Clean __pycache__ to avoid stale bytecode
import shutil
for p in (ROOT / "ai_unified_bus").rglob("__pycache__"):
    try: shutil.rmtree(p)
    except: pass

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=7859)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args()

    os.chdir(str(ROOT))
    os.environ["PYTHONPATH"] = str(ROOT)

    from ai_unified_bus.webui.web_server import main as server_main
    sys.argv = ["web_server.py", "--port", str(a.port), "--host", a.host] + (["--no-browser"] if a.no_browser else [])
    server_main()

if __name__ == "__main__":
    main()
