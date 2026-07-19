#!/usr/bin/env python3
# Quick launcher for uClaw web UI
import sys, os
from pathlib import Path
ROOT = Path(__file__).resolve().parent  # d:\dev\uClaw_Udisk
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
# Import and run the web server
from ai_unified_bus.webui import web_server
if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=7860)
    a = p.parse_args()
    web_server.CLAW_ROOT = ROOT
    web_server.start_server(host=a.host, port=a.port)
